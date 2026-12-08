# Mailclient-Einstellungen sichern

[🇬🇧 English](README.md) | **🇩🇪 Deutsch**

Bash-Skripte zum Exportieren und Wiederherstellen der Profileinstellungen von Betterbird und Thunderbird unter Linux, ohne die eigentlichen E-Mails zu sichern. Eine optionale Sitzungsverwaltung beendet den laufenden Mailclient vor dem Export und startet ihn anschließend erneut.

Geeignet für native und Flatpak-Installationen, manuelle Sicherungen und die Integration in bestehende Backup-Skripte.

## Funktionen

- Das Profil automatisch auswählen oder einen Profilpfad vorgeben.
- Ausgewählte Profileinstellungen in ein ZIP-Archiv exportieren.
- Neue Sicherungen optional mit AES-256 verschlüsseln.
- Einstellungen in einem neuen oder leeren Profilverzeichnis wiederherstellen.
- Betterbird und Thunderbird einschließlich Flatpak-Installationen unterstützen.
- Laufenden Mailclient optional erkennen, beenden und erneut starten.
- Kein Neustart, wenn der Mailclient vor der Sicherung nicht lief.
- ZIP-Archiv vor dem Ersetzen einer bestehenden Sicherung überprüfen.
- Export verweigern, wenn ein passender laufender Mailclient erkannt wird.
- Dateiberechtigungen des Sicherungsarchivs auf `600` beschränken.

## Skripte

