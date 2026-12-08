#!/usr/bin/env python3
"""Create and restore AES-encrypted settings backups."""

import getpass
import os
import stat
import sys
import warnings
from fnmatch import fnmatchcase
from pathlib import Path

try:
    import pyzipper
except ImportError:
    sys.exit("Error: Encrypted backups require Python 3 and pyzipper.")


MARKER = ".betterbird-settings-backup"
MARKER_CONTENT = b"betterbird-settings-backup-v1\n"
EXCLUDED = (
    "*/cache2/*", "*/startupCache/*", "*.msf", "*/cur/*", "*/new/*", "*/tmp/*",
)


def read_password(filename, confirm=False):
    if filename:
        password = Path(filename).read_bytes().removesuffix(b"\n").removesuffix(b"\r")
        if b"\n" in password or b"\r" in password:
            raise ValueError("The password file must contain one line.")
    else:
        try:
            terminal = open("/dev/tty", "w")
        except OSError as error:
            raise ValueError("Use a terminal or set BETTERBIRD_BACKUP_PASSWORD_FILE.") from error
        with terminal, warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass("Backup password: ", stream=terminal).encode()
            if confirm and password != getpass.getpass("Confirm password: ", stream=terminal).encode():
                raise ValueError("The passwords do not match.")

    if not password or b"\0" in password:
        raise ValueError("Use a nonempty password without null bytes.")
    return password


def write_entry(archive, path, seen):
    name = path.as_posix()
    if name in seen or path.is_symlink() or any(fnmatchcase(name, pattern) for pattern in EXCLUDED):
        return
    seen.add(name)
    if path.is_file():
        archive.write(path, name)
    elif path.is_dir():
        archive.write(path, name)
        for child in path.iterdir():
            write_entry(archive, child, seen)


def validate_members(archive):
    names = set()
    for member in archive.infolist():
        name = member.filename
        if (
            name in names
            or "\\" in name
            or any(part in {"", ".", ".."} for part in name.removesuffix("/").split("/"))
            or stat.S_ISLNK(member.external_attr >> 16)
        ):
            raise ValueError(f"Unsafe or duplicate ZIP entry: {name!r}")
        if not member.is_dir() and getattr(member, "wz_aes_strength", None) != 3:
            raise ValueError(f"ZIP entry is missing AES-256 encryption: {name!r}")
        names.add(name)
    if "prefs.js" not in names or MARKER not in names or archive.read(MARKER) != MARKER_CONTENT:
        raise ValueError("The archive is missing the settings-backup marker or prefs.js.")


def create_archive(filename, password, entries):
    with pyzipper.AESZipFile(filename, "w", compression=pyzipper.ZIP_DEFLATED) as archive:
        archive.setpassword(password)
        archive.setencryption(pyzipper.WZ_AES, nbits=256)
        seen = set()
        for entry in entries:
            write_entry(archive, Path(entry), seen)
        archive.writestr(MARKER, MARKER_CONTENT)

    with pyzipper.AESZipFile(filename) as archive:
        archive.setpassword(password)
        validate_members(archive)
        failed_entry = archive.testzip()
        if failed_entry is not None:
            raise ValueError(f"Archive verification failed for {failed_entry!r}.")


def restore_archive(filename, password, directory):
    with pyzipper.AESZipFile(filename) as archive:
        archive.setpassword(password)
        validate_members(archive)
        archive.extractall(directory)


if __name__ == "__main__":
    try:
        action, filename, password_file, *operands = sys.argv[1:]
        password = read_password(password_file, confirm=(action == "create"))
        if action == "create":
            create_archive(filename, password, operands)
        elif action == "restore":
            restore_archive(filename, password, operands[0])
        else:
            raise ValueError(f"Unknown action: {action}")
    except (OSError, EOFError, RuntimeError, ValueError, getpass.GetPassWarning, pyzipper.BadZipFile) as error:
        sys.exit(f"Error: {error}")
