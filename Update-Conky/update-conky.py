#!/usr/bin/python3 -I
"""Build stable Conky releases and keep a single rollback snapshot."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import select
import shutil
import signal
import subprocess as sp
import sys
import tarfile
import tempfile
import time
import tomllib

DEFAULTS = """\
# Optional configuration for update-conky.py (Python 3.11+).
# Run with --init-config or copy this file to update-conky.toml.
# Missing settings inherit the updater defaults.

# Desktop account for notifications and restarts.
# Leave empty for interactive use. For root cron, enter your desktop login.
target_user = ""

# Separate system account for cloning and building. Created if needed.
build_user = "conky-builder"

# Temporary workspace. Choose a disk-backed path if /tmp has limited space.
build_root = "/tmp"

# Installation prefix for Conky itself. The updater can live anywhere.
install_prefix = "/usr/local"

# 0 uses all available CPUs. Reduce this on systems with limited memory.
jobs = 0
ccache = true  # Use the compiler cache when available.

# Desktop integration
notifications = true
language = "en"  # Notification language: "en" or "de".
restart = true   # Only restart existing instances from this prefix.

[cmake]
# The updater requires a stable version string for verification.
RELEASE = true

# Conky chooses all feature defaults for the selected release and platform.
# Uncomment only the overrides you need. The examples below are optional,
# not a list of upstream defaults. Some features require extra libraries.
# See cmake/ConkyBuildOptions.cmake in the selected Conky source tree.

# Display and windowing
# BUILD_X11 = true
# BUILD_WAYLAND = true
# OWN_WINDOW = true
# BUILD_XFT = true
# BUILD_XINERAMA = true
# BUILD_XDBE = true
# BUILD_XDAMAGE = true
# BUILD_XFIXES = true
# BUILD_XSHAPE = true
# BUILD_MOUSE_EVENTS = true
# BUILD_NCURSES = true

# Graphics and Lua
# BUILD_IMLIB2 = true
# BUILD_LUA_CAIRO = true
# BUILD_LUA_CAIRO_XLIB = true  # Requires X11 and Lua Cairo.
# BUILD_LUA_IMLIB2 = true
# BUILD_LUA_RSVG = true
# BUILD_LUA_TEXT = true
# BUILD_COLOUR_NAME_MAP = true
# BUILD_MATH = true

# Hardware and storage. Choose at most one NVIDIA backend.
# BUILD_NVIDIA_NVML = true
# BUILD_NVIDIA = true
# BUILD_IOSTATS = true
# BUILD_IBM = true
# BUILD_HDDTEMP = true
# BUILD_INTEL_BACKLIGHT = true
# BUILD_APCUPSD = true

# Network
# BUILD_IPV6 = true
# BUILD_PORT_MONITORS = true
# BUILD_WLAN = true
# BUILD_CURL = true
# BUILD_RSS = true  # Requires BUILD_CURL.
# BUILD_HTTP = true

# Audio and media players
# BUILD_PULSEAUDIO = true
# BUILD_OPENSOUNDSYS = true
# BUILD_AUDACIOUS = true
# BUILD_CMUS = true
# BUILD_MOC = true
# BUILD_MPD = true
# BUILD_XMMS2 = true

# Additional data sources
# BUILD_MYSQL = true
# BUILD_ICAL = true
# BUILD_IRC = true
# BUILD_JOURNAL = true

# General features
# BUILD_I18N = true
# BUILD_BUILTIN_CONFIG = true
# ENABLE_RUNTIME_TWEAKS = true
# BUILD_OLD_CONFIG = true
# BUILD_ICONV = true

