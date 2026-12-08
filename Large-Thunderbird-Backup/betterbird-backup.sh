#!/usr/bin/env bash
# Back up and restore Betterbird settings without mail messages.
# Requires: bash, zip, unzip, realpath, find, mktemp, cp, mv, and awk for automatic profile selection.

_BETTERBIRD_BACKUP_SCRIPT_PATH="${BASH_SOURCE[0]}"
if [[ "$_BETTERBIRD_BACKUP_SCRIPT_PATH" != /* ]]; then
    _BETTERBIRD_BACKUP_SCRIPT_PATH="$PWD/$_BETTERBIRD_BACKUP_SCRIPT_PATH"
fi

_betterbird_error() {
    printf 'Error: %s\n' "$*" >&2
}

_betterbird_registered_profiles() {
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

_betterbird_profile_in_root() {
    local root="$1" registered entry kind path profile=''
    local -a installed=() defaults=() profiles=() candidates=()

    registered="$(_betterbird_registered_profiles "$root")" || return 1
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
            _betterbird_error "Multiple registered profiles in $root. Set BETTERBIRD_PROFILE or pass the profile directory."
            return 1
        fi
        profile="$path"
    done
    if [[ -z "$profile" || ! -f "$profile/prefs.js" ]]; then
        _betterbird_error "No usable registered profile in $root. Set BETTERBIRD_PROFILE or pass the profile directory."
        return 1
    fi
    printf '%s\n' "$profile"
}

_betterbird_find_profile() {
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
        path="$(_betterbird_profile_in_root "$root")" || return 1
        if [[ -n "$profile" && "$profile" != "$path" ]]; then
            _betterbird_error "Multiple possible profiles for $home_dir. Set BETTERBIRD_PROFILE or pass the profile directory."
            return 1
        fi
        profile="$path"
    done
    if [[ -z "$profile" ]]; then
        _betterbird_error "No profile registry found for $home_dir. Set BETTERBIRD_PROFILE or pass the profile directory."
        return 1
    fi
    printf '%s\n' "$profile"
}

_betterbird_check_tools() {
    local tool
    for tool in realpath find mktemp zip unzip; do
        command -v "$tool" >/dev/null 2>&1 || {
            _betterbird_error "Required command not found: $tool"
            return 1
        }
    done
}

_betterbird_aes_install_hint() (
    if [[ "$1" == system ]]; then
        local ID='' ID_LIKE=''
        if [[ -r /etc/os-release ]]; then
            . /etc/os-release
        fi
        case " $ID $ID_LIKE " in
            *' manjaro '*|*' arch '*)
                printf '%s\n' 'Install Python and pip: sudo pacman -S --needed python python-pip' >&2 ;;
            *' debian '*|*' ubuntu '*)
                printf '%s\n' 'Install Python and venv: sudo apt install python3 python3-venv' >&2 ;;
            *' fedora '*)
                printf '%s\n' 'Install Python and pip: sudo dnf install python3 python3-pip' >&2 ;;
            *)
                printf '%s\n' 'Install Python 3.9 or newer with venv and pip using your package manager.' >&2 ;;
        esac
    fi
    if [[ "$1" == python && -n "${VIRTUAL_ENV:-}" ]]; then
        printf '%s\n' 'Run in the active virtual environment:' \
            "  python3 -m pip install 'pyzipper>=0.4.0'" >&2
    else
        printf '%s\n' 'Set up the encryption dependency, then run the backup from the same shell:' \
            '  python3 -m venv "$HOME/.venvs/thunderbird-backup"' \
            '  source "$HOME/.venvs/thunderbird-backup/bin/activate"' \
            "  python3 -m pip install 'pyzipper>=0.4.0'" >&2
    fi
)

_betterbird_aes_helper() {
    local helper
    case "${BETTERBIRD_BACKUP_ENCRYPT:-0}" in
        0) [[ -n "${BETTERBIRD_BACKUP_PASSWORD_FILE:-}" ]] || return 0 ;;
        1) ;;
        *) _betterbird_error 'BETTERBIRD_BACKUP_ENCRYPT must be 0 or 1.'; return 2 ;;
    esac
    helper="$(realpath -e -- "$_BETTERBIRD_BACKUP_SCRIPT_PATH")" || return 1
    helper="${helper%/*}/backup-aes-zip.py"
    if [[ ! -r "$helper" ]]; then
        _betterbird_error "Missing encryption helper: $helper. Copy it from the backup script bundle."
        return 1
    fi
    if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
        _betterbird_error 'Encrypted backups require Python 3.9 or newer. Backup operation aborted.'
        _betterbird_aes_install_hint system
        return 1
    fi
    if ! python3 -c '
from importlib.metadata import version
import pyzipper
import sys

installed = tuple(map(int, version("pyzipper").split(".")[:2]))
sys.exit(installed < (0, 4))
' >/dev/null 2>&1; then
        _betterbird_error 'Encrypted backups require pyzipper 0.4.0 or newer in the active Python environment. Backup operation aborted.'
        if python3 -c 'import ensurepip, venv' >/dev/null 2>&1; then
            _betterbird_aes_install_hint python
        else
            _betterbird_aes_install_hint system
        fi
        return 1
    fi
    printf '%s\n' "$helper"
}

_betterbird_check_closed() {
    local profile="$1" status
    
    # When sourced together with the session manager, use its exact same
    # process detection instead of a separate pgrep -x heuristic.
    if declare -F _mailclient_profile_running >/dev/null 2>&1; then
        _mailclient_profile_running "$profile"
        status=$?
        if (( status == 0 )); then
            _betterbird_error "Mail client is still running. Close it before exporting: $profile"
            return 1
            elif (( status != 1 )); then
            _betterbird_error "Unable to verify mail-client status."
            return 1
        fi
    else
        # Standalone exports must be conservative as well. Match full command
        # lines, since Flatpak applications may rename their process comm.
        if pgrep -f '(^|/)(betterbird|betterbird-bin|thunderbird|thunderbird-bin)([[:space:]]|$)' >/dev/null 2>&1; then
            _betterbird_error 'Betterbird/Thunderbird may still be running. Close it before exporting.'
            return 1
        fi
    fi
    
    # Leftover lock files alone are not proof of a live process.
    if [[ -e "$profile/.parentlock" || -L "$profile/.parentlock" ||
        -e "$profile/lock" || -L "$profile/lock" ]]; then
        printf 'Note: Profile has a lock file, but no matching running mail client was found.\n' >&2
    fi
}

betterbird_export_settings() {
    if (( $# < 1 || $# > 2 )); then
        _betterbird_error 'Usage: betterbird_export_settings <archive.zip> [profile]'
        return 2
    fi
    
    local archive="$1" profile="${2:-${BETTERBIRD_PROFILE:-}}"
    local archive_dir temp_archive entry file dir aes_helper
    local password_file="${BETTERBIRD_BACKUP_PASSWORD_FILE:-}"
    local -a entries=()
    
    _betterbird_check_tools || return 1
    aes_helper="$(_betterbird_aes_helper)" || return "$?"
    if [[ -n "$password_file" ]]; then
        password_file="$(realpath -e -- "$password_file")" || return 1
    fi
    if [[ -z "$profile" ]]; then
        profile="$(_betterbird_find_profile "$HOME")" || return 1
    fi
    [[ -d "$profile" ]] || { _betterbird_error "Profile directory not found: $profile"; return 1; }
    profile="$(realpath -e -- "$profile")" || return 1
    archive="$(realpath -m -- "$archive")" || return 1
    archive_dir="$(dirname -- "$archive")"
    
    case "$archive" in
        "$profile"/*) _betterbird_error 'Archive must be outside the profile directory.'; return 1 ;;
    esac
    
    _betterbird_check_closed "$profile" || return 1
    [[ -f "$profile/prefs.js" ]] || {
        _betterbird_error 'This does not appear to be a Betterbird profile (prefs.js is missing).'
        return 1
    }
    if [[ -z "${2:-}" ]]; then
        printf 'Exporting profile: %s\n' "$profile"
    fi
    mkdir -p -- "$archive_dir" || return 1
    
    # Restrict the permissions of backups containing stored credentials.
    local old_umask
    old_umask="$(umask)"
    umask 077
    temp_archive="$(mktemp -- "$archive_dir/.betterbird-backup.XXXXXXXX.zip")" || {
        umask "$old_umask"
        return 1
    }
    umask "$old_umask"
    if [[ -z "$aes_helper" ]]; then
        rm -f -- "$temp_archive" || return 1
    fi
    
    # Run file discovery and zip from inside the profile, preserving relative paths.
    (
        umask 077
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
            [[ -e "$entry" ]] && entries+=("$entry")
        done
        
        # Include top-level SQLite databases (address books, calendars, add-ons),
        # including WAL files, but not the rebuildable global search index.
        while IFS= read -r -d '' file; do
            file="${file#./}"
            case "$file" in
                global-messages-db.sqlite|global-messages-db.sqlite-wal|global-messages-db.sqlite-shm|cache2.sqlite*) continue ;;
            esac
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
        
        ((${#entries[@]} > 0)) || { _betterbird_error 'No settings files found.'; exit 1; }

        if [[ -n "$aes_helper" ]]; then
            python3 "$aes_helper" create "$temp_archive" "$password_file" "${entries[@]}"
            exit "$?"
        fi
        
        # Avoid cache/mail files even if they appear inside a selected directory.
        zip -q -r "$temp_archive" "${entries[@]}" \
        -x '*/cache2/*' '*/startupCache/*' '*.msf' \
        '*/cur/*' '*/new/*' '*/tmp/*'
    ) || { rm -f -- "$temp_archive"; _betterbird_error 'ZIP creation failed.'; return 1; }
    
    if [[ -z "$aes_helper" ]]; then
        # A marker distinguishes these archives from arbitrary ZIP files.
        local marker_dir marker_status=0
        marker_dir="$(mktemp -d)" || { rm -f -- "$temp_archive"; return 1; }
        printf 'betterbird-settings-backup-v1\n' > "$marker_dir/.betterbird-settings-backup"
        (cd "$marker_dir" && zip -q "$temp_archive" .betterbird-settings-backup) || marker_status=$?
        rm -rf -- "$marker_dir"
        if ((marker_status != 0)) || ! unzip -tqq "$temp_archive"; then
            rm -f -- "$temp_archive"
            _betterbird_error 'Archive verification failed; previous backup remains unchanged.'
            return 1
        fi
    fi
    
    # Replace the old archive only after the new one has been verified.
    if ! mv -f -- "$temp_archive" "$archive"; then
        rm -f -- "$temp_archive"
        _betterbird_error 'Could not replace the archive.'
        return 1
    fi
    chmod 600 -- "$archive" || return 1
    printf 'Backup created: %s\n' "$archive"
}

betterbird_import_settings() {
    if (( $# != 2 )); then
        _betterbird_error 'Usage: betterbird_import_settings <archive.zip> <new-empty-profile>'
        return 2
    fi
    
    local archive="$1" profile="$2" parent staging entry aes_helper
    local password_file="${BETTERBIRD_BACKUP_PASSWORD_FILE:-}"
    _betterbird_check_tools || return 1
    aes_helper="$(_betterbird_aes_helper)" || return "$?"
    [[ -f "$archive" ]] || { _betterbird_error "Archive not found: $archive"; return 1; }
    archive="$(realpath -e -- "$archive")" || return 1
    profile="$(realpath -m -- "$profile")" || return 1
    parent="$(dirname -- "$profile")"
    [[ -d "$parent" ]] || { _betterbird_error "Parent directory does not exist: $parent"; return 1; }
    
    _betterbird_check_closed "$profile" || return 1
    if [[ -L "$profile" ]]; then
        _betterbird_error 'Destination cannot be a symbolic link.'
        return 1
    fi
    if [[ -e "$profile" ]]; then
        [[ -d "$profile" ]] || { _betterbird_error 'Destination is not a directory.'; return 1; }
        if [[ -n "$(find "$profile" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
            _betterbird_error 'Destination profile must be empty. Existing profiles are never overwritten.'
            return 1
        fi
    fi
    
    if [[ -z "$aes_helper" ]]; then
        if ! unzip -tqq "$archive" ||
            [[ "$(unzip -p "$archive" .betterbird-settings-backup 2>/dev/null)" != 'betterbird-settings-backup-v1' ]]; then
            _betterbird_error 'Archive is invalid or was not created by this script. For an encrypted ZIP, set BETTERBIRD_BACKUP_ENCRYPT=1.'
            return 1
        fi

        # Reject unsafe paths in a ZIP before extracting anything.
        while IFS= read -r entry; do
            case "$entry" in
                /*|../*|*/../*|*/..|./*|*\\*|*'//'*)
                    _betterbird_error "Unsafe path in archive: $entry"
                    return 1 ;;
            esac
        done < <(unzip -Z -1 "$archive")
    fi
    
    staging="$(mktemp -d -- "$parent/.betterbird-restore.XXXXXXXX")" || return 1
    if [[ -n "$aes_helper" ]]; then
        if ! python3 "$aes_helper" restore "$archive" "$password_file" "$staging"; then
            rm -rf -- "$staging"
            return 1
        fi
    elif ! unzip -qq "$archive" -d "$staging"; then
        rm -rf -- "$staging"
        _betterbird_error 'Could not extract the archive.'
        return 1
    fi
    rm -f -- "$staging/.betterbird-settings-backup"
    if [[ ! -f "$staging/prefs.js" ]]; then
        rm -rf -- "$staging"
        _betterbird_error 'The restored settings do not contain prefs.js.'
        return 1
    fi
    
    # Move the prepared directory into place; do not merge with any old profile.
    if [[ -d "$profile" ]] && ! rmdir -- "$profile"; then
        rm -rf -- "$staging"
        _betterbird_error 'Destination is no longer empty.'
        return 1
    fi
    if ! mv -- "$staging" "$profile"; then
        rm -rf -- "$staging"
        _betterbird_error 'Restore failed.'
        return 1
    fi
    chmod 700 -- "$profile" || return 1
    printf 'Settings restored to: %s\n' "$profile"
    printf 'Note: Mail messages are not included in this backup.\n'
}

# Allow both sourcing this file and executing it directly.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    case "${1:-}" in
        export) shift; betterbird_export_settings "$@" ;;
        import) shift; betterbird_import_settings "$@" ;;
        *)
            printf 'Usage:\n  %s export <archive.zip> [profile]\n  %s import <archive.zip> <new-empty-profile>\n' "$0" "$0" >&2
        exit 2 ;;
    esac
fi