| Skript                         | Aufgabe                                                                                                                                                              |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mailclient-backup.sh`         | Export und Import von Profileinstellungen. Kann direkt ausgeführt oder aus einem anderen Bash-Skript eingebunden werden.                                             |
| `mailclient-session-backup.sh` | Mailclient vor dem Export erkennen und beenden sowie anschließend erneut starten. Kann direkt ausgeführt oder mit `mailclient-backup.sh` in Bash eingebunden werden. |

Die Sitzungsverwaltung ist optional, wenn du den Mailclient vor dem Export oder Import manuell schließt.

## Unterstützte Installationen

| Mailclient  | Nativ | Flatpak | Snap |
| ----------- | ----- | ------- | ---- |
| Betterbird  | Ja    | Ja      | —    |
| Thunderbird | Ja    | Ja      | Ja   |

Die Sitzungsverwaltung erkennt die Flatpak-Anwendungs-IDs `eu.betterbird.Betterbird` und `org.mozilla.Thunderbird`. Der Export kann ein registriertes Profil aus den Profilverzeichnissen nativer Installationen, von Flatpak oder vom Thunderbird-Snap auswählen oder einen angegebenen Profilpfad verwenden.

Diese Kombinationen sind in den Skripten implementiert. Das bedeutet nicht, dass jede Programmversion oder Installation getestet wurde.

## Voraussetzungen

- Linux mit Zugriff auf `/proc`
- Bash ab Version 4. Die Skripte lassen sich auch direkt aus Zsh ausführen.
- `zip`, `unzip`, `find`, `pgrep` und die üblichen GNU Coreutils (einschließlich `realpath`, `mktemp`, `stat`, `readlink`, `chmod` und `mv`)
- `awk` für die automatische Auswahl aus der Profilregistrierung
- `id`, `getent` und bei Ausführung als root für einen anderen Benutzer `runuser`
- `flatpak` für die Sitzungsverwaltung von Flatpak-Anwendungen
- `snap` für den Neustart von Thunderbird als Snap
- Eine erreichbare grafische Benutzersitzung für den automatischen Neustart

Unter Arch Linux / Manjaro:

```bash
sudo pacman -S --needed bash gawk zip unzip findutils procps-ng coreutils glibc util-linux
```

Für Flatpak-Installationen muss zusätzlich `flatpak` installiert sein.

## Installation

Lege beide Skripte im selben Verzeichnis ab. Mache sie ausführbar, wenn du sie direkt starten möchtest:

```bash
chmod +x mailclient-backup.sh mailclient-session-backup.sh
```

Eine zusätzliche Installation oder Konfigurationsdatei ist nicht erforderlich.

## Profilauswahl

Mit `--profile PATH` gibst du das Profilverzeichnis vor. Ohne Profilpfad wählt das Skript das Profil automatisch aus.

- Läuft genau ein passender Mailclient, ermittelt die Sitzungsverwaltung dessen geöffnetes Profil anhand der Profilsperre, bevor sie versucht, den Client zu beenden.
- Ist der Mailclient geschlossen, lesen die Skripte die Standardprofile pro Installation aus `profiles.ini` oder der Sicherungsdatei `installs.ini` älterer Profilregistrierungen. Fehlt eine Zuordnung pro Installation, verwenden sie das mit `Default=1` markierte Profil oder das einzige registrierte Profil mit `prefs.js`.
- Ist die Auswahl mehrdeutig oder lässt sich kein Profil ermitteln, bricht das Skript ab. Gib dann das Profilverzeichnis mit `--profile PATH` an.

Für die Auswahl anhand der Profilregistrierung sucht das Skript bei nativen Installationen unter `~/.thunderbird` und bei Flatpak oder Snap unter den unten genannten anwendungsspezifischen Pfaden. Liegt die Registrierung woanders, etwa unter `~/.config/thunderbird` ohne Symlink unter `~/.thunderbird`, gib bei geschlossenem Client den Profilordner explizit an.

### Profilverzeichnis ermitteln

Öffne in Betterbird oder Thunderbird **Hilfe → Informationen zur Fehlerbehebung** und suche nach **Profilordner** (die Bezeichnung kann je nach Version und Sprache variieren). Verwende das tatsächliche Profilverzeichnis, das die Datei `prefs.js` enthält, nicht dessen übergeordnetes Verzeichnis.

Typische Speicherorte unter Linux:

| Installation                     | Üblicher Profilpfad                                          |
| -------------------------------- | ------------------------------------------------------------ |
| Betterbird / Thunderbird (nativ) | `~/.thunderbird/<profile>`                                   |
| Betterbird (Flatpak)             | `~/.var/app/eu.betterbird.Betterbird/.thunderbird/<profile>` |
| Thunderbird (Flatpak)            | `~/.var/app/org.mozilla.Thunderbird/.thunderbird/<profile>`  |
| Thunderbird (Snap)               | `~/snap/thunderbird/common/.thunderbird/<profile>`           |

Die Speicherorte können abweichen. Überprüfe stets den tatsächlichen Profilpfad. Native Installationen von Betterbird und Thunderbird können dasselbe übergeordnete Profilverzeichnis verwenden. Der Pfad allein lässt daher nicht unbedingt auf den Mailclient schließen. Auch der Thunderbird-Snap kann ein vorhandenes Profil unter `~/.thunderbird` mitverwenden. [Thunderbird-Hilfe](https://support.mozilla.org/de/kb/thunderbird-unter-linux-installieren)

## Verwendung

Aktualisiere in bestehenden Skripten und Cronjobs den Dateinamen auf `mailclient-backup.sh`. Verwende für die Profil- und Verschlüsselungseinstellungen die unten gezeigten Parameter. Die neue Version kann Sicherungsarchive aus älteren Versionen wiederherstellen.

Alle Pfade in den folgenden Beispielen sind Platzhalter. Ersetze sie durch deine tatsächlichen Pfade.

### Einstellungen manuell exportieren

Schließe zunächst den Mailclient und führe anschließend Folgendes aus:

```bash
./mailclient-backup.sh export "$HOME/backups/mail-settings.zip"

./mailclient-backup.sh export "$HOME/backups/mail-settings.zip" \
    --profile "$HOME/.thunderbird/xxxxxxxx.default-release"
