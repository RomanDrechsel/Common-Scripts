# Update Conky

[🇬🇧 English](README.md) | **🇩🇪 Deutsch** · [Python-Skript](update-conky.py) · [Übersicht](https://github.com/RomanDrechsel/Common-Scripts/tree/development)

Der Updater lädt den neuesten stabilen [Conky-Release](https://github.com/brndnmtthws/conky/releases/latest) samt Submodulen von GitHub, kompiliert ihn mit CMake und Ninja und installiert ihn unter `/usr/local`. Er kann auch eine bestimmte Version installieren. Die Datei `update-conky.py` läuft direkt aus einem Verzeichnis deiner Wahl.

## Einrichtung unter Manjaro und Arch Linux

Du brauchst Python ab 3.11 mit Standardbibliothek und einen aktuellen Linux-Kernel mit PID-Dateideskriptoren. Installiere die grundlegenden Werkzeuge. Die zweite Zeile ergänzt optionale Desktop-Meldungen und den Compiler-Cache.

```bash
sudo pacman -S --needed base-devel python git curl cmake ninja tar shadow sudo
sudo pacman -S --needed libnotify ccache
```

Die Entwicklungsbibliotheken hängen vom Release und den gewählten Funktionen ab. Beachte die [Build-Hinweise von Conky](https://github.com/brndnmtthws/conky). CMake prüft die Bibliotheken beim Konfigurieren. Mit `--verbose` siehst du die vollständige Ausgabe.

## Direkt starten

Du brauchst nur [update-conky.py](update-conky.py). Das Skript enthält alle Standardwerte. Die folgenden Aufrufe ändern deine Conky-Installation nicht.

```bash
python3 update-conky.py --check-dependencies
python3 update-conky.py --dry-run
python3 update-conky.py --check
```

Für die eigentliche Installation oder Aktualisierung führe `python3 update-conky.py` aus. Bei Bedarf fragt das Skript über sudo nach Root-Rechten. Mit `python3 update-conky.py --verbose --no-restart` siehst du die Build-Ausgabe und lässt laufende Instanzen unangetastet. Alternativ kannst du einmal `chmod +x update-conky.py` ausführen und danach `./update-conky.py` verwenden.

## Optionale Konfiguration

```bash
python3 update-conky.py --init-config
python3 update-conky.py --show-config
```

`--init-config` legt `update-conky.toml` neben der tatsächlichen Python-Datei an, auch beim Aufruf über einen symbolischen Link. Eine vorhandene Datei bleibt unverändert. Alternativ kannst du die [Vorlage](update-conky.example.toml) kopieren. Die persönliche TOML-Datei wird von Git ignoriert. Fehlende Einträge erben die eingebauten Standardwerte. Relative Pfade bei `--config` beziehen sich auf das aktuelle Arbeitsverzeichnis.

| Einstellung      | Vorgabe           | Bedeutung                                                                        |
| ---------------- | ----------------- | -------------------------------------------------------------------------------- |
| `target_user`    | `""`              | Automatisch der aufrufende Benutzer. Für Root-Cron den Desktop-Benutzer angeben. |
| `build_user`     | `"conky-builder"` | Separates Systemkonto für Git und Build. Wird bei Bedarf angelegt.               |
| `build_root`     | `"/tmp"`          | Temporärer Arbeitsbereich. Bei tmpfs auf freien RAM achten.                      |
| `install_prefix` | `"/usr/local"`    | Ziel für die manuelle Installation außerhalb der Paketverwaltung.                |
| `jobs`           | `0`               | Alle verfügbaren CPUs. Ein kleinerer positiver Wert begrenzt die Parallelität.   |
| `language`       | `"de"`            | Desktop-Meldungen auf Deutsch oder mit `"en"` auf Englisch.                      |
| `notifications`  | `true`            | Meldungen über den D-Bus der Benutzersitzung.                                    |
| `restart`        | `true`            | Bereits laufende Instanzen nach dem Update neu starten.                          |
| `ccache`         | `true`            | Compiler-Cache verwenden, sofern installiert.                                    |

Unter `[cmake]` stehen alle Schalter als TOML-Wahrheitswerte. X11, Wayland, Lua/Cairo, Imlib2, RSVG und NVIDIA NVML sind aktiviert. Ohne NVML setze `BUILD_NVIDIA_NVML = false`. Lass `RELEASE = true` gesetzt. Änderungen der CMake-Schalter lösen einen Neubau aus. Bei einer vorhandenen Installation ohne gespeicherte Einstellungen passiert das einmalig auch bei gleicher Version. Eine lokal neuere Version bleibt standardmäßig erhalten. Die stabile Version ersetzt eine gleich nummerierte Vorabversion wie `1.26.3-pre`.

## Optionen

| Aufruf oder Option     | Wirkung                                                                                   |
| ---------------------- | ----------------------------------------------------------------------------------------- |
| Ohne Argumente         | Prüfen und bei Bedarf installieren. Fordert bei Bedarf über sudo Root-Rechte an.          |
| `--check`              | Ohne Root prüfen und bei Bedarf benachrichtigen.                                          |
| `--dry-run`            | Ohne Root den Plan anzeigen, ohne Benachrichtigung oder Installation.                     |
| `--init-config`        | Neue Konfigurationsdatei anlegen.                                                         |
| `--show-config`        | Effektive Konfiguration als JSON anzeigen.                                                |
| `--check-dependencies` | Grundwerkzeuge und optionale Programme prüfen.                                            |
| `--config DATEI`       | Andere TOML-Datei verwenden.                                                              |
| `--jobs 4`             | Für diesen Aufruf vier parallele Aufträge verwenden.                                      |
| `--version 1.26.3`     | Dieses stabile Release auswählen, auch für ein Downgrade. Kein dauerhaftes Festschreiben. |
| `--force`              | Zielversion erneut bauen, auch bei einer neueren lokalen Version.                         |
| `--no-restart`         | Laufende Prozesse unangetastet lassen.                                                    |
| `--no-notify`          | Desktop-Meldungen unterdrücken.                                                           |
| `--rollback`           | Letzten gesicherten Dateistand wiederherstellen.                                          |
| `-v`, `--verbose`      | Vollständige Build-Ausgabe anzeigen.                                                      |
| `-h`, `--help`         | Aufrufsyntax anzeigen.                                                                    |

## Cron und Wiederherstellung

Setze für einen Root-Cronjob in der TOML-Datei **vor** `[cmake]` den Wert `target_user = "roman"`. Ersetze `roman` durch deinen Benutzernamen. Verwende für automatische Root-Aufrufe nur ein Verzeichnis, in dem unprivilegierte Benutzer weder Skript noch Konfiguration austauschen können. Das gilt auch für die übergeordneten Verzeichnisse. Verwende dafür keine beschreibbare Git-Arbeitskopie.

Bei der Umstellung musst du einen alten Cron-Eintrag für `/usr/local/sbin/update-conky` ersetzen, sonst läuft weiterhin die alte Version. Beispiel für einen täglichen Lauf um 04:15 Uhr mit `sudo crontab -e`, wobei du den absoluten Beispielpfad anpasst.

```cron
15 4 * * * /usr/bin/python3 -I /pfad/zu/update-conky.py
```

Eine Sperre verhindert parallele Installationen. Der Updater schreibt keine dauerhaften Fehlerprotokolle. Bei einem Build-Fehler zeigt er standardmäßig bis zu 80 Zeilen aus den letzten 64 KiB des fehlgeschlagenen Schritts an.

Vor dem Kopieren sichert der Updater betroffene reguläre Dateien unter `/var/lib/update-conky`. Er ersetzt Dateien einzeln, aktualisiert den Bibliothekscache und prüft die Version. Bei einem Fehler in dieser Phase stellt er die Sicherung automatisch wieder her. Ein Fehler beim anschließenden Desktop-Neustart lässt die geprüfte Installation bestehen. Bei einem Abbruch mit offener Sicherung fordert der nächste Lauf zur Wiederherstellung auf.

```bash
python3 update-conky.py --rollback
```

Es gibt eine Sicherungsstufe. Eine Wiederherstellung verbraucht sie und überschreibt spätere Änderungen an den betroffenen Dateien. Nach einer Erstinstallation entfernt `--rollback --no-restart` die neu installierten Dateien. Beende Conky in diesem Fall vorher. Ein späterer Cronlauf kann dieselbe Version erneut installieren.

Nur Prozesse des Zielbenutzers mit dem exakten Pfad zum installierten Binary werden neu gestartet. Argumente, Arbeitsverzeichnis und Sitzungsumgebung bleiben erhalten. Eine parallele Installation unter `/usr/bin/conky` und der KDE-Autostart bleiben unverändert.

## Tests

Führe im Quellverzeichnis `python3 -B tests/test_update.py` aus. Die Tests laufen ohne Netzwerk und Root-Rechte.
