# img2picture

[🇬🇧 English](README.md)

Mit `png foto.jpg` wandelst du ein einzelnes Bild um. Mit `img2picture foto.jpg` erzeugst du AVIF, WebP und PNG neben dem ursprünglichen JPEG. Die Auflösung bleibt erhalten. Unten findest du ein HTML-Beispiel, um die Dateien auf einer Webseite einzubinden.

## Installation

Entpacke den Ordner nach `~/.local/share/img2picture` oder passe die Pfade an. Empfohlen sind eine aktuelle Python-Version ab 3.9 und Pillow ab 11.3 mit den benötigten Codecs. Externe Konverter brauchst du nicht.

Wenn Python und Pillow über deine Distribution installiert sind, probiere zuerst diese Befehle aus.

```sh
. "$HOME/.local/share/img2picture/load.sh"
img2picture --check
```

Fehlt Pillow oder ein Encoder, kannst du eine eigene virtuelle Umgebung verwenden. Installiere dafür zunächst Python 3 mit venv und pip über deine Paketverwaltung. Unter Debian und Ubuntu brauchst du dafür gegebenenfalls das Paket `python3-venv`.

```sh
cd "$HOME/.local/share/img2picture"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
IMG2PICTURE_PYTHON="$PWD/.venv/bin/python"
. ./load.sh
img2picture --check
```

Füge die folgenden Zeilen in deine `~/.bashrc` oder `~/.zshrc` ein. Wenn du das systemweite Python verwendest, entfällt die erste Zeile. Öffne anschließend ein neues Terminal. Bash benötigt zur Pfadermittlung `dirname` und `readlink -f`.

```sh
IMG2PICTURE_PYTHON="$HOME/.local/share/img2picture/.venv/bin/python"
. "$HOME/.local/share/img2picture/load.sh"
```

Sowohl `.` als auch `source` laden die Funktionen in die aktuelle Bash- oder Zsh-Sitzung. Wenn du das Skript in einem eigenen Prozess startest, stehen die Funktionen danach im Terminal nicht zur Verfügung. Der bisherige Einstieg über `load.zsh.sh` funktioniert in Zsh weiterhin. Mit `type png` kannst du vorher prüfen, ob schon ein gleichnamiger Alias existiert.

## Verwendung

| Befehl | Ergebnis |
| --- | --- |
| `png -c 9 "mein foto.jpg"` | Verlustfreie PNG-Kompression von 0 bis 9, Standard 9 |
| `jpeg -b "#294B72" logo.png` | `logo.jpg` mit einfarbigem Hintergrund, Standard Weiß |
| `webp -q lossless logo.png` | Verlustfreies WebP |
| `avif -q 80 *.jpg` | Eine AVIF-Datei pro JPEG |
| `img2picture -q 85 -c 6 -b white foto.tif` | AVIF, WebP, JPEG und PNG |
| `png -- -foto.jpg` | Dateiname mit führendem Minuszeichen |

- `-q, --quality` legt für JPEG, WebP und AVIF die Qualität von 1 bis 100 fest. Standard ist 85. Bei `img2picture` steuerst du die PNG-Kompression unabhängig davon mit `-c, --compression`. Der Einzelbefehl `png -q` teilt den Wert durch zehn, rundet ab und begrenzt das Ergebnis auf 9. Gib bei `png` nur eine der beiden Optionen an.
- `-b, --background, --transparent-to` ersetzt bei JPEG transparente Bereiche durch eine Farbe. Verwende einen englischen Farbnamen oder einen RGB-Hexwert in Anführungszeichen.
- Die Dateien entstehen im selben Ordner mit demselben Basisnamen. Vorhandene Quellformate werden übersprungen. Aus `foto.jpeg` wird also keine zusätzliche `foto.jpg`. Vorhandene Zieldateien führen ohne `-f, --force` zu einem Fehler. Eingabedateien und mehrfach beanspruchte Ziele bleiben innerhalb eines Aufrufs geschützt. Vermeide mehrere Quellen mit demselben Basisnamen.
- `--check` testet die benötigten Encoder im Arbeitsspeicher. Diese Prüfung läuft auch vor jeder Konvertierung. Fehlt AVIF, kannst du mit `png --check` oder `webp --check` einzelne Formate prüfen. Die verfügbaren Codecs hängen von deiner Pillow-Installation ab. Hilfe erhältst du mit `-h`. Der direkte Aufruf aus dem Projektordner funktioniert beispielsweise mit `python3 src/python/png.py foto.jpg`.
- Der Rückgabewert ist 0 bei Erfolg oder bereits passendem Format, 1 bei fehlenden Abhängigkeiten oder Dateifehlern, 2 bei ungültigen Optionen und 127 bei fehlendem Python-Interpreter im Shell-Aufruf. Bei Dateifehlern bleiben erfolgreiche Ausgaben erhalten.

## HTML-Beispiel

Nach `img2picture foto.jpg` kannst du das ursprüngliche JPEG als Ersatz für ältere Browser verwenden. Für transparente Grafiken bietet sich stattdessen PNG an.

```html
<picture>
    <source srcset="foto.avif" type="image/avif">
    <source srcset="foto.webp" type="image/webp">
    <img src="foto.jpg" alt="Bergsee bei Sonnenaufgang">
</picture>
```

## Grenzen und Tests

Pillow muss die Eingabedatei lesen können. Bilder mit mehreren Frames oder Seiten werden abgewiesen. Die Konvertierung berücksichtigt die EXIF-Ausrichtung und verwendet RGB oder RGBA mit 8 Bit pro Kanal. RGB-Farbprofile werden an die Encoder übergeben. Weitere Metadaten wie EXIF und GPS entfallen in neu erzeugten Dateien. Die Originale behalten ihre Metadaten. Bewahre sie insbesondere bei höherer Farbtiefe oder CMYK auf.

Starte im Projektordner mit dem eingerichteten Python-Interpreter und allen Codecs den Testlauf über `python3 -B tests/test_cli.py -v`.