```

Syntax:

```text
mailclient-backup.sh export <archive.zip> [--profile PATH] [--encrypt | --password-file PATH]
```

Das Archiv muss außerhalb des Profilverzeichnisses liegen. Fehlende übergeordnete Verzeichnisse des Archivs werden automatisch erstellt. Ein vorhandenes Archiv wird erst nach erfolgreicher Überprüfung des neuen Archivs ersetzt.

### Export mit automatischem Beenden und Neustarten

Starte die Sitzungsverwaltung direkt aus Bash oder Zsh. Beide Skripte müssen im selben Verzeichnis liegen.

```bash
./mailclient-session-backup.sh "$HOME/backups/mail-settings.zip"
```

```text
mailclient-session-backup.sh <archive.zip> [--profile PATH] [--client CLIENT]
                              [--user USER] [--mode MODE] [--encrypt | --password-file PATH]
```

| Option                 | Beschreibung                                                                      |
| ---------------------- | --------------------------------------------------------------------------------- |
| `--profile PATH`       | Profilverzeichnis mit `prefs.js`. Standardmäßig automatische Auswahl.             |
| `--client CLIENT`      | `auto`, `betterbird` oder `thunderbird`. Standardwert `auto`.                     |
| `--user USER`          | Linux-Konto, unter dem der Mailclient läuft. Standardmäßig der aktuelle Benutzer. |
| `--mode MODE`          | `auto`, `native`, `flatpak` oder `snap`. Standardwert `auto`.                     |
| `--encrypt`            | Fragt das Archivpasswort im Terminal ab.                                          |
| `--password-file PATH` | Aktiviert die Verschlüsselung und liest das Passwort aus einer Datei.             |

Beispiele:

```bash
./mailclient-session-backup.sh "$HOME/backups/mail-settings.zip" \
    --mode native

./mailclient-session-backup.sh "$HOME/backups/thunderbird.zip" \
    --client thunderbird --mode flatpak \
    --profile "$HOME/.var/app/org.mozilla.Thunderbird/.thunderbird/xxxxxxxx.default-release"

./mailclient-session-backup.sh "$HOME/backups/thunderbird.zip" \
    --client thunderbird --mode snap
```

Die Sitzungsverwaltung versucht:

1. Einen passenden Mailclient-Prozess und dessen Installationsart zu ermitteln.
2. Die Umgebungsvariablen seiner grafischen Sitzung zu erfassen.
3. `SIGTERM` zu senden und auf das Beenden des Mailclients zu warten.
4. Die Einstellungen zu exportieren und das Archiv zu überprüfen.
5. Den Mailclient erneut zu starten, sofern die Sitzungsverwaltung ihn zuvor beendet hat – auch wenn der Export fehlgeschlagen ist.

Bei einer Snap-Installation startet die Sitzungsverwaltung Thunderbird mit `snap run thunderbird` neu. Wenn kein passender Mailclient läuft, sichert sie die Einstellungen, ohne ihn anschließend zu starten. Werden mehrere mögliche Instanzen erkannt, kann das Skript abbrechen, statt willkürlich eine auszuwählen.

> [!WARNING]
> Speichere Entwürfe und beende laufende E-Mail-Vorgänge vor einer automatisierten Sicherung. Die Sitzungsverwaltung verwendet `SIGTERM` anstelle der normalen Beenden-Funktion der Anwendung. Falls ein Flatpak-Mailclient nicht beendet wird, kann ersatzweise `flatpak kill` verwendet werden, wodurch ungespeicherte Änderungen verloren gehen können.

### Einstellungen wiederherstellen

Schließe den Mailclient vor der Wiederherstellung manuell:

```bash
./mailclient-backup.sh import \
    "$HOME/backups/mail-settings.zip" \
    "$HOME/.thunderbird/restored-profile"
