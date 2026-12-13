#!/usr/bin/env bash
# Toggle MPRIS playback, optionally together with the default audio output.
set -u
umask 077
export LC_ALL=C

# These prefixes only determine resume priority in media-only mode.
preferred_players=(
    plasma-browser-integration firefox strawberry
    chromium google-chrome chrome brave vivaldi microsoft-edge opera
    librewolf waterfox zen
    spotify elisa clementine audacious rhythmbox amberol lollypop
    org.gnome.music quodlibet deadbeef qmmp cantata
    vlc mpv haruna smplayer totem
)
ignored_players=(kdeconnect playerctld io.github.efogdev.mpris-timer)

die()
{
    printf '%s\n' "$*" >&2
    exit 1
}

mode=${1:-media}
if (( $# > 1 ))
then
    die "Use --help for usage."
fi

case "$mode" in
    -h|--help)
        printf '%s\n' 'Usage: toggle_sounds.sh [--mute | --list | --help]' \
            '  Default   Pause all playing players or resume one by priority.' \
            '  --mute    Toggle default output mute and restore paused sessions.' \
            '  --list    Show detected MPRIS instances and their status.'
        exit 0
        ;;
    media|--mute|--list) ;;
    *) die "Unknown option: $mode. Use --help for usage." ;;
esac

command -v playerctl >/dev/null || die "Install playerctl first."

is_ignored()
{
    local prefix
    for prefix in "${ignored_players[@]}"
    do
        if [[ ${1,,} == "$prefix"* ]]
        then
            return 0
        fi
    done
    return 1
}

if [[ $mode == --list ]]
then
    while IFS= read -r player
    do
        status=$(playerctl -p "$player" status 2>/dev/null) || status=Unavailable
        if is_ignored "$player"
        then
            status+=" (ignored)"
        fi
        printf '%-40s %s\n' "$player" "$status"
    done < <(playerctl -l)
    exit 0
fi

state_dir="${XDG_RUNTIME_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}}/toggle-sounds"
mkdir -p -- "$state_dir" || die "Cannot create $state_dir"
command -v flock >/dev/null || die "Install flock (util-linux) first."
exec 9>"$state_dir/lock" || die "Cannot open lock file."
flock -n 9 || exit 0
state_file="$state_dir/paused"

# Read and change the same audio backend. Prefer WirePlumber on PipeWire.
toggle_output()
{
    local volume
    if command -v wpctl >/dev/null && volume=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null) && [[ $volume == Volume:* ]]
    then
        if [[ $volume == *'[MUTED]'* ]]
        then
            action=restore
            wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 || die "Cannot unmute output."
        else
            action=mute
            wpctl set-mute @DEFAULT_AUDIO_SINK@ 1 || die "Cannot mute output."
        fi
    elif command -v pactl >/dev/null && volume=$(pactl get-sink-mute @DEFAULT_SINK@ 2>/dev/null)
    then
        case "$volume" in
            'Mute: yes')
                action=restore
                pactl set-sink-mute @DEFAULT_SINK@ 0 || die "Cannot unmute output."
                ;;
            'Mute: no')
                action=mute
                pactl set-sink-mute @DEFAULT_SINK@ 1 || die "Cannot mute output."
                ;;
            *) die "Unexpected pactl response: $volume" ;;
        esac
    else
        die "No accessible default output. Check wpctl or pactl."
    fi
}

action=media
if [[ $mode == --mute ]]
then
    toggle_output
fi

# Some services publish playback status without implementing Pause.
can_pause()
{
    local capability
    if command -v busctl >/dev/null
    then
        capability=$(busctl --user --timeout=1s get-property "org.mpris.MediaPlayer2.$1" /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player CanPause 2>/dev/null) || return 0
        [[ $capability != "b false" ]]
        return
    fi
    return 0
}

playing=()
paused=()
while IFS= read -r player
do
    if [[ -z $player ]] || is_ignored "$player"
    then
        continue
    fi
    case "$(playerctl -p "$player" status 2>/dev/null)" in
        Playing)
            if can_pause "$player"
            then
                playing+=("$player")
            fi
            ;;
        Paused)  paused+=("$player") ;;
    esac
done < <(playerctl -l 2>/dev/null)

# Match complete instance names so another browser instance stays paused.
if [[ $action == restore ]]
then
    if [[ ! -f $state_file ]]
    then
        exit 0
    fi
    result=0
    while IFS= read -r saved
    do
        for player in "${paused[@]}"
        do
            if [[ $player == "$saved" ]]
            then
                playerctl -p "$player" play || result=1
                break
            fi
        done
    done < "$state_file"
    rm -f -- "$state_file"
    exit "$result"
fi

if [[ $action == mute ]] || (( ${#playing[@]} > 0 ))
then
    if [[ $action == mute ]]
    then
        : > "$state_file" || die "Cannot write $state_file"
    fi
    result=0
    for player in "${playing[@]}"
    do
        if message=$(playerctl -p "$player" pause 2>&1)
        then
            if [[ $action == mute ]]
            then
                printf '%s\n' "$player" >> "$state_file" || die "Cannot save player."
            fi
            printf 'Paused %s\n' "$player"
        elif [[ $message != *org.freedesktop.DBus.Error.UnknownMethod* ]]
        then
            printf 'Cannot pause %s: %s\n' "$player" "$message" >&2
            result=1
        fi
    done
    exit "$result"
fi

if (( ${#paused[@]} == 0 ))
then
    exit 0
fi

# An empty prefix matches every remaining player, including unknown apps.
for prefix in "${preferred_players[@]}" ""
do
    for index in "${!paused[@]}"
    do
        player=${paused[index]}
        if [[ ${player,,} == "$prefix"* ]]
        then
            if playerctl -p "$player" play
            then
                printf 'Resumed %s\n' "$player"
                exit 0
            fi
            unset 'paused[index]'
        fi
    done
done
die "Could not resume any paused player."
