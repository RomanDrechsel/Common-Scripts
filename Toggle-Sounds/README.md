# Toggle Sounds

[Deutsch](README.de.md) · [Script](toggle_sounds.sh)

Use one KDE Plasma shortcut to mute the default audio output and pause music and videos. Press it again to unmute and resume playback. For example, if Firefox is playing a video and Spotify is already paused, only Firefox resumes.

## Install

You need Bash 4+, `flock` (util-linux) and [playerctl](https://github.com/altdesktop/playerctl). For `--mute`, you also need either `wpctl` (WirePlumber) or `pactl` (PulseAudio or PipeWire with PulseAudio support). Keep your existing audio setup.

On Manjaro or Arch Linux, run these commands from the directory containing the script.

```bash
sudo pacman -S --needed playerctl util-linux
install -Dm755 toggle_sounds.sh "$HOME/.local/bin/toggle_sounds.sh"
command -v wpctl || command -v pactl
"$HOME/.local/bin/toggle_sounds.sh" --list
```

If neither audio command is found, install the matching package for your setup (`wireplumber` or `libpulse` on Arch). On Debian or Ubuntu, install `playerctl` and `util-linux` with APT. The audio tools are in `wireplumber` and `pulseaudio-utils`. Run the script as your desktop user.

## KDE Plasma shortcut

1. Open **System Settings → Keyboard → Shortcuts** and add a command or script. Labels vary by Plasma version.
2. Enter the absolute path followed by `--mute`. Replace `YOUR_USER` with your username.
   ```text
   /home/YOUR_USER/.local/bin/toggle_sounds.sh --mute
   ```
3. Assign a key and apply. Remove any existing mute or play/pause binding on that key to avoid toggling twice.
4. Play a video in Firefox and press the key twice, with a short pause between presses.

## Modes

| Argument | Behavior |
| --- | --- |
| `--mute` | Mute the default output and pause all playing, non-ignored players. Unmute and resume the saved instances that still report `Paused`. |
| No argument | Leave system audio unchanged. Pause all playing players or, if none are playing, resume one paused player by priority. |
| `--list` | Show player names, status and exclusions without changing playback. |
| `--help` | Print usage. |

The current output mute state determines what the next press does. Even with no media open, `--mute` toggles sound. If the output is already muted and no players were saved, the script just unmutes. It leaves volume levels and microphones unchanged.

## Browsers and players

The script discovers players through MPRIS. Examples include Firefox, Chromium, Chrome, Brave, Vivaldi, Edge, Opera, Strawberry, Spotify, Elisa, Clementine, Audacious, Rhythmbox and VLC. Other players work when they expose MPRIS, sometimes through a plugin such as mpv-mpris.

- Start playback and run `playerctl -l`. If a browser is missing, check its media key settings, the website and any desktop integration extension. A browser may expose only one session for several tabs or share an identifier with another Chromium-based browser.
- Edit `preferred_players` in the installed script to change resume priority without arguments. The first entries are Plasma Browser Integration, Firefox and Strawberry. Use lowercase prefixes from `--list`. Unlisted players come last.
- `ignored_players` excludes KDE Connect, the playerctld proxy and mpris-timer from playback commands. Muting still affects every sound routed through the default output.

## State and limits

The script saves instance names after successful pause commands in `$XDG_RUNTIME_DIR/toggle-sounds/paused`, falling back to the user cache. It clears the list after restoring. A matching instance can change tracks or tabs. The script cannot identify individual videos. If you change outputs or toggle mute elsewhere, the next press follows the current default output. Overlapping invocations are skipped.
