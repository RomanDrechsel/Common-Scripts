# Mail Client Settings Backup

**🇬🇧 English** | [🇩🇪 Deutsch](README.de.md)

Bash scripts for exporting and restoring Betterbird and Thunderbird profile settings on Linux, without backing up the actual mail messages. An optional session manager stops the running mail client before exporting and restarts it afterwards.

Suitable for native and Flatpak installations, manual backups and integration into existing backup scripts.

## Features

- Automatically select a profile or use an explicit path.
- Export selected profile settings to a ZIP archive.
- Protect new backups with optional AES-256 encryption.
- Restore settings into a new or empty profile directory.
- Support Betterbird and Thunderbird, including Flatpak installations.
- Optionally detect, stop and restart a running mail client.
- Skip restarting the client if it was not running before the backup.
- Verify the ZIP archive before replacing an existing backup.
- Refuse to export a profile when a matching running mail client is detected.
- Use the caller's file creation mask (`umask`) when creating backup archives.

## Scripts

| Script                         | Purpose                                                                                                          |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| `mailclient-backup.sh`         | Export and import profile settings. Can be executed directly or sourced from another Bash script.                |
| `mailclient-session-backup.sh` | Detect, stop and restart the mail client around an export. Can be executed directly or sourced with `mailclient-backup.sh`. |

The session manager is optional if you close the mail client manually before exporting or importing settings.

## Supported installations

| Mail client | Native | Flatpak | Snap |
| ----------- | ------ | ------- | ---- |
| Betterbird  | Yes    | Yes     | —    |
| Thunderbird | Yes    | Yes     | Yes  |

The session manager recognizes the Flatpak application IDs `eu.betterbird.Betterbird` and `org.mozilla.Thunderbird`. The exporter can select a registered profile from the native, Flatpak or Thunderbird Snap profile directories, or use a profile you specify.

These combinations are implemented in the scripts; this does not imply that every client version or installation has been tested.

## Requirements

- Linux with access to `/proc`
- Bash 4 or newer. The scripts can also be executed directly from Zsh.
- `zip`, `unzip`, `find`, `pgrep` and standard GNU coreutils (including `realpath`, `mktemp`, `stat`, `readlink`, `chmod` and `mv`)
- `awk` for automatic selection from the profile registry
- `id`, `getent` and, for execution as root on behalf of another user, `runuser`
- `flatpak` for Flatpak session management
- `snap` to restart Thunderbird installed as a Snap
- An accessible graphical user session for automatic restart

On Arch Linux / Manjaro:

```bash
sudo pacman -S --needed bash gawk zip unzip findutils procps-ng coreutils glibc util-linux
```

For Flatpak installations, ensure `flatpak` is installed as well.

## Installation

Place both scripts in the same directory. Make them executable to run them directly:

```bash
chmod +x mailclient-backup.sh mailclient-session-backup.sh
```

No additional installation or configuration file is required.

## Profile selection

Use `--profile PATH` to specify the profile directory. If no profile directory is supplied, the script selects one automatically.

- With one matching running client, the session manager identifies its open profile through the profile lock before attempting to stop the client.
- If the client is closed, the scripts read the installation defaults from `profiles.ini` or its legacy backup `installs.ini`. If there is no installation default, they use the profile marked `Default=1` or the only registered profile containing `prefs.js`.
- If there are several possible profiles or the scripts cannot identify one, they stop. Pass the profile directory with `--profile PATH` in that case.

For registry-based selection, native profiles are looked up under `~/.thunderbird`, with Flatpak and Snap profiles looked up under the app-specific paths below. If your registry lives elsewhere, such as `~/.config/thunderbird` without a `~/.thunderbird` symlink, pass the profile directory explicitly for a closed client.

### Finding your profile directory

In Betterbird or Thunderbird, open **Help → Troubleshooting Information** and locate **Profile Folder** (the wording may vary with the client version and language). Use the actual profile directory containing `prefs.js`, not its parent directory.

Typical Linux locations include:

| Installation                    | Common profile location                                      |
| ------------------------------- | ------------------------------------------------------------ |
| Native Betterbird / Thunderbird | `~/.thunderbird/<profile>`                                   |
| Flatpak Betterbird              | `~/.var/app/eu.betterbird.Betterbird/.thunderbird/<profile>` |
| Flatpak Thunderbird             | `~/.var/app/org.mozilla.Thunderbird/.thunderbird/<profile>`  |
| Snap Thunderbird                | `~/snap/thunderbird/common/.thunderbird/<profile>`           |

Locations may vary. Always verify the actual profile path. Native Betterbird and Thunderbird can use the same profile root, so the path alone does not necessarily identify the client. The Thunderbird Snap can also share an existing `~/.thunderbird` profile. [Thunderbird Help](https://support.mozilla.org/en-US/kb/installing-thunderbird-linux#snap-profile-issues)

## Usage

Pass an archive base name such as `mail-settings`. The scripts append `.zip` for an unencrypted backup or `.7z` when you supply `--encrypt` or `--password-file PATH`. An explicit `.zip` or `.7z` selects that format. On import, a base name looks up the matching archive. If both formats exist for that name, specify the complete filename.

See [Cron backup examples](#run-the-backup-with-cron) for scheduled backups with or without a password.

Update existing scripts and Cron jobs to use the new filename, `mailclient-backup.sh`, and pass profile and encryption settings as shown below. This release can restore archives created by older releases.

All paths in the following examples are placeholders. Replace them with your actual paths.

### Export settings manually

Close the mail client first, then run:

```bash
./mailclient-backup.sh export "$HOME/backups/mail-settings"

./mailclient-backup.sh export "$HOME/backups/mail-settings" \
    --profile "$HOME/.thunderbird/xxxxxxxx.default-release"
```

Syntax:

```text
mailclient-backup.sh export <archive> [--profile PATH] [--encrypt | --password-file PATH]
```

The archive must be outside the profile directory. Missing archive parent directories are created automatically. An existing archive is replaced only after the new archive has been verified.

### Export with automatic stop and restart

Run the session manager directly from Bash or Zsh. Keep both scripts in the same directory.

```bash
./mailclient-session-backup.sh "$HOME/backups/mail-settings"
```

```text
mailclient-session-backup.sh <archive> [--profile PATH] [--client CLIENT]
                              [--user USER] [--mode MODE] [--encrypt | --password-file PATH]
```

| Option | Description |
| --- | --- |
| `--profile PATH` | Profile directory containing `prefs.js`. Defaults to automatic selection. |
| `--client CLIENT` | `auto`, `betterbird` or `thunderbird`. Defaults to `auto`. |
| `--user USER` | Linux account running the mail client. Defaults to the current user. |
| `--mode MODE` | `auto`, `native`, `flatpak` or `snap`. Defaults to `auto`. |
| `--encrypt` | Prompt for the archive password. |
| `--password-file PATH` | Enable encryption and read the password from a file. |

Examples:

```bash
./mailclient-session-backup.sh "$HOME/backups/mail-settings" \
    --mode native

./mailclient-session-backup.sh "$HOME/backups/thunderbird.zip" \
    --client thunderbird --mode flatpak \
    --profile "$HOME/.var/app/org.mozilla.Thunderbird/.thunderbird/xxxxxxxx.default-release"

./mailclient-session-backup.sh "$HOME/backups/thunderbird.zip" \
    --client thunderbird --mode snap
```

The session manager attempts to:

1. Identify a matching mail-client process and installation type.
2. Capture its graphical session environment.
3. Send `SIGTERM` and wait for the client to stop.
4. Export the settings and verify the archive.
5. Restart the client if the session manager stopped it, even if the export failed.

For Snap installations the session manager restarts Thunderbird with `snap run thunderbird`. If no matching client is running, it exports the settings without launching it afterwards. If multiple possible instances are detected, the script may abort rather than choose arbitrarily.

> [!WARNING]
> Save drafts and finish any active mail operations before running an automated backup. The session manager uses `SIGTERM`, not the application's normal Quit command. If a Flatpak client does not stop, it may fall back to `flatpak kill`, which can cause loss of unsaved changes.

### Restore settings

Close the mail client manually before restoring:

```bash
./mailclient-backup.sh import \
    "$HOME/backups/mail-settings" \
    "$HOME/.thunderbird/restored-profile"
```

Syntax:
[English](README.md)

```text
mailclient-backup.sh import <archive> <new-empty-profile> [--encrypt | --password-file PATH]
```

The destination must not exist or must be an empty directory. Its parent directory must already exist. Existing non-empty profiles are never overwritten or merged.

The importer checks archive integrity and the backup format marker, extracts into a temporary staging directory and verifies that `prefs.js` exists before moving the restored profile into place.

After restoring, select or register the restored directory using the mail client's profile manager. The script does not update `profiles.ini` or automatically launch the restored profile. Review account paths and settings before using it, especially when migrating between installations.

### Password-protect the archive

Encrypted backups use system-installed 7-Zip (`7zz` or `7z`). If it is
missing, the scripts stop before creating the backup or closing the mail
client and print an installation hint. The script reads the distribution
and its family from `os-release` and prints the matching command:

| Distribution | Installation command |
| --- | --- |
| Arch Linux, Manjaro | `sudo pacman -S --needed 7zip` |
| Ubuntu, Linux Mint, Debian 12 or later | `sudo apt install 7zip` |
| Debian 11 | `sudo apt install p7zip-full` |
| Fedora | `sudo dnf install 7zip` |
| RHEL and compatible distributions with an applicable EPEL repository | `sudo dnf install 7zip` |
| openSUSE Leap, Tumbleweed | `sudo zypper install 7zip` |
| Alpine Linux | `apk add 7zip` as root |
| Gentoo | `emerge --ask app-arch/7zip` as root |

On Ubuntu, `7zip` is available in the Universe repository. For an
unrecognized distribution, the script prints a general hint that names
`7zz` and `7z`. Unencrypted backups use the existing `zip` and `unzip`
commands.

Pass `--encrypt` for the export and import. The password
prompt hides input and asks for confirmation on export. For new ZIPs, use
printable ASCII characters. AES-256 protects file contents and leaves
filenames visible in a ZIP. Use a base name or a `.7z` filename with `--encrypt` or `--password-file PATH` to encrypt the archive header as well. This hides both the filenames and the individual file sizes. You can use the same base name when restoring. The encrypted exporter skips symbolic links and special files. It reports when it starts collecting files, creating the ZIP and verifying it.

```bash
./mailclient-backup.sh export "$HOME/backups/mail-settings-aes" --encrypt
./mailclient-backup.sh import "$HOME/backups/mail-settings-aes" "$HOME/restored-profile" --encrypt
```

### Run the backup with Cron

Place both scripts in `~/.local/lib/thunderbird-backup/` and open your
user crontab with `crontab -e`. Choose one of the following jobs and
replace `/home/roman` with your own home directory. Both examples run
daily at 03:15. Append `--profile PATH` if you need to specify a profile
directory. Restarting a running client requires an available graphical
session.

Without password protection:

```cron
15 3 * * * /usr/bin/bash /home/roman/.local/lib/thunderbird-backup/mailclient-session-backup.sh /home/roman/backups/mail-settings
```

For password protection, create a password file with permissions `600`
and enter the password on one line:

```bash
mkdir -p "$HOME/.config/thunderbird-backup"
password_file="$HOME/.config/thunderbird-backup/zip-password"
(umask 077; touch "$password_file")
chmod 600 "$password_file"
"${EDITOR:-vi}" "$password_file"
```

```cron
15 3 * * * /usr/bin/bash /home/roman/.local/lib/thunderbird-backup/mailclient-session-backup.sh /home/roman/backups/mail-settings-aes --password-file /home/roman/.config/thunderbird-backup/zip-password
```

Keep the password file separate from the ZIP. You can also use
`--password-file PATH` when restoring an encrypted archive.

### Use the exporter as a Bash library

```bash
source "/path/to/mailclient-backup.sh"

mailclient_export_settings "$archive" "$profile"
mailclient_import_settings "$archive" "$new_profile"
```

The variables in this example must be set beforehand. Both functions also perform their own running-client checks.

## What is backed up?

The exporter uses a selected list of profile files and directories, including the following when present:

| Category                           | Examples                                                                      |
| ---------------------------------- | ----------------------------------------------------------------------------- |
| Preferences and accounts           | `prefs.js`, `user.js`                                                         |
| Saved credentials and certificates | `logins.json`, `key4.db`, `cert9.db`, `pkcs11.txt`                            |
| Address books and databases        | Top-level SQLite databases and associated WAL/SHM files, legacy address books |
| Calendars                          | `calendar-data`                                                               |
| Add-ons and customization          | `extensions`, `chrome`, `storage`, extension configuration                    |
| OpenPGP                            | `openpgp.sqlite`, keyring files and encrypted passphrase file                 |
| UI and session state               | `session.json`, `xulstore.json`, folder configuration                         |
| Message filters and POP3 state     | `msgFilterRules.dat`, `popstate.dat` under `ImapMail`, `Mail` and `News`      |

### What is not backed up?

- Regular message stores under `ImapMail`, `Mail` and `News`
- Local folders and locally stored mail messages
- Mail summary files (`*.msf`)
- The rebuildable global message search database
- Matching cache and Maildir message paths excluded by the ZIP command
- Profile registration files outside the selected profile directory, such as `profiles.ini`

> [!IMPORTANT]
> This is a **settings backup**, not a full mail or profile backup. Back up local folders, POP3 messages and any other irreplaceable data separately. POP3 download state is included even though downloaded messages are not; restoring that state does not recover those messages. Selected databases and add-on storage may still contain message-related or other sensitive data.

### Backing up the entire Thunderbird profile

Thunderbird's **Tools → Export** command exports the profile folder to a ZIP, including locally stored messages. The scripts in this directory automate a settings-only backup. Thunderbird documents a 2 GB limit for its built-in ZIP export. If the profile folder is larger, close Thunderbird and copy the entire profile folder to your backup location. Mail stored outside that folder needs a separate backup. [Thunderbird Help](https://support.mozilla.org/en-US/kb/thunderbird-export)

## Security and limitations

- Archives contain potentially sensitive credentials, keys and personal data. Enable optional AES-256 encryption when storing archives that need password protection. Use only trusted archives for restoration.
- Process detection is based on Linux process information, command lines and Flatpak instance information. Unusual launchers, custom profile paths or multiple instances can cause detection or restart problems.
- Automatic selection for a running client needs access to its open profile lock under `/proc`. Limits on process access or a nonstandard filesystem can require an explicit profile path.
- Automatic restart requires an accessible user session and D-Bus socket. Running from cron, systemd or as root may require additional session configuration. Root-created archives may also need ownership adjustments.
- Restart restores selected GUI environment variables and an explicit profile argument when detected, not necessarily every original command-line argument.
- Backups are intended for compatible client versions. Cross-version or cross-client restoration is not guaranteed; absolute paths and unsupported settings may require manual adjustment.
- No scheduling, encryption or backup rotation is provided. Integrate the functions into your own backup workflow if needed.
- The running-process checks are not an exclusive profile lock. Do not launch the mail client during export or import.

## Exit status

| Code | Meaning                                                                                |
| ---- | -------------------------------------------------------------------------------------- |
| `0`  | The requested operation completed successfully.                                        |
| `1`  | An operation failed, for example verification, process detection, shutdown or restart. |
| `2`  | Invalid arguments or usage.                                                            |

The session manager returns the export failure status in preference to the restart status if both fail. A restart failure may therefore be reported even though the backup archive was successfully created.

## License and author

Copyright © 2026 **Roman Drechsel** — [roman-drechsel.de](https://roman-drechsel.de).

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0-only)**.

You are free to use, modify, and distribute this software, including for commercial purposes, under the terms of the GNU GPL v3.0.

See the full license text in [`LICENSE`](LICENSE) or visit the [GNU GPL v3.0 website](https://www.gnu.org/licenses/gpl-3.0.en.html).

## AI-assisted development

These scripts and their documentation were created in part with the assistance of artificial intelligence (AI), including ChatGPT. AI-assisted code is not a guarantee of correctness. Review and test the scripts for your own use case, especially before relying on automated backups or restores.
