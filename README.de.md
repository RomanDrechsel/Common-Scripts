# Linux-Skripte

🇬🇧 [English](./README.md) · 🇩🇪 **Deutsch**

Eine Sammlung nützlicher Linux-Skripte für Automatisierung, Datensicherung und Softwareentwicklung.

## Verfügbare Skripte

| Skript | Sprache | Beschreibung |
| --- | --- | --- |
| [Font Subset](./Font-Subsets/) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg" width="24" alt="Python"> Python | Erstellt verkleinerte Schriftdateien in den Formaten WOFF2, WOFF, TTF oder OTF.<br /><br /> Das Skript durchsucht ein Verzeichnis samt Unterverzeichnissen, ermittelt die verwendeten Unicode-Zeichen und übernimmt nur diese Zeichen aus einer TTF- oder OTF-Schrift. |
| [Large Thunderbird / Betterbird Backup](./Large-Thunderbird-Backup/) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/bash/bash-original.svg" width="24" alt="Bash"> Bash | Sichert Einstellungen und E-Mails aus Thunderbird und Betterbird und ermöglicht die Wiederherstellung auch bei Profilen über 2 GB.<br /><br /> Das Skript erstellt ein ZIP-Archiv des Profils. Du kannst den Inhalt in ein neues Profil entpacken. |
| [Node.js Javascript Minifier](./Node-Javascript-Minifier) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/javascript/javascript-original.svg" width="24" alt="JavaScript" /> JavaScript | Verkleinert JavaScript-Dateien mit **esbuild**. Das Node.js-Kommandozeilenwerkzeug verarbeitet auch Dateien in Unterverzeichnissen. |
| [Node.js LESS Compiler](./Node-Less-Compiler) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/javascript/javascript-original.svg" width="24" alt="JavaScript" /> JavaScript | Kompiliert LESS-Dateien über die Node.js-Kommandozeile und erzeugt sowohl reguläre CSS-Dateien (`.css`) als auch minimierte Fassungen (`.min.css`). |
| [Bash Remote SSH / rsync Helper](./Shell-Remote-SSH/) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/bash/bash-original.svg" width="24" alt="Bash"> Bash | Lädt Dateien auf einen entfernten Linux-Server hoch und synchronisiert Verzeichnisse mit `rsync` über SSH. Die Bash-Funktionen lassen sich in anderen Skripten wiederverwenden. |
| [Toggle Sounds](./Toggle-Sounds/) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/bash/bash-original.svg" width="24" alt="Bash"> Bash | Steuert die Musik- und Videowiedergabe in MPRIS-kompatiblen Browsern und Mediaplayern mit einem einzigen Tastenkürzel.<br /><br /> Mit `--mute` schaltet das Skript zusätzlich die Standard-Audioausgabe stumm. Beim nächsten Tastendruck hebt es die Stummschaltung auf und setzt die Wiedergabe nur in den zuvor von ihm pausierten Playern fort. |
| [Update Conky](./Update-Conky/) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg" width="24" alt="Python"> Python | Kompiliert und installiert stabile Conky-Versionen aus dem Quellcode. Du kannst die Build-Optionen in einer TOML-Datei festlegen, vor dem Quellcode-Download die Abhängigkeiten prüfen und bei Bedarf die letzte Installation rückgängig machen. |
| [Web Image Converter](./Web-Image-Converter/) | <img src="https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.svg" width="24" alt="Python"> Python | Wandelt Bilder mit Pillow in AVIF, WebP, JPEG oder PNG um. Der Befehl `img2picture` erzeugt ein direkt verwendbares HTML-Element (`<picture>`) und sortiert die Bildquellen nach Dateigröße, die kleinste zuerst.                                |

## Lizenz und Autor

Copyright © 2026 **Roman Drechsel** — [roman-drechsel.de](https://roman-drechsel.de).

Dieses Projekt steht unter der **GNU General Public License v3.0 (GPL-3.0-only)**.

Unter den Bedingungen der GNU GPL v3.0 darfst du diese Software verwenden, ändern und weitergeben, auch für kommerzielle Zwecke.

Den vollständigen Lizenztext findest du in der Datei [`LICENSE`](LICENSE) oder auf der [Website der GNU GPL v3.0](https://www.gnu.org/licenses/gpl-3.0.en.html).

## Entwicklung mit KI-Unterstützung

Bei der Erstellung dieser Skripte und ihrer Dokumentation kam teilweise künstliche Intelligenz (KI) zum Einsatz, darunter ChatGPT. Auch mit KI-Unterstützung erstellter Code kann Fehler enthalten. Prüfe und teste die Skripte für deinen Einsatzzweck, insbesondere bevor du dich auf automatisierte Sicherungen oder Wiederherstellungen verlässt.
