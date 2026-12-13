# Toggle Sounds

[English](README.md) · [Skript](toggle_sounds.sh)

Mit einer Taste schaltest du in KDE Plasma die Standardausgabe stumm und pausierst Musik und Videos. Beim nächsten Tastendruck hörst du den Ton wieder und die Wiedergabe läuft weiter. Läuft beispielsweise ein Video in Firefox, während Spotify bereits pausiert ist, setzt das Skript nur Firefox fort.

## Installation

Du brauchst Bash ab Version 4, `flock` (util-linux) und [playerctl](https://github.com/altdesktop/playerctl). Für `--mute` brauchst du zusätzlich entweder `wpctl` (WirePlumber) oder `pactl` (PulseAudio oder PipeWire mit PulseAudio-Unterstützung). Du kannst dein bisheriges Audiosystem weiterverwenden.

Unter Manjaro oder Arch Linux führst du diese Befehle im Verzeichnis des Skripts aus.

```bash
sudo pacman -S --needed playerctl util-linux
install -Dm755 toggle_sounds.sh "$HOME/.local/bin/toggle_sounds.sh"
command -v wpctl || command -v pactl
"$HOME/.local/bin/toggle_sounds.sh" --list
```

Falls beide Audiobefehle fehlen, installiere das zu deinem System passende Paket (`wireplumber` oder `libpulse` unter Arch). Unter Debian oder Ubuntu installierst du `playerctl` und `util-linux` mit APT. Die Audiowerkzeuge sind in `wireplumber` und `pulseaudio-utils` enthalten. Starte das Skript mit deinem normalen Benutzerkonto.

## Kurzbefehl in KDE Plasma

1. Öffne **Systemeinstellungen → Tastatur → Kurzbefehle** und füge einen Befehl oder ein Skript hinzu. Die Bezeichnungen können je nach Plasma-Version abweichen.
2. Gib den absoluten Pfad mit dem Argument `--mute` ein. Ersetze `DEIN_BENUTZER` durch deinen Benutzernamen.
   ```text
   /home/DEIN_BENUTZER/.local/bin/toggle_sounds.sh --mute
   ```
3. Weise eine Taste zu und übernimm die Änderung. Entferne eine eventuell vorhandene Belegung derselben Taste für Stummschaltung oder Wiedergabe, damit KDE die Aktion nicht doppelt ausführt.
4. Starte ein Video in Firefox und drücke die Taste zweimal mit einer kurzen Pause dazwischen.

## Betriebsarten

| Argument | Funktion |
| --- | --- |
| `--mute` | Schaltet die Standardausgabe stumm und pausiert alle laufenden, nicht ausgeschlossenen Player. Beim Einschalten setzt das Skript die gespeicherten Instanzen fort, sofern sie noch `Paused` melden. |
| Ohne Argument | Lässt den Systemton unverändert. Pausiert alle laufenden Player oder setzt einen pausierten Player nach Priorität fort, wenn gerade nichts läuft. |
| `--list` | Zeigt Namen, Status und Ausschlüsse an, ohne die Wiedergabe zu verändern. |
| `--help` | Zeigt die Kurzhilfe an. |

Die aktuelle Stummschaltung bestimmt die nächste Aktion. Auch ohne geöffnete Medien schaltet `--mute` den Ton um. Ist die Ausgabe bereits stumm und kein Player gespeichert, schaltet das Skript nur den Ton ein. Lautstärkepegel und Mikrofone bleiben unverändert.

## Browser und Player

Das Skript erkennt Player über MPRIS. Dazu gehören beispielsweise Firefox, Chromium, Chrome, Brave, Vivaldi, Edge, Opera, Strawberry, Spotify, Elisa, Clementine, Audacious, Rhythmbox und VLC. Weitere Programme funktionieren, sobald sie MPRIS bereitstellen. Manche benötigen dafür ein Plugin wie mpv-mpris.

- Starte die Wiedergabe und führe `playerctl -l` aus. Fehlt dein Browser, prüfe seine Einstellungen für Medientasten, die Webseite und gegebenenfalls die Erweiterung zur Desktop-Integration. Ein Browser kann mehrere Tabs zu einer Sitzung zusammenfassen. Mehrere Chromium-basierte Browser können dieselbe Kennung verwenden.
- Über `preferred_players` im installierten Skript änderst du die Reihenfolge beim Fortsetzen ohne Argument. Vorrang haben Plasma Browser Integration, Firefox und Strawberry. Verwende die Namensanfänge aus `--list` in Kleinbuchstaben. Nicht aufgeführte Player kommen zuletzt.
- `ignored_players` nimmt KDE Connect, den Vermittlungsdienst playerctld und mpris-timer von der Wiedergabesteuerung aus. Die Stummschaltung betrifft weiterhin alle Töne auf der Standardausgabe.

## Gespeicherter Zustand und Grenzen

Nach erfolgreichen Pausenbefehlen speichert das Skript die Instanznamen in `$XDG_RUNTIME_DIR/toggle-sounds/paused`, ersatzweise im Benutzer-Cache. Nach dem Fortsetzen löscht es die Liste. Innerhalb derselben Instanz können Titel oder Tab wechseln. Einzelne Videos kann das Skript nicht identifizieren. Wenn du das Ausgabegerät wechselst oder den Ton anderweitig schaltest, richtet sich der nächste Tastendruck nach der aktuellen Standardausgabe. Gleichzeitig eintreffende Aufrufe werden übersprungen.