```

Syntax:

```text
mailclient-backup.sh import <archive.zip> <new-empty-profile> [--encrypt | --password-file PATH]
```

Das Ziel darf noch nicht existieren oder muss ein leeres Verzeichnis sein. Das übergeordnete Verzeichnis muss bereits existieren. Vorhandene, nicht leere Profile werden niemals überschrieben oder zusammengeführt.

Der Import überprüft die Integrität des Archivs und die Kennzeichnung des Sicherungsformats, entpackt die Daten in ein temporäres Verzeichnis und prüft, ob `prefs.js` vorhanden ist, bevor das wiederhergestellte Profil an seinen Zielort verschoben wird.

Wähle oder registriere das wiederhergestellte Verzeichnis anschließend über die Profilverwaltung des Mailclients. Das Skript aktualisiert `profiles.ini` nicht und startet das wiederhergestellte Profil nicht automatisch. Überprüfe vor der Verwendung die Kontopfade und Einstellungen, insbesondere bei einem Wechsel zwischen Installationen.

### ZIP mit einem Passwort schützen

Verschlüsselte Backups verwenden 7-Zip (`7zz` oder `7z`) aus der
Systeminstallation. Fehlt es, bricht das Skript mit einem
Installationshinweis ab, bevor es das Backup anlegt oder den Mailclient
beendet. Es liest die Distribution und ihre Familie aus `os-release`
und gibt den passenden Installationsbefehl aus:

| Distribution                                                     | Installationsbefehl                   |
| ---------------------------------------------------------------- | ------------------------------------- |
| Arch Linux, Manjaro                                              | `sudo pacman -S --needed 7zip`        |
| Ubuntu, Linux Mint, Debian ab 12                                 | `sudo apt install 7zip`               |
| Debian 11                                                        | `sudo apt install p7zip-full`         |
| Fedora                                                           | `sudo dnf install 7zip`               |
| RHEL und kompatible Distributionen mit passendem EPEL-Repository | `sudo dnf install 7zip`               |
| openSUSE Leap, Tumbleweed                                        | `sudo zypper install 7zip`            |
| Alpine Linux                                                     | `apk add 7zip` als root               |
| Gentoo                                                           | `emerge --ask app-arch/7zip` als root |

Unter Ubuntu liegt `7zip` im Universe-Repository. Für unbekannte
Distributionen gibt das Skript einen allgemeinen Hinweis auf `7zz` und
`7z` aus. Unverschlüsselte Backups verwenden weiterhin `zip` und `unzip`.

Übergib `--encrypt` beim Export und beim Import. Die
Passworteingabe bleibt im Terminal unsichtbar. Beim Export fragt das
Skript nach einer Bestätigung. Verwende für neue ZIPs druckbare
ASCII-Zeichen, also beispielsweise Buchstaben ohne Umlaute, Ziffern
und Sonderzeichen. AES-256 verschlüsselt die Dateiinhalte. Die Dateinamen
bleiben sichtbar.

```bash
./mailclient-backup.sh export "$HOME/backups/mail-settings-aes.zip" --encrypt
./mailclient-backup.sh import "$HOME/backups/mail-settings-aes.zip" "$HOME/restored-profile" --encrypt
```

### Backup als Cronjob ausführen

Lege beide Skripte unter `~/.local/lib/thunderbird-backup/` ab und öffne
deine Benutzer-Crontab mit `crontab -e`. Wähle eine der folgenden
Varianten und ersetze `/home/roman` durch dein eigenes Home-Verzeichnis.
Beide Beispiele laufen täglich um 03:15 Uhr. Hänge bei Bedarf
`--profile PATH` an den Aufruf an. Für den Neustart eines laufenden
Mailclients muss die grafische Benutzersitzung erreichbar sein.

Ohne Passwortschutz:

```cron
15 3 * * * /usr/bin/bash /home/roman/.local/lib/thunderbird-backup/mailclient-session-backup.sh /home/roman/backups/mail-settings.zip
```

Für den Passwortschutz lege eine Datei mit den Dateirechten `600` an
und trage das Passwort in einer Zeile ein:

```bash
mkdir -p "$HOME/.config/thunderbird-backup"
password_file="$HOME/.config/thunderbird-backup/zip-password"
(umask 077; touch "$password_file")
chmod 600 "$password_file"
"${EDITOR:-vi}" "$password_file"
```

```cron
15 3 * * * /usr/bin/bash /home/roman/.local/lib/thunderbird-backup/mailclient-session-backup.sh /home/roman/backups/mail-settings-aes.zip --password-file /home/roman/.config/thunderbird-backup/zip-password
```

Bewahre die Passwortdatei getrennt vom ZIP auf. Beim Wiederherstellen
kannst du sie ebenfalls über `--password-file PATH` angeben.

### Exportskript als Bash-Bibliothek verwenden

```bash
source "/path/to/mailclient-backup.sh"

