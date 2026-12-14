# Update Conky

**🇬🇧 English** | [🇩🇪 Deutsch](README.de.md) · [Python script](update-conky.py) · [Overview](https://github.com/RomanDrechsel/Common-Scripts/tree/development)

Build the latest stable [Conky release](https://github.com/brndnmtthws/conky/releases/latest) from its GitHub tag and submodules with CMake and Ninja. The default installation prefix is `/usr/local`. You can also select a specific release. Run `update-conky.py` directly from any directory.

## Set up on Manjaro or Arch Linux

Use Python 3.11 or later with the standard library and a recent Linux kernel with PID file descriptor support. Install the basic tools below. The second line adds optional desktop notifications and compiler caching.

```bash
sudo pacman -S --needed base-devel python git curl cmake ninja tar shadow sudo
sudo pacman -S --needed libnotify ccache
```

Development libraries depend on the release and enabled features. See the [Conky build instructions](https://github.com/brndnmtthws/conky). CMake checks for libraries during configuration. Use `--verbose` to see the full output.

## Run directly

All you need is [update-conky.py](update-conky.py). Defaults are built in. The following commands leave your Conky installation unchanged.

```bash
python3 update-conky.py --check-dependencies
python3 update-conky.py --dry-run
python3 update-conky.py --check
```

Run `python3 update-conky.py` to install or update Conky. The script requests root privileges through sudo when needed. For full build output without restarting existing instances, run `python3 update-conky.py --verbose --no-restart`. Alternatively, run `chmod +x update-conky.py` once and use `./update-conky.py` thereafter.

## Optional configuration

```bash
python3 update-conky.py --init-config
python3 update-conky.py --show-config
```

`--init-config` creates `update-conky.toml` next to the actual Python file even when invoked via a symlink. Existing files are never overwritten. Alternatively, copy the [template](update-conky.example.toml). Git ignores your personal TOML file. Missing keys inherit built-in defaults. Relative paths passed to `--config` use the current working directory.

| Setting          | Default           | Purpose                                                                           |
| ---------------- | ----------------- | --------------------------------------------------------------------------------- |
| `target_user`    | `""`              | Defaults to the invoking user. Set your desktop account explicitly for root cron. |
| `build_user`     | `"conky-builder"` | Dedicated system account for Git and builds. Created if needed.                   |
| `build_root`     | `"/tmp"`          | Temporary workspace. Check available RAM when using tmpfs.                        |
| `install_prefix` | `"/usr/local"`    | Manual installation outside the package manager.                                  |
| `jobs`           | `0`               | All available CPUs. Set a smaller positive number to limit parallelism.           |
| `language`       | `"de"`            | Desktop notifications in German. Set to `"en"` for English.                       |
| `notifications`  | `true`            | Send notifications over the user's session bus.                                   |
| `restart`        | `true`            | Restart existing instances after updating.                                        |
| `ccache`         | `true`            | Use compiler caching when available.                                              |

The `[cmake]` section contains boolean switches. X11, Wayland, Lua/Cairo, Imlib2, RSVG and NVIDIA NVML are enabled. Set `BUILD_NVIDIA_NVML = false` if you do not use NVML. Keep `RELEASE = true`. Changes to CMake switches trigger a rebuild. Existing installations with no recorded settings are rebuilt once even at the same version. Newer local versions are preserved by default. A stable release replaces a prerelease with the same version number such as `1.26.3-pre`.

## Options

| Command or option      | Effect                                                                             |
| ---------------------- | ---------------------------------------------------------------------------------- |
| No arguments           | Check and install as needed. Requests root privileges through sudo when necessary. |
| `--check`              | Check without root and notify if a build is available.                             |
| `--dry-run`            | Preview the plan without root, notifications or installation.                      |
| `--init-config`        | Create a new configuration file.                                                   |
| `--show-config`        | Print effective settings as JSON.                                                  |
| `--check-dependencies` | Check basic tools and optional programs.                                           |
| `--config FILE`        | Use an alternate TOML file.                                                        |
| `--jobs 4`             | Use four parallel jobs for this run.                                               |
| `--version 1.26.3`     | Select this stable release, allowing a downgrade. Applies to this run only.        |
| `--force`              | Rebuild even if a newer local version exists.                                      |
| `--no-restart`         | Leave running processes alone.                                                     |
| `--no-notify`          | Suppress desktop notifications.                                                    |
| `--rollback`           | Restore the last saved files.                                                      |
| `-v`, `--verbose`      | Print full build output.                                                           |
| `-h`, `--help`         | Show usage.                                                                        |

## Cron and recovery

For a root cron job set `target_user = "roman"` **above** `[cmake]` in the TOML file. Replace `roman` with your desktop user. For unattended root runs, protect the script, configuration and all parent directories against changes by unprivileged users. Avoid a user-writable Git checkout.

Replace any old cron entry pointing to `/usr/local/sbin/update-conky` to avoid running the old version. Use `sudo crontab -e` and adjust the absolute path in this example for a daily run at 04:15.

```cron
15 4 * * * /usr/bin/python3 -I /path/to/update-conky.py
```

A lock prevents concurrent installations. The updater keeps no persistent error logs. By default, a failed build prints up to 80 lines from the final 64 KiB of the failed step's output.

Before copying, the updater saves affected regular files under `/var/lib/update-conky`. It replaces files individually, refreshes the library cache and verifies the version. Failure during this phase triggers automatic restoration. A subsequent desktop restart failure leaves the verified installation in place. If an interruption leaves a pending snapshot, the next update requests recovery.

```bash
python3 update-conky.py --rollback
```

There is one rollback level. Restoring it consumes the snapshot and overwrites subsequent changes to affected files. After a first installation, `--rollback --no-restart` removes newly installed files. Stop Conky first in that case. A later cron run can reinstall the same release.

Only the target user's processes matching the exact installed executable path are restarted. Arguments, working directory and session environment are preserved. A separate `/usr/bin/conky` installation and KDE autostart settings are left alone.

## Tests

Run `python3 -B tests/test_update.py` from the source directory. The tests require neither network access nor root.
