# img2picture

[🇬🇧 English](README.md)

Mit `png foto.jpg` wandelst du ein einzelnes Bild um. Mit `img2picture foto.jpg` erzeugst du AVIF, WebP und PNG neben dem ursprünglichen JPEG. Die Auflösung bleibt erhalten. Nach erfolgreicher Konvertierung gibt `img2picture` ein fertiges `<picture>`-Element aus. Damit kannst du die übertragene Datenmenge auf deiner Webseite reduzieren. Der Browser kann die kleinste unterstützte Variante laden.

## Installation

Führe im Projektverzeichnis nur die beiden Befehle für deine Distribution aus.

Das Skript prüft die Bildformate und installiert die fünf Befehle unter `/usr/local/bin` sowie die Python-Dateien unter `/usr/local/lib/img2picture`. Für Updates genügt es, `sudo ./install.sh` erneut auszuführen.

Für alle vier Formate empfiehlt sich Pillow ab Version 11.3 mit AVIF- und WebP-Unterstützung. Bei älteren Paketen fehlen möglicherweise einzelne Encoder.

### Manjaro / Arch Linux

```bash
sudo pacman -S --needed python python-pillow
sudo ./install.sh
```

### Debian / Ubuntu / Linux Mint

```bash
sudo apt install python3 python3-pil
sudo ./install.sh
```

### Fedora

```bash
sudo dnf install python3 python3-pillow
sudo ./install.sh
```

### openSUSE Tumbleweed

```bash
sudo zypper install python3 python3-Pillow
sudo ./install.sh
```

### Gentoo

```bash
sudo emerge --ask dev-lang/python dev-python/pillow
sudo ./install.sh
```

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

## Bildvarianten schrittweise hinzufügen

```sh
png datei.jpg
webp datei.jpg > picture.html
```

Alle fünf Befehle geben nach erfolgreicher Verarbeitung HTML aus. Liegt anfangs nur `datei.jpg` vor, enthält der erste Block JPEG und PNG. Beim zweiten Aufruf findet das Skript die bereits erzeugte PNG-Datei und gibt JPEG, PNG und WebP nach Dateigröße sortiert aus. Mit `--alt` setzt du den Alternativtext, mit `--no-html` unterdrückst du das HTML.

Das Skript durchsucht nur den Zielordner. Der Basisname muss exakt übereinstimmen, einschließlich Groß- und Kleinschreibung. Bei `.jpg`, `.jpeg`, `.png`, `.webp` und `.avif` spielt die Schreibweise der Endung keine Rolle. Auch mehrere Dateien desselben Formats erscheinen in der Liste. Die Suche prüft weder Bildinhalt noch Aktualität. Entferne veraltete Varianten vor der Veröffentlichung.

## Bilddaten auf Webseiten reduzieren

```sh
img2picture --alt "Bergsee bei Sonnenaufgang" foto.jpg > picture.html
```

Für jedes erfolgreich verarbeitete Bild vergleicht das Skript die Dateigrößen in Bytes und sortiert alle gefundenen `<source>`-Elemente aufsteigend. Das Original zählt mit, wenn es bereits JPEG, PNG, WebP oder AVIF ist. Der Browser wählt die erste unterstützte Quelle. Er muss dazu die Dateien nicht vorab herunterladen und vergleichen.

Angenommen, WebP ist bei diesem Foto am kleinsten, gefolgt von AVIF, JPEG und PNG. Dann erhältst du folgendes HTML.

```html
<picture>
    <source srcset="foto.webp" type="image/webp">
    <source srcset="foto.avif" type="image/avif">
    <source srcset="foto.jpg" type="image/jpeg">
    <source srcset="foto.png" type="image/png">
    <img src="foto.jpg" alt="Bergsee bei Sonnenaufgang">
</picture>
```

Das abschließende `<img>` verwendet die kleinste verfügbare JPEG- oder PNG-Datei als Fallback. Fehlen beide Formate, wird die kleinste gefundene Datei verwendet. Sie steht zusätzlich an ihrer Größenposition in der Quellenliste, damit auch ein besonders kleines JPEG oder PNG zuerst gewählt werden kann.

- Ohne Umleitung erscheint der Code im Terminal. Auf `stdout` steht nur HTML, auf `stderr` stehen Größen und Meldungen. Bei einem Fehler entfällt der HTML-Block für das betroffene Bild. Mit `--no-html` erhältst du die bisherige Ausgabe.
- Lade alle referenzierten Dateien hoch. Die URLs enthalten nur die Dateinamen. Liegen die Bilder in einem Unterordner, ergänze den Pfad in jedem `srcset` und in `src`. Sonderzeichen in Dateinamen werden URL-kodiert.
- `--alt` gilt für alle Bilder eines Aufrufs. Ohne Angabe bleibt `alt=""`. Ergänze für inhaltlich wichtige Bilder eine passende Beschreibung.
- Die Sortierung berücksichtigt nur die Dateigröße. JPEG ersetzt Transparenz durch die Hintergrundfarbe. Muss die Transparenz erhalten bleiben, entferne die JPEG-Quelle und verwende PNG im `<img>`. Die tatsächliche Ersparnis hängt vom Bild und vom Browser ab.

## Grenzen und Tests

Pillow muss die Eingabedatei lesen können. Bilder mit mehreren Frames oder Seiten werden abgewiesen. Die Konvertierung berücksichtigt die EXIF-Ausrichtung und verwendet RGB oder RGBA mit 8 Bit pro Kanal. RGB-Farbprofile werden an die Encoder übergeben. Weitere Metadaten wie EXIF und GPS entfallen in neu erzeugten Dateien. Die Originale behalten ihre Metadaten. Bewahre sie insbesondere bei höherer Farbtiefe oder CMYK auf.

Starte im Projektordner mit dem eingerichteten Python-Interpreter und allen Codecs den Testlauf über `python3 -B tests/test_cli.py -v`.
