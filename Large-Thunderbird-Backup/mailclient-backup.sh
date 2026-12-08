#!/usr/bin/env bash
# Back up and restore mail client profile settings without mail messages.
# Requires: bash, zip, unzip, realpath, find, mktemp, cp, mv, and awk for automatic profile selection.

_mailclient_backup_error() {
    printf 'Error: %s\n' "$*" >&2
}

_mailclient_registered_profiles() {
    local root="$1" registry="$1/profiles.ini" installs="$1/installs.ini"
    [[ -f "$registry" ]] || registry=/dev/null
    [[ -f "$installs" ]] || installs=/dev/null

    # installs.ini is the backup used by Mozilla when profiles.ini predates version 2.
    awk '
        { sub(/\r$/, "") }
        /^\[/ {
            section = $0
            sub(/^\[/, "", section)
            sub(/\].*$/, "", section)
            if (FILENAME == ARGV[1] && section ~ /^Profile[0-9]+$/ && !(section in seen)) {
                profiles[++count] = section
                seen[section] = 1
            }
        }
        FILENAME == ARGV[1] {
            if (section == "General" && /^Version=/) version = substr($0, 9)
            if (section ~ /^Install[[:xdigit:]]+$/ && /^Default=./) install[++installed] = substr($0, 9)
            if (section in seen) {
                if (/^Path=/) path[section] = substr($0, 6)
                if (/^IsRelative=/) relative[section] = substr($0, 12)
                if (/^Default=1$/) legacy[section] = 1
            }
        }
        FILENAME != ARGV[1] && section ~ /^[[:xdigit:]]+$/ && /^Default=./ {
            saved[++backups] = substr($0, 9)
        }
        END {
            if (installed) {
                for (i = 1; i <= installed; i++) print "install\t" install[i]
            } else if (version == "" && backups) {
                for (i = 1; i <= backups; i++) print "install\t" saved[i]
            }
            for (i = 1; i <= count; i++) {
                p = profiles[i]
                if ((path[p] ~ /^\// && relative[p] == "0") || (path[p] ~ /^[^\/]/ && relative[p] == "1")) {
                    print (legacy[p] ? "default" : "profile") "\t" path[p]
                }
            }
        }
    ' "$registry" "$installs"
}

_mailclient_profile_in_root() {
    local root="$1" registered entry kind path profile=''
    local -a installed=() defaults=() profiles=() candidates=()

    registered="$(_mailclient_registered_profiles "$root")" || return 1
    while IFS= read -r entry; do
        kind="${entry%%$'\t'*}"
        path="${entry#*$'\t'}"
        [[ "$path" == /* ]] || path="$root/$path"
        case "$kind" in
            install) installed+=("$path") ;;
            default) defaults+=("$path") ;;
            profile) [[ ! -f "$path/prefs.js" ]] || profiles+=("$path") ;;
        esac
    done <<< "$registered"

    if ((${#installed[@]})); then
        candidates=("${installed[@]}")
    elif ((${#defaults[@]})); then
        candidates=("${defaults[@]}")
    else
        candidates=("${profiles[@]}")
    fi

    for path in "${candidates[@]}"; do
        path="$(realpath -m -- "$path")" || return 1
        if [[ -n "$profile" && "$profile" != "$path" ]]; then
            _mailclient_backup_error "Multiple registered profiles in $root. Pass the profile directory with --profile PATH."
            return 1
        fi
        profile="$path"
    done
    if [[ -z "$profile" || ! -f "$profile/prefs.js" ]]; then
        _mailclient_backup_error "No usable registered profile in $root. Pass the profile directory with --profile PATH."
        return 1
    fi
    printf '%s\n' "$profile"
}

_mailclient_find_profile() {
    local home_dir="$1" client="${2:-auto}" mode="${3:-auto}" root path profile=''
    local snap_root="$1/snap/thunderbird/common/.thunderbird"
    local -a roots=()

    if [[ "$mode" == auto || "$mode" == native ]]; then
        roots+=("$home_dir/.thunderbird")
    fi
    if [[ ( "$mode" == auto || "$mode" == flatpak ) && "$client" != thunderbird ]]; then
        roots+=("$home_dir/.var/app/eu.betterbird.Betterbird/.thunderbird")
    fi
    if [[ ( "$mode" == auto || "$mode" == flatpak ) && "$client" != betterbird ]]; then
        roots+=("$home_dir/.var/app/org.mozilla.Thunderbird/.thunderbird")
    fi
    if [[ ( "$mode" == auto || "$mode" == snap ) && "$client" != betterbird ]]; then
        roots+=("$snap_root")
        # The Snap launcher links the existing native registry when its own
        # profile directory has not been created yet.
        if [[ "$mode" == snap && ! -d "$snap_root" && -r "$home_dir/.thunderbird/profiles.ini" ]]; then
            roots+=("$home_dir/.thunderbird")
        fi
    fi
    for root in "${roots[@]}"; do
        [[ -f "$root/profiles.ini" || -f "$root/installs.ini" ]] || continue
        path="$(_mailclient_profile_in_root "$root")" || return 1
        if [[ -n "$profile" && "$profile" != "$path" ]]; then
            _mailclient_backup_error "Multiple possible profiles for $home_dir. Pass the profile directory with --profile PATH."
            return 1
        fi
        profile="$path"
    done
    if [[ -z "$profile" ]]; then
        _mailclient_backup_error "No profile registry found for $home_dir. Pass the profile directory with --profile PATH."
        return 1
    fi
    printf '%s\n' "$profile"
}

_mailclient_check_tools() {
    local tool
    for tool in realpath find mktemp zip unzip; do
        command -v "$tool" >/dev/null 2>&1 || {
            _mailclient_backup_error "Required command not found: $tool"
            return 1
        }
    done
}

_mailclient_aes_install_hint() (
    local ID='' ID_LIKE='' VERSION_ID=''
    local os_release=/etc/os-release
    if [[ ! -r "$os_release" ]]; then
        os_release=/usr/lib/os-release
    fi
    if [[ -r "$os_release" ]]; then
        . "$os_release"
    fi
    if [[ "$ID" == debian && "$VERSION_ID" == 11 ]]; then
        printf '%s\n' 'Install 7-Zip: sudo apt install p7zip-full' >&2
        return
    fi
    case " $ID $ID_LIKE " in
        *' manjaro '*|*' arch '*)
            printf '%s\n' 'Install 7-Zip: sudo pacman -S --needed 7zip' >&2 ;;
        *' debian '*|*' ubuntu '*)
            printf '%s\n' 'Install 7-Zip: sudo apt install 7zip' >&2 ;;
        *' rhel '*|*' centos '*|*' rocky '*|*' almalinux '*)
            printf '%s\n' 'Install 7-Zip if your release has EPEL with 7zip enabled: sudo dnf install 7zip' >&2 ;;
        *' fedora '*)
            printf '%s\n' 'Install 7-Zip: sudo dnf install 7zip' >&2 ;;
        *' opensuse '*|*' opensuse-leap '*|*' opensuse-tumbleweed '*)
            printf '%s\n' 'Install 7-Zip: sudo zypper install 7zip' >&2 ;;
        *' alpine '*)
            printf '%s\n' 'Install 7-Zip as root: apk add 7zip' >&2 ;;
        *' gentoo '*)
            printf '%s\n' 'Install 7-Zip as root: emerge --ask app-arch/7zip' >&2 ;;
        *)
            printf '%s\n' 'Install 7-Zip (7zz or 7z) from your distribution or https://www.7-zip.org/.' >&2 ;;
    esac
)

# Fill the caller's options and positionals without using Bash 4.3 namerefs.
_mailclient_parse_options() {
    local scope="$1" option
    shift
    while (( $# )); do
        option="$1"
        shift
        case "$option" in
            --encrypt) options[encrypt]=1; continue ;;
            --password-file) ;;
            --profile)
                if [[ "$scope" == import ]]; then
                    _mailclient_backup_error 'Pass the destination profile as a positional argument when importing.'
                    return 2
                fi ;;
            --client|--user|--mode)
                if [[ "$scope" != session ]]; then
                    _mailclient_backup_error "Option is only available for session backup: $option"
                    return 2
                fi ;;
            --) positionals+=("$@"); return 0 ;;
            --*) _mailclient_backup_error "Unknown option: $option"; return 2 ;;
            *) positionals+=("$option"); continue ;;
        esac
        if [[ -z "${1:-}" || "$1" == --* ]]; then
            _mailclient_backup_error "Missing value for $option"
            return 2
        fi
        options["${option#--}"]="$1"
        shift
    done
}

_mailclient_check_profile_option() {
    if [[ -z "$1" && -n "${BETTERBIRD_PROFILE:-}" ]]; then
        _mailclient_backup_error 'A legacy profile variable is set. Use --profile PATH or unset the variable for automatic selection.'
        return 2
    fi
    return 0
}

_mailclient_aes_tool() {
    local encrypt="$1" password_file="$2" archive="$3"
    if [[ "$encrypt" != 1 && -z "$password_file" ]]; then
        if [[ "${archive,,}" == *.7z ]]; then
            _mailclient_backup_error 'A .7z backup requires --encrypt or --password-file PATH.'
            return 2
        fi
        if [[ "${BETTERBIRD_BACKUP_ENCRYPT:-0}" != 0 || -n "${BETTERBIRD_BACKUP_PASSWORD_FILE:-}" ]]; then
            _mailclient_backup_error 'Use --encrypt or --password-file PATH in place of the previous backup encryption variables.'
            return 2
        fi
        return 0
    fi
    local executable
    if ! executable="$(type -P 7zz || type -P 7z)"; then
        _mailclient_backup_error 'Encrypted backups require 7-Zip. Backup operation aborted.'
        _mailclient_aes_install_hint
        return 1
    fi
    if [[ -n "$password_file" && ( ! -f "$password_file" || ! -r "$password_file" ) ]]; then
        _mailclient_backup_error "Cannot read the backup password file: $password_file"
        return 1
    fi
    realpath -e -- "$executable"
}

_mailclient_aes_file_list() (
    local file
    set -o pipefail
    # Give 7-Zip explicit profile-relative paths. Do not follow symlinks or
    # open special files such as FIFOs, which can block while being read.
    find -P "${@/#/./}" \
        \( -type d \( -name cache2 -o -name startupCache -o -name cur -o -name new -o -name tmp \) -prune \) -o \
        \( -type f ! -name '*.msf' -o -type d -empty \) -print0 |
        while IFS= read -r -d '' file; do
            if [[ "$file" == *$'\n'* || "$file" == *$'\r'* ]]; then
                _mailclient_backup_error 'A profile filename contains a line break and cannot be passed to 7-Zip.'
                return 1
            fi
            # Quotes keep leading or trailing spaces in a list-file entry.
            printf '"%s"\n' "${file#./}"
        done
)

_mailclient_aes_archive() (
    # Keep the password out of the command line, environment and Bash trace.
    set +x
    local action="$1" tool="$2" archive="$3" password_file="$4" format="$5"
    shift 5
    local password='' confirmation='' extra=''
    if [[ -n "$password_file" ]]; then
        {
            IFS= read -r password || [[ -n "$password" ]] || {
                _mailclient_backup_error 'Could not read the backup password file.'
                return 1
            }
            if IFS= read -r extra || [[ -n "$extra" ]]; then
                _mailclient_backup_error 'The backup password file must contain one line.'
                return 1
            fi
        } < "$password_file" || return 1
        password="${password%$'\r'}"
    else
        if ! IFS= read -rs -p 'Backup password: ' password </dev/tty; then
            _mailclient_backup_error 'Use an interactive terminal or pass --password-file PATH.'
            return 1
        fi
        printf '\n' >&2
        if [[ "$action" == create ]]; then
            IFS= read -rs -p 'Confirm password: ' confirmation </dev/tty || return 1
            printf '\n' >&2
            if [[ "$password" != "$confirmation" ]]; then
                _mailclient_backup_error 'The passwords do not match.'
                return 1
            fi
        fi
    fi
    if [[ -z "$password" ]]; then
        _mailclient_backup_error 'The backup password must not be empty.'
        return 1
    fi

    if [[ "$action" == create ]]; then
        if [[ "$format" == zip ]] && ! (export LC_ALL=C; [[ "$password" =~ ^[[:print:]]+$ ]]); then
            _mailclient_backup_error '7-Zip requires printable ASCII characters in new ZIP passwords.'
            return 1
        fi
        if [[ ! -f prefs.js || -L prefs.js ]]; then
            _mailclient_backup_error 'Encrypted backups require prefs.js to be a regular file in the profile.'
            return 1
        fi
        local file_list="${archive%/*}/entries.txt"
        local -a encryption_options=(-mem=AES256) update_passwords=("$password")
        if [[ "$format" == 7z ]]; then
            encryption_options=(-mhe=on)
            # Opening the encrypted header and writing the update each prompt.
            update_passwords+=("$password")
        fi
        printf 'Collecting files for encrypted backup...\n'
        _mailclient_aes_file_list "$@" > "$file_list" || return 1
        printf 'Creating encrypted %s archive...\n' "$format"
        printf '%s\n' "$password" | "$tool" a "-t$format" "${encryption_options[@]}" -p -spd -spf \
            -scsUTF-8 -mmt=1 -mx=3 "$archive" "@$file_list" >/dev/null || return 1
        (
            cd -- "${archive%/*}" || exit 1
            printf '%s\n' "${update_passwords[@]}" | "$tool" a "-t$format" "${encryption_options[@]}" -p -mmt=1 -- \
                "$archive" .mailclient-settings-backup >/dev/null
        ) || return 1
        printf 'Verifying encrypted %s archive...\n' "$format"
        printf '%s\n' "$password" | "$tool" t "-t$format" -mmt=1 -- "$archive" >/dev/null
    else
        local staging="$1" listing line paths marker regular=0
        local -a members=()
        if [[ "$format" == 7z ]]; then
            listing="$(printf '%s\n' "$password" | "$tool" l -t7z -slt -ba -- "$archive")" || return 1
        else
            listing="$("$tool" l -tzip -slt -ba -- "$archive")" || return 1
            paths="$(unzip -Z -1 "$archive")" || return 1
        fi
        while IFS= read -r line; do
            case "$line" in
                'Path = '*)
                    if [[ "$format" == 7z ]]; then members+=("${line#Path = }"); fi ;;
                'Folder = -') regular=1 ;;
                'Folder = +') regular=0 ;;
                'Method = AES-256 '*) ;;
                'Method = '*7zAES:*) ;;
                'Method = '*)
                    if (( regular )); then
                        _mailclient_backup_error 'The archive contains a file without AES-256 encryption.'
                        return 1
                    fi ;;
            esac
        done <<< "$listing"
        if [[ "$format" == 7z ]]; then
            paths="$(printf '%s\n' "${members[@]}")"
        fi
        marker="$(_mailclient_find_archive_marker <<< "$paths")" || return 1
        printf '%s\n' "$password" | "$tool" x "-t$format" -snl- -snh- "-o$staging" -- "$archive" >/dev/null || return 1
        if [[ ! -f "$staging/$marker" || "$(<"$staging/$marker")" != "${marker#.}-v1" ]]; then
            _mailclient_backup_error 'Invalid settings backup marker.'
            return 1
        fi
        rm -f -- "$staging/$marker"
    fi
)

_mailclient_find_archive_marker() {
    local entry marker=''
    while IFS= read -r entry; do
        case "$entry" in
            /*|../*|*/../*|*/..|./*|*\\*|*'//'*)
                _mailclient_backup_error "Unsafe path in archive: $entry"
                return 1 ;;
            .mailclient-settings-backup) marker="$entry" ;;
            .betterbird-settings-backup) marker="${marker:-$entry}" ;;
        esac
    done
    if [[ -z "$marker" ]]; then
        _mailclient_backup_error 'The archive does not contain a settings backup marker.'
        return 1
    fi
    printf '%s\n' "$marker"
}

_mailclient_check_closed() {
    local profile="$1" status

    # When sourced together with the session manager, use its exact same
    # process detection instead of a separate pgrep -x heuristic.
    if declare -F _mailclient_profile_running >/dev/null 2>&1; then
        _mailclient_profile_running "$profile"
        status=$?
        if (( status == 0 )); then
            _mailclient_backup_error "Mail client is still running. Close it before exporting: $profile"
            return 1
            elif (( status != 1 )); then
            _mailclient_backup_error "Unable to verify mail-client status."
            return 1
        fi
    else
        # Standalone exports must be conservative as well. Match full command
        # lines, since Flatpak applications may rename their process comm.
        if pgrep -f '(^|/)(betterbird|betterbird-bin|thunderbird|thunderbird-bin)([[:space:]]|$)' >/dev/null 2>&1; then
            _mailclient_backup_error 'A supported mail client may still be running. Close it before exporting.'
            return 1
        fi
    fi

    # Leftover lock files alone are not proof of a live process.
    if [[ -e "$profile/.parentlock" || -L "$profile/.parentlock" ||
        -e "$profile/lock" || -L "$profile/lock" ]]; then
        printf 'Note: Profile has a lock file, but no matching running mail client was found.\n' >&2
    fi
}

mailclient_export_settings() (
    local -A options=() listed_entries=()
    local -a positionals=() entries=()
    _mailclient_parse_options export "$@" || return "$?"
    set -- "${positionals[@]}"
    if (( $# < 1 || $# > 2 )); then
        _mailclient_backup_error 'Usage: mailclient_export_settings <archive> [profile | --profile PATH] [--encrypt | --password-file PATH]'
        return 2
    fi

    local archive="$1" profile="${options[profile]:-${2:-}}"
    local archive_dir temp_archive work_dir entry file dir aes_tool format=zip
    local password_file="${options[password-file]:-}"

    _mailclient_check_profile_option "$profile" || return "$?"
    case "$archive" in
        ''|*/|.|..|*/.|*/..)
            _mailclient_backup_error 'Pass a filename or archive base name.'
            return 2 ;;
    esac
    _mailclient_check_tools || return 1
    aes_tool="$(_mailclient_aes_tool "${options[encrypt]:-0}" "$password_file" "$archive")" || return "$?"
    case "${archive,,}" in
        *.7z) format=7z ;;
        *.zip) ;;
        *)
            if [[ -n "$aes_tool" ]]; then format=7z; fi
            archive="$archive.$format" ;;
    esac
    if [[ -n "$password_file" ]]; then
        password_file="$(realpath -e -- "$password_file")" || return 1
    fi
    if [[ -z "$profile" ]]; then
        profile="$(_mailclient_find_profile "$HOME")" || return 1
    fi
    [[ -d "$profile" ]] || { _mailclient_backup_error "Profile directory not found: $profile"; return 1; }
    profile="$(realpath -e -- "$profile")" || return 1
    archive="$(realpath -m -- "$archive")" || return 1
    archive_dir="$(dirname -- "$archive")"

    case "$archive" in
        "$profile"/*) _mailclient_backup_error 'Archive must be outside the profile directory.'; return 1 ;;
    esac

    _mailclient_check_closed "$profile" || return 1
    [[ -f "$profile/prefs.js" ]] || {
        _mailclient_backup_error 'The profile directory is missing prefs.js.'
        return 1
    }
    if [[ -z "${2:-}" ]]; then
        printf 'Exporting profile: %s\n' "$profile"
    fi
    mkdir -p -- "$archive_dir" || return 1

    # Stage the ZIP on the destination filesystem for an atomic replacement.
    work_dir="$(mktemp -d -- "$archive_dir/.mailclient-backup.XXXXXXXX")" || return 1
    trap 'rm -rf -- "$work_dir"' EXIT
    temp_archive="$work_dir/settings.$format"
    printf 'mailclient-settings-backup-v1\n' > "$work_dir/.mailclient-settings-backup" || return 1

    # Run file discovery and zip from inside the profile, preserving relative paths.
    (
        cd -- "$profile" || exit 1

        for entry in \
        prefs.js user.js session.json xulstore.json folderTree.json \
        panacea.dat virtualFolders.dat folderCache.json \
        search.json.mozlz4 handlers.json mimeTypes.rdf times.json \
        logins.json logins.db logins-backup.json key4.db cert9.db pkcs11.txt \
        encrypted-openpgp-passphrase.txt secring.gpg pubring.gpg \
        openpgp.sqlite permissions.sqlite content-prefs.sqlite \
        compatibility.ini extensions.json extension-preferences.json \
        addonStartup.json.lz4 addons.json containers.json \
        calendar-data extensions chrome storage \
        abook.mab history.mab; do
            if [[ -e "$entry" ]]; then
                entries+=("$entry")
                listed_entries["$entry"]=1
            fi
        done

        # Include top-level SQLite databases (address books, calendars, add-ons),
        # including WAL files, but not the rebuildable global search index.
        while IFS= read -r -d '' file; do
            file="${file#./}"
            case "$file" in
                global-messages-db.sqlite|global-messages-db.sqlite-wal|global-messages-db.sqlite-shm|cache2.sqlite*) continue ;;
            esac
            # Some databases are already in the explicit list above.
            [[ -z "${listed_entries[$file]:-}" ]] || continue
            entries+=("$file")
            done < <(find . -maxdepth 1 -type f \( \
            -name '*.sqlite' -o -name '*.sqlite-wal' -o -name '*.sqlite-shm' -o \
            -name '*.db-wal' -o -name '*.db-shm' \
        \) -print0)

        # Include message filter rules and POP3 download state, not messages.
        for dir in ImapMail Mail News; do
            [[ -d "$dir" ]] || continue
            while IFS= read -r -d '' file; do
                entries+=("${file#./}")
                done < <(find "$dir" -type f \( \
                -name 'msgFilterRules.dat' -o -name 'popstate.dat' \
            \) -print0)
        done

        ((${#entries[@]} > 0)) || { _mailclient_backup_error 'No settings files found.'; exit 1; }

        if [[ -n "$aes_tool" ]]; then
            _mailclient_aes_archive create "$aes_tool" "$temp_archive" "$password_file" "$format" "${entries[@]}"
            exit "$?"
        fi

        # Avoid cache/mail files even if they appear inside a selected directory.
        zip -q -r "$temp_archive" "${entries[@]}" \
        -x '*/cache2/*' '*/startupCache/*' '*.msf' \
        '*/cur/*' '*/new/*' '*/tmp/*'
    ) || { _mailclient_backup_error 'Archive creation or verification failed.'; return 1; }

    if [[ -z "$aes_tool" ]]; then
        if ! (cd -- "$work_dir" && zip -q "$temp_archive" .mailclient-settings-backup) ||
            ! unzip -tqq "$temp_archive"; then
            _mailclient_backup_error 'Archive verification failed; previous backup remains unchanged.'
            return 1
        fi
    fi

    # Replace the old archive only after the new one has been verified.
    if ! mv -fT -- "$temp_archive" "$archive"; then
        rm -f -- "$temp_archive"
        _mailclient_backup_error 'Could not replace the archive.'
        return 1
    fi
    printf 'Backup created: %s\n' "$archive"
)

mailclient_import_settings() {
    local -A options=()
    local -a positionals=()
    _mailclient_parse_options import "$@" || return "$?"
    set -- "${positionals[@]}"
    if (( $# != 2 )); then
        _mailclient_backup_error 'Usage: mailclient_import_settings <archive> <new-empty-profile> [--encrypt | --password-file PATH]'
        return 2
    fi

    local archive="$1" profile="$2" parent staging aes_tool marker paths format=zip
    local password_file="${options[password-file]:-}"
    if [[ -n "$archive" && ! -f "$archive" && "${archive,,}" != *.zip && "${archive,,}" != *.7z ]]; then
        if [[ -f "$archive.zip" && -f "$archive.7z" ]]; then
            _mailclient_backup_error "Both $archive.zip and $archive.7z exist. Pass the archive filename with its extension."
            return 2
        elif [[ -f "$archive.7z" ]]; then
            archive="$archive.7z"
        elif [[ -f "$archive.zip" ]]; then
            archive="$archive.zip"
        fi
    fi
    _mailclient_check_tools || return 1
    aes_tool="$(_mailclient_aes_tool "${options[encrypt]:-0}" "$password_file" "$archive")" || return "$?"
    if [[ "${archive,,}" == *.7z ]]; then format=7z; fi
    [[ -f "$archive" ]] || { _mailclient_backup_error "Archive not found: $archive"; return 1; }
    archive="$(realpath -e -- "$archive")" || return 1
    profile="$(realpath -m -- "$profile")" || return 1
    parent="$(dirname -- "$profile")"
    [[ -d "$parent" ]] || { _mailclient_backup_error "Parent directory does not exist: $parent"; return 1; }

    _mailclient_check_closed "$profile" || return 1
    if [[ -L "$profile" ]]; then
        _mailclient_backup_error 'Destination cannot be a symbolic link.'
        return 1
    fi
    if [[ -e "$profile" ]]; then
        [[ -d "$profile" ]] || { _mailclient_backup_error 'Destination is not a directory.'; return 1; }
        if [[ -n "$(find "$profile" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
            _mailclient_backup_error 'Destination profile must be empty. Existing profiles are never overwritten.'
            return 1
        fi
    fi

    if [[ -z "$aes_tool" ]]; then
        paths="$(unzip -Z -1 "$archive")" || return 1
        marker="$(_mailclient_find_archive_marker <<< "$paths")" || return 1
        if ! unzip -tqq "$archive" ||
            [[ "$(unzip -p "$archive" "$marker" 2>/dev/null)" != "${marker#.}-v1" ]]; then
            _mailclient_backup_error 'Archive is invalid or was not created by this script. For an encrypted ZIP, use --encrypt or --password-file PATH.'
            return 1
        fi
    fi

    staging="$(mktemp -d -- "$parent/.mailclient-restore.XXXXXXXX")" || return 1
    if [[ -n "$aes_tool" ]]; then
        if ! _mailclient_aes_archive restore "$aes_tool" "$archive" "$password_file" "$format" "$staging"; then
            rm -rf -- "$staging"
            _mailclient_backup_error 'Could not restore the encrypted settings archive.'
            return 1
        fi
    elif ! unzip -qq "$archive" -d "$staging"; then
        rm -rf -- "$staging"
        _mailclient_backup_error 'Could not extract the archive.'
        return 1
    else
        rm -f -- "$staging/$marker"
    fi
    if [[ ! -f "$staging/prefs.js" ]]; then
        rm -rf -- "$staging"
        _mailclient_backup_error 'The restored settings do not contain prefs.js.'
        return 1
    fi

    # Move the prepared directory into place; do not merge with any old profile.
    if [[ -d "$profile" ]] && ! rmdir -- "$profile"; then
        rm -rf -- "$staging"
        _mailclient_backup_error 'Destination is no longer empty.'
        return 1
    fi
    if ! mv -T -- "$staging" "$profile"; then
        rm -rf -- "$staging"
        _mailclient_backup_error 'Restore failed.'
        return 1
    fi
    chmod 700 -- "$profile" || return 1
    printf 'Settings restored to: %s\n' "$profile"
    printf 'Note: Mail messages are not included in this backup.\n'
}

# Allow both sourcing this file and executing it directly.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    case "${1:-}" in
        export) shift; mailclient_export_settings "$@" ;;
        import) shift; mailclient_import_settings "$@" ;;
        *)
            printf 'Usage:\n  %s export <archive> [--profile PATH] [--encrypt | --password-file PATH]\n  %s import <archive> <new-empty-profile> [--encrypt | --password-file PATH]\n' "$0" "$0" >&2
            if [[ "${1:-}" == --help ]]; then exit 0; fi
        exit 2 ;;
    esac
fi