mailclient_export_settings "$archive" "$profile"
mailclient_import_settings "$archive" "$new_profile"
```

Die Platzhalter in diesem Beispiel stehen für deine Pfade. Beide Funktionen überprüfen auch selbst, ob ein Mailclient läuft.

## Was wird gesichert?

Das Exportskript verwendet eine ausgewählte Liste von Profildateien und -verzeichnissen, darunter die folgenden, sofern vorhanden:

| Kategorie                                 | Beispiele                                                                                        |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Einstellungen und Konten                  | `prefs.js`, `user.js`                                                                            |
| Gespeicherte Zugangsdaten und Zertifikate | `logins.json`, `key4.db`, `cert9.db`, `pkcs11.txt`                                               |
| Adressbücher und Datenbanken              | SQLite-Datenbanken auf oberster Profilebene und zugehörige WAL-/SHM-Dateien, ältere Adressbücher |
| Kalender                                  | `calendar-data`                                                                                  |
| Erweiterungen und Anpassungen             | `extensions`, `chrome`, `storage`, Erweiterungskonfiguration                                     |
| OpenPGP                                   | `openpgp.sqlite`, Schlüsselbunddateien und Datei mit verschlüsselter Passphrase                  |
| Benutzeroberfläche und Sitzungsstatus     | `session.json`, `xulstore.json`, Ordnerkonfiguration                                             |
| Nachrichtenfilter und POP3-Status         | `msgFilterRules.dat`, `popstate.dat` unter `ImapMail`, `Mail` und `News`                         |

### Was wird nicht gesichert?

- Reguläre Nachrichtenspeicher unter `ImapMail`, `Mail` und `News`
- Lokale Ordner und lokal gespeicherte E-Mails
- Nachrichtenindexdateien (`*.msf`)
- Die neu erstellbare globale Nachrichtensuchdatenbank
- Cache- und Maildir-Nachrichtenpfade, die durch die Ausschlussmuster des ZIP-Befehls erfasst werden
- Dateien zur Profilregistrierung außerhalb des ausgewählten Profilverzeichnisses, beispielsweise `profiles.ini`

> [!IMPORTANT]
> Dies ist eine **Sicherung der Einstellungen**, keine vollständige E-Mail- oder Profilsicherung. Sichere lokale Ordner, POP3-Nachrichten und andere unersetzliche Daten separat. Der POP3-Downloadstatus wird gesichert, obwohl heruntergeladene Nachrichten nicht enthalten sind. Das Wiederherstellen dieses Status stellt diese Nachrichten nicht wieder her. Ausgewählte Datenbanken und Erweiterungsspeicher können dennoch nachrichtenbezogene oder andere sensible Daten enthalten.

### Vollständiges Thunderbird-Profil sichern

Über **Extras → Exportieren** exportiert Thunderbird seinen Profilordner als ZIP einschließlich der lokal gespeicherten Nachrichten. Die Skripte in diesem Verzeichnis automatisieren ein Backup der Einstellungen. Laut Thunderbird-Hilfe ist der eingebaute ZIP-Export auf 2 GB begrenzt. Bei einem größeren Profilordner beende Thunderbird und kopiere den gesamten Profilordner an den Sicherungsort. Nachrichten, die außerhalb des Profilordners gespeichert sind, musst du separat sichern. [Thunderbird-Hilfe](https://support.mozilla.org/de/kb/thunderbird-export)

## Sicherheit und Einschränkungen

- Archive enthalten möglicherweise sensible Zugangsdaten, Schlüssel und persönliche Daten. Aktiviere für Archive mit Passwortschutz die optionale AES-256-Verschlüsselung. Verwende zur Wiederherstellung ausschließlich vertrauenswürdige Archive.
- Die Prozesserkennung basiert auf Linux-Prozessinformationen, Kommandozeilenargumenten und Flatpak-Instanzinformationen. Ungewöhnliche Programmstarter, individuelle Profilpfade oder mehrere Instanzen können Probleme bei der Erkennung oder beim Neustart verursachen.
- Die automatische Auswahl bei laufendem Mailclient benötigt Zugriff auf dessen geöffnete Profilsperre unter `/proc`. Bei eingeschränktem Prozesszugriff oder speziellen Dateisystemen kann ein expliziter Profilpfad nötig sein.
- Der automatische Neustart erfordert eine erreichbare Benutzersitzung und einen D-Bus-Socket. Die Ausführung über cron, systemd oder als root kann eine zusätzliche Sitzungskonfiguration erfordern. Bei als root erstellten Archiven muss möglicherweise auch der Dateieigentümer angepasst werden.
- Beim Neustart werden ausgewählte Umgebungsvariablen der grafischen Sitzung und ein erkanntes explizites Profilargument wiederverwendet, jedoch nicht zwingend sämtliche ursprünglichen Kommandozeilenargumente.
- Sicherungen sind für kompatible Programmversionen vorgesehen. Eine Wiederherstellung über Versions- oder Mailclient-Grenzen hinweg ist nicht garantiert. Absolute Pfade und nicht unterstützte Einstellungen können manuelle Anpassungen erfordern.
- Zeitplanung, Verschlüsselung und Backup-Rotation sind nicht enthalten. Integriere die Funktionen bei Bedarf in deinen eigenen Backup-Ablauf.
- Die Überprüfung laufender Prozesse stellt keine exklusive Profilsperre dar. Starte den Mailclient während eines Exports oder Imports nicht.

## Rückgabewerte

| Code | Bedeutung                                                                                                        |
| ---- | ---------------------------------------------------------------------------------------------------------------- |
| `0`  | Der angeforderte Vorgang wurde erfolgreich abgeschlossen.                                                        |
| `1`  | Ein Vorgang ist fehlgeschlagen, beispielsweise die Überprüfung, Prozesserkennung, das Beenden oder der Neustart. |
| `2`  | Ungültige Argumente oder fehlerhafter Aufruf.                                                                    |

Wenn sowohl der Export als auch der Neustart fehlschlagen, gibt die Sitzungsverwaltung den Fehlercode des Exports vorrangig zurück. Ein fehlgeschlagener Neustart kann daher auch dann gemeldet werden, wenn das Sicherungsarchiv erfolgreich erstellt wurde.

## Lizenz und Autor

Copyright © 2026 **Roman Drechsel** — [roman-drechsel.de](https://roman-drechsel.de).

Dieses Projekt ist unter der **GNU General Public License v3.0 (GPL-3.0-only)** lizenziert.

Du darfst diese Software gemäß den Bedingungen der GNU GPL v3.0 kostenlos verwenden, verändern und weiterverbreiten – auch für kommerzielle Zwecke.

Den vollständigen Lizenztext findest du in der Datei [`LICENSE`](LICENSE) oder auf der [GNU-Webseite zur GPL v3.0](https://www.gnu.org/licenses/gpl-3.0.de.html).

## KI-unterstützte Entwicklung

Diese Skripte und ihre Dokumentation wurden teilweise mit Unterstützung künstlicher Intelligenz (KI), unter anderem ChatGPT, erstellt. KI-unterstützter Code ist keine Garantie für Fehlerfreiheit. Prüfe und teste die Skripte für deinen eigenen Anwendungsfall, insbesondere bevor du dich auf automatisierte Sicherungen oder Wiederherstellungen verlässt.