# Development and documentation
# BUILD_EXTRAS = true
# BUILD_DOCS = true
# BUILD_TESTING = false
# CHECK_CODE_QUALITY = false
# MAINTAINER_MODE = false
# CODE_COVERAGE = false
"""

HERE = Path(__file__).resolve().parent
API = "https://api.github.com/repos/brndnmtthws/conky/releases/"
REPO = "https://github.com/brndnmtthws/conky.git"
ICON = "share/icons/hicolor/scalable/apps/conky-logomark-violet.svg"
META = "share/update-conky/manifest.json"
STATE = Path("/var/lib/update-conky")
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
os.environ["PATH"] = "/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin:/usr/local/sbin"


def log(message):
    print(message, flush=True)


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    for name in ("check", "dry-run", "show-config", "check-dependencies", "init-config", "rollback"):
        modes.add_argument("--" + name, action="store_true")
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--version", metavar="X.Y.Z")
    parser.add_argument("--jobs", type=int)
    for name in ("force", "no-notify", "no-restart"):
        parser.add_argument("--" + name, action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    args.explicit_config = args.config is not None
    if not args.explicit_config:
        args.config = HERE / "update-conky.toml"
    if args.rollback and (args.version or args.force):
        parser.error("--rollback cannot be combined with --version or --force")
    if args.version and not re.fullmatch(VERSION, args.version):
        parser.error("Expected --version X.Y.Z")
    if args.jobs is not None and args.jobs < 1:
        parser.error("--jobs must be positive")
    return args


def trusted(path):
    for item in (path, *path.parents):
        if item.is_symlink():
            raise ValueError(f"Unexpected symlink: {item}")
        if item.exists() and (item.stat().st_uid or item.stat().st_mode & 0o022):
            raise ValueError(f"Expected root ownership and no group/other writes: {item}")


def settings(args):
    config = tomllib.loads(DEFAULTS)
    if args.config.exists() or args.explicit_config:
        custom = tomllib.loads(args.config.read_text())
        for key, value in custom.items():
            if key not in config or type(value) is not type(config[key]):
                raise ValueError(f"Unknown setting or wrong type: {key}")
            if key == "cmake":
                config[key].update(value)
            else:
                config[key] = value
    for key, value in config["cmake"].items():
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", key) or not isinstance(value, bool):
            raise ValueError(f"Invalid CMake switch: {key}")
    if not config["cmake"].get("RELEASE"):
        raise ValueError("Stable releases require RELEASE = true")
    if config["language"] not in ("de", "en") or config["jobs"] < 0:
        raise ValueError("Check language and jobs")
    for key in ("build_root", "install_prefix"):
        path = Path(config[key])
        if not path.is_absolute() or ".." in path.parts or path == Path("/"):
            raise ValueError(f"Invalid {key}")
        config[key] = str(path)
    if not config["target_user"]:
        if os.getuid():
            config["target_user"] = pwd.getpwuid(os.getuid()).pw_name
        else:
            config["target_user"] = os.environ.get("SUDO_USER", "")
    if config["target_user"] == config["build_user"]:
        raise ValueError("Use separate accounts")
    config["jobs"] = args.jobs or config["jobs"] or len(os.sched_getaffinity(0))
    config["restart"] &= not args.no_restart
    config["notifications"] &= not args.no_notify
    return config


def account(name):
    if not name:
        raise ValueError("Set target_user in update-conky.toml for unattended root jobs")
    try:
        user = pwd.getpwnam(name)
    except KeyError:
        raise ValueError(f"Unknown user: {name}. Check target_user in update-conky.toml") from None
    if not user.pw_uid or not user.pw_gid:
        raise ValueError("Root accounts are not allowed")
    return user


def identity(name):
    user = account(name)
    env = dict(PATH=os.environ["PATH"], HOME=user.pw_dir, USER=name, LOGNAME=name, LC_ALL="C", GIT_TERMINAL_PROMPT="0")
    return dict(user=user.pw_uid, group=user.pw_gid, extra_groups=os.getgrouplist(name, user.pw_gid), env=env, cwd="/", umask=0o022)


def notify(config, de, en):
    if not config["notifications"] or not shutil.which("notify-send"):
        return
    try:
        options = {}
        uid = os.getuid()
        if not uid:
            options = identity(config["target_user"])
            uid = options["user"]
        runtime = Path(f"/run/user/{uid}")
        if not (runtime / "bus").is_socket():
            return
        env = options.setdefault("env", os.environ.copy())
        env.update(XDG_RUNTIME_DIR=str(runtime), DBUS_SESSION_BUS_ADDRESS=f"unix:path={runtime}/bus", LC_ALL="C.UTF-8")
        icon = Path(config["install_prefix"]) / ICON
        message = de if config["language"] == "de" else en
        sp.run(["notify-send", "-a", "Conky Updater", "-i", str(icon) if icon.is_file() else "system-software-update", "Conky", message], timeout=10, check=True, **options)
    except (OSError, ValueError, sp.SubprocessError) as error:
        log(f"Notification skipped: {error}")


def release(version):
    endpoint = "tags/v" + version if version else "latest"
    output = sp.check_output(["curl", "-qfsSL", "--retry", "3", "--connect-timeout", "15", "--max-time", "60", API + endpoint])
    data = json.loads(output)
    tag = data["tag_name"]
    if data["draft"] or data["prerelease"] or not re.fullmatch("v?" + VERSION, tag):
        raise ValueError("Not a stable release")
    if version and tag.removeprefix("v") != version:
        raise ValueError("Unexpected release tag")
    return tag


def installed(path, user):
    if not path.exists():
        return None
    options = identity(user) if not os.geteuid() else {}
    output = sp.check_output([path, "--version"], stderr=sp.STDOUT, timeout=15, **options)
    match = re.search(r"^conky\s+(" + VERSION + r"[^\s]*)", output.decode(errors="replace"), re.M | re.I)
    if not match:
        raise ValueError("Cannot parse Conky version")
    return match[1]


def reason(current, target, changed, force, pinned):
    if not current:
        return "first installation"
    if force:
        return "forced build"
    if pinned and current != target:
        return "requested version"
    numbers = tuple(map(int, re.match(VERSION, current)[0].split(".")))
    wanted = tuple(map(int, target.split(".")))
    if numbers > wanted:
        return None
    if numbers < wanted or current != target:
        return "stable release"
    if changed:
        return "build settings changed or untracked"
    return None


def select_generator() -> str | None:
    """Prefer Ninja when both build tools are available."""
    if shutil.which("ninja"):
        return "Ninja"

    if shutil.which("make"):
        return "Unix Makefiles"

    return None


# Each entry is a pkg-config requirement. A pipe separates alternatives.
# Only check explicit overrides. Upstream defaults vary between releases.
REQUIRED_MODULES = {
    "BUILD_WAYLAND": ("wayland-protocols>=1.13", "cairo", "pango"),
    "BUILD_LUA_CAIRO": ("cairo>=1.14",),
    "BUILD_LUA_CAIRO_XLIB": ("cairo-xlib",),
    "BUILD_IMLIB2": ("imlib2|Imlib2",),
    "BUILD_LUA_IMLIB2": ("imlib2|Imlib2",),
    "BUILD_LUA_RSVG": ("librsvg-2.0>=2.52",),
    "BUILD_LUA_TEXT": ("fontconfig", "harfbuzz"),
    "BUILD_PULSEAUDIO": ("libpulse",),
    "BUILD_JOURNAL": ("libsystemd>=205|libsystemd-journal>=205",),
    "BUILD_XMMS2": ("xmms2-client>=0.6",),
    "BUILD_AUDACIOUS": ("glib-2.0>=2.36",),
}

# CMake can also discover these through headers or libraries without .pc files.
ADVISORY_MODULES = {
    "BUILD_WAYLAND": ("wayland-client", "pangocairo", "pangofc", "pangoft2"),
    "BUILD_X11": ("x11", "xi"),
    "BUILD_XFT": ("xft", "fontconfig"),
    "BUILD_XINERAMA": ("xinerama",),
    "BUILD_XDBE": ("xext",),
    "BUILD_XSHAPE": ("xext",),
    "BUILD_XDAMAGE": ("xdamage", "xfixes"),
    "BUILD_XFIXES": ("xfixes",),
    "BUILD_LUA_TEXT": ("freetype2",),
    "BUILD_CURL": ("libcurl",),
    "BUILD_RSS": ("libxml-2.0", "libcurl"),
    "BUILD_HTTP": ("libmicrohttpd>=0.9.25",),
    "BUILD_NCURSES": ("ncurses|ncursesw",),
    "BUILD_ICAL": ("libical",),
    "BUILD_MYSQL": ("mysqlclient|libmariadb|mariadb",),
    "BUILD_AUDACIOUS": ("audacious", "audclient", "dbus-glib-1"),
}


def module_requirements(flags, rules):
    """Group shared dependencies by the options that request them."""
    requirements = {}
    for option, modules in rules.items():
        if not flags.get(option):
            continue

        for module in modules:
            requirements.setdefault(module, []).append(option)

    return requirements


def module_available(requirement):
    """Check alternatives individually so version constraints stay intact."""
    for module in requirement.split("|"):
        if sp.run(["pkg-config", "--exists", module.replace(">=", " >= ")], check=False).returncode == 0:
            return True

    return False


def check_libraries(flags, missing, verbose):
    required = module_requirements(flags, REQUIRED_MODULES)
    advisory = module_requirements(flags, ADVISORY_MODULES)
    advisory["lua>=5.3|lua5.5|lua5.4|lua5.3|lua-5.5|lua-5.4|lua-5.3|lua55|lua54|lua53"] = ["Conky"]

    if "cairo" in required and "cairo>=1.14" in required:
        required["cairo>=1.14"].extend(required.pop("cairo"))

    for module, options in advisory.items():
        if module in required:
            required[module].extend(options)

    for module, options in (advisory | required).items():
        name = module.replace("|", " or ")
        if module.startswith("lua>="):
            name = "Lua >= 5.3"

        label = f"{name} ({', '.join(options)})"
        if module_available(module):
            if verbose:
                log(f"Found: {label}")
            continue

        if module in required:
            missing.append(label)
        else:
            log(f"Warning: pkg-config could not verify {label}. CMake will check the build.")

    if flags.get("BUILD_WAYLAND"):
        scanner = sp.run(["pkg-config", "--variable=wayland_scanner", "wayland-scanner"], capture_output=True, text=True, check=False)
        if scanner.returncode or not shutil.which(scanner.stdout.strip()):
            missing.append("wayland-scanner (BUILD_WAYLAND, check the wayland package)")


def dependencies(config, report=False, verbose=False):
    """Validate tools and explicitly enabled features before cloning Conky."""
    flags = config["cmake"]
    required = "git curl cmake tar ldconfig pkg-config".split()
    if flags.get("BUILD_LUA_CAIRO"):
        required.append("patch")

    try:
        pwd.getpwnam(config["build_user"])
    except KeyError:
        required.append("useradd")

    missing = [name for name in required if not shutil.which(name)]
    generator = select_generator()
    if not generator:
        missing.append("ninja or make")

    for names in (("cc", "gcc", "clang"), ("c++", "g++", "clang++")):
        if not any(map(shutil.which, names)):
            missing.append("/".join(names))

    if "pkg-config" not in missing:
        check_libraries(flags, missing, verbose)

    if missing:
        raise ValueError("Missing or incompatible dependencies:\n  - " + "\n  - ".join(missing))

    if report:
        log(f"CMake generator: {generator}")
        log("Required preflight checks passed. CMake checks upstream defaults and remaining dependencies.")
        for tool in ("ccache", "notify-send"):
            log(f"{tool}: {shutil.which(tool) or 'optional, missing'}")

    return generator


def build(config, tag, work, verbose, generator):
    name = config["build_user"]
    try:
        pwd.getpwnam(name)
    except KeyError as exc:
        if not re.fullmatch("[a-z_][a-z0-9_-]*", name):
            raise ValueError("Invalid build account") from exc
        sp.run(["useradd", "--system", "--create-home", "--shell", shutil.which("nologin") or "/usr/bin/nologin", name], check=True)
    options = identity(name)
    os.chown(work, options["user"], options["group"])
    source, out, stage = work / "source", work / "build", work / "stage"
    prefix = config["install_prefix"]
    tree = stage / prefix.lstrip("/")

    def run(*command):
        if verbose:
            sp.run(command, check=True, **options)
            return
        with tempfile.TemporaryFile() as output:
            # Print the build output before propagating a failed command.
            result = sp.run(command, stdout=output, stderr=sp.STDOUT, check=False, **options)
            if result.returncode:
                output.seek(max(0, output.tell() - 65536))
                log("\n".join(output.read().decode(errors="replace").splitlines()[-80:]))
                result.check_returncode()

    log(f"Downloading {tag}...")
    run("git", "clone", "--depth", "1", "--branch", tag, "--recurse-submodules", REPO, source)
    flags = [f"-D{key}={'ON' if value else 'OFF'}" for key, value in config["cmake"].items()]
    if config["ccache"] and shutil.which("ccache"):
        flags.extend(["-DCMAKE_C_COMPILER_LAUNCHER=ccache", "-DCMAKE_CXX_COMPILER_LAUNCHER=ccache"])
    log(f"Configuring with {generator}...")
    run("cmake", "-S", source, "-B", out, "-G", generator, "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={prefix}", *flags)
    log("Compiling...")
    run("cmake", "--build", out, "--parallel", str(config["jobs"]))
    run("env", f"DESTDIR={stage}", "cmake", "--install", out)
    # The notification icon is optional.
    sp.run(["install", "-Dm644", source / "data/logo/conky-logomark-violet.svg", tree / ICON], stderr=sp.DEVNULL, check=False, **options)
    # Read the staging tree as the builder, never as root.
    with tempfile.TemporaryFile() as stream:
        sp.run(["tar", "-C", tree, "-cf", "-", "."], stdout=stream, check=True, **options)
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:") as archive:
            return unpack(archive)


def valid(name):
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or len(path.parts) < 2 or path.parts[0] not in ("bin", "share", "lib", "lib64", "include", "etc", "libexec"):
        raise ValueError(f"Unexpected installation path: {name}")
    return str(path)


def unpack(archive):
    files = {}
    for entry in archive:
        if entry.isdir():
            continue
        name = valid(entry.name)
        if name == META or name in files or not entry.isfile():
            raise ValueError(f"Unexpected archive member: {name}")
        files[name] = (archive.extractfile(entry).read(), 0o755 if entry.mode & 0o111 else 0o644)
    if files.get("bin/conky", (None, None))[1] != 0o755:
        raise ValueError("Missing executable in stage")
    return files


def atomic(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        tmp = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fchmod(output.fileno(), mode)
            os.fsync(output.fileno())
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def snapshot(prefix, folder, names):
    folder.mkdir(mode=0o700)
    for name in sorted(names):
        path = prefix / valid(name)
        trusted(path)
        if path.exists():
            if not path.is_file():
                raise ValueError(f"Expected regular file: {path}")
            backup = folder / "files" / name
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup)
    (folder / "index").write_text(json.dumps([str(prefix), sorted(names)]))


def restore(prefix, folder):
    saved, names = json.loads((folder / "index").read_text())
    if saved != str(prefix):
        raise ValueError("Rollback belongs to another prefix")
    for name in names:
        path = prefix / valid(name)
        trusted(path)
        backup = folder / "files" / name
        if backup.exists():
            atomic(path, backup.read_bytes(), backup.stat().st_mode & 0o777)
        else:
            path.unlink(missing_ok=True)
    sp.run(["ldconfig"], check=True)


def deploy(prefix, files, old, signature, target, user):
    files[META] = (json.dumps(dict(signature=signature, files=sorted(files))).encode(), 0o644)
    names = set(files).union(old)
    pending = STATE / "pending"
    last = STATE / "previous"
    with tempfile.TemporaryDirectory(dir=STATE) as temp:
        draft = Path(temp) / "snapshot"
        snapshot(prefix, draft, names)
        draft.rename(pending)
        try:
            for name in names:
                if name in files:
                    atomic(prefix / name, *files[name])
                else:
                    (prefix / name).unlink(missing_ok=True)
            sp.run(["ldconfig"], check=True)
            if installed(prefix / "bin/conky", user) != target:
                raise ValueError("Installed version does not match release")
            if last.exists():
                last.rename(Path(temp) / "expired")
            pending.rename(last)
        except BaseException:
            if pending.exists():
                log("Restoring previous installation...")
                restore(prefix, pending)
                pending.rename(Path(temp) / "restored")
            raise


def matches(path, binary):
    return path.removesuffix(" (deleted)") == binary


def restart_instances(executable):
    binary = os.fsencode(executable)
    uid = os.getuid()
    instances = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdecimal():
            continue
        fd = None
        try:
            if proc.stat().st_uid != uid:
                continue
            fd = os.pidfd_open(int(proc.name))
            exe = os.readlink(proc / 'exe')
            if not matches(exe, executable):
                os.close(fd)
                continue
            args = (proc / 'cmdline').read_bytes().rstrip(b'\0').split(b'\0')
            env = dict(item.split(b'=', 1) for item in
                       (proc / 'environ').read_bytes().split(b'\0') if b'=' in item)
            cwd = os.readlink(os.fsencode(proc / 'cwd'))
            if not args[0] or not os.path.isdir(cwd):
                raise ValueError('Missing arguments or working directory')
            instances.append((int(proc.name), fd, args[1:], env, cwd))
            fd = None
        except (OSError, ValueError):
            if fd is not None:
                os.close(fd)
            continue

    if not instances:
        print('No running Conky instance; KDE autostart remains unchanged.', flush=True)

    failed = False
    for pid, fd, args, env, cwd in instances:
        try:
            if not matches(os.readlink(f'/proc/{pid}/exe'), executable):
                continue
            signal.pidfd_send_signal(fd, signal.SIGTERM)
            poll = select.poll()
            poll.register(fd, select.POLLIN)
            if not poll.poll(10000):
                raise RuntimeError('Old instance did not terminate; not starting duplicate')
            # Keep the original graphical session environment and arguments.
            child = sp.Popen([binary, *args], env=env, cwd=cwd, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL, start_new_session=True, close_fds=True)
            try:
                status = child.wait(timeout=1)
                if status != 0:
                    raise RuntimeError(f'Conky exited with status {status}')
            except sp.TimeoutExpired:
                pass
            print(f'Restart launched for PID {pid}', flush=True)
        except (OSError, RuntimeError, ValueError) as exc:
            failed = True
            print(f'Restart failed for PID {pid}: {exc}', file=sys.stderr, flush=True)
        finally:
            os.close(fd)
    return int(failed)


def restart(config):
    binary = Path(config["install_prefix"]) / "bin/conky"
    if not config["restart"] or not binary.exists():
        return

    user = account(config["target_user"])
    pid = os.fork()
    if pid == 0:
        # Permanently drop privileges before reading any desktop process data.
        status = 1
        try:
            os.chdir("/")
            os.initgroups(user.pw_name, user.pw_gid)
            os.setgid(user.pw_gid)
            os.setuid(user.pw_uid)
            status = restart_instances(str(binary))
        except (OSError, ValueError, RuntimeError, sp.SubprocessError) as error:
            print(f"Restart failed: {error}", file=sys.stderr, flush=True)
        finally:
            os._exit(status)

    status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if status:
        raise sp.CalledProcessError(status, "Conky restart")


def update(args, config):
    prefix = Path(config["install_prefix"])
    user = config["target_user"]
    binary = prefix / "bin/conky"
    if args.rollback:
        folder = STATE / "pending"
        if not folder.exists():
            folder = STATE / "previous"
        if not folder.exists():
            raise ValueError("No rollback available")
        if not (folder / "files/bin/conky").exists() and config["restart"]:
            raise ValueError("Rollback removes the first installation. Confirm with --rollback --no-restart")
        restore(prefix, folder)
        shutil.rmtree(folder)
        log("Rollback complete.")
        restart(config)
        notify(config, "Vorheriger Stand wiederhergestellt.", "Previous state restored.")
        return
    if args.verbose:
        log("Checking GitHub releases...")
    current = installed(binary, user)
    tag = release(args.version)
    target = tag.removeprefix("v")
    signature = hashlib.sha256(json.dumps(config["cmake"], sort_keys=True).encode()).hexdigest()
    manifest = prefix / META
    previous = json.loads(manifest.read_text()) if manifest.exists() else {}
    action = reason(current, target, previous.get("signature") != signature, args.force, args.version)
    summary = f"{current or 'missing'} → {target}: {action or 'up to date'}"
    if action or args.check or args.dry_run or args.verbose:
        log(summary)
    if args.check and action:
        notify(config, f"Neubau verfügbar: {current or '–'} → {target}", f"Build available: {current or '–'} → {target}")
    if args.dry_run and action:
        log(f"Install: {prefix}, jobs: {config['jobs']}, restart: {config['restart']}, build user: {config['build_user']}")
    if not action or args.check or args.dry_run:
        return
    generator = dependencies(config, verbose=args.verbose)

    started = time.monotonic()
    notify(config, f"Conky {target} wird kompiliert.", f"Building Conky {target}.")
    try:
        root = Path(config["build_root"])
        root.mkdir(parents=True, exist_ok=True)
        if root.stat().st_uid or (root.stat().st_mode & 0o022 and not root.stat().st_mode & 0o1000):
            raise ValueError("Use a root-owned build directory with restricted writes or sticky bit")
        with tempfile.TemporaryDirectory(dir=root, prefix="conky-build.") as work:
            files = build(config, tag, Path(work), args.verbose, generator)
            deploy(prefix, files, previous.get("files", []), signature, target, user)
    except BaseException:
        notify(config, "Installation fehlgeschlagen. Terminalausgabe prüfen.", "Installation failed. Check terminal output.")
        raise
    duration = round(time.monotonic() - started)
    log(f"Installed Conky {target} in {duration}s.")
    try:
        restart(config)
    except sp.CalledProcessError:
        notify(config, "Installiert, Neustart fehlgeschlagen.", "Installed, restart failed.")
        raise
    notify(config, f"Conky {target} in {duration} s installiert.", f"Installed Conky {target} in {duration}s.")


def main():
    args = arguments()
    if args.init_config:
        with args.config.open("x", encoding="utf-8") as output:
            output.write(DEFAULTS)
        log(f"Created {args.config}")
        return
    config = settings(args)
    if args.show_config:
        log(json.dumps(config, indent=2))
        return
    if args.check_dependencies:
        dependencies(config, report=True, verbose=args.verbose)
        return
    if args.check or args.dry_run:
        update(args, config)
        return
    if os.geteuid():
        # Resolve custom paths before sudo can change the working directory.
        options = list(sys.argv[1:])
        if args.explicit_config:
            options.extend(["--config", str(args.config.absolute())])
        os.execv("/usr/bin/sudo", ["sudo", "--", "/usr/bin/python3", "-I", str(Path(__file__).resolve()), *options])
    os.umask(0o022)
    trusted(STATE)
    trusted(Path(config["install_prefix"]))
    STATE.mkdir(mode=0o700, exist_ok=True)
    with (STATE / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log("Another update is running.")
            return
        if not args.rollback and (STATE / "pending").exists():
            raise ValueError("Interrupted installation. Run --rollback first.")
        if not args.rollback or config["restart"]:
            account(config["target_user"])
        update(args, config)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, sp.SubprocessError, tarfile.TarError, KeyboardInterrupt) as error:
        sys.exit(f"ERROR: {error}")
