# Web Image Converter

[🇬🇧 English](README.md) · 🇩🇪 Deutsch

Konvertiere Einzelbilder für deine Website. Jeder Befehl gibt pro erfolgreich verarbeitetem Bild ein HTML-Element `<picture>` aus. Die Quellen sind nach aufsteigender Dateigröße sortiert. So kann der Browser die kleinste unterstützte Variante laden und die übertragene Datenmenge reduzieren.

## Installation unter Manjaro und Arch Linux

Du brauchst Python 3 und Pillow mit den gewünschten Encodern. Für alle Formate empfiehlt sich Pillow ab 11.3 mit AVIF- und WebP-Unterstützung. Eine virtuelle Umgebung ist optional. Wenn dein System-Python alle Encoder bereitstellt, brauchst du keine venv.

Führe diese Befehle im Verzeichnis mit `install.sh` aus. Prüfe vorab, ob gleichnamige Dateien in `/usr/local/bin` vorhanden sind. Die Installation ersetzt sie.

```bash
sudo pacman -S --needed python python-pillow
python3 src/python/img2picture.py --check
sudo ./install.sh
img2picture --check
```

Der Installer kopiert die Befehle ohne `.py` nach `/usr/local/bin`. Das gemeinsame Modul `image_converter.py` liegt daneben und muss dort bleiben. Die Befehle verwenden das erste `python3` im `PATH`. Wenn ein Encoder fehlt, prüfe mit `command -v python3`, ob eine aktive venv das System-Python verdeckt. Für ein einzelnes Format reicht der entsprechende Test, etwa `webp --check`.

Wenn `/usr/local/bin` im `PATH` steht, finden Bash und Zsh die Befehle direkt. Du kannst die bisherige Zeile zum Laden von `load.sh` aus `~/.bashrc` oder `~/.zshrc` entfernen. Öffne anschließend ein neues Terminal und prüfe mit `type -a img2picture`, ob eine alte Shell-Funktion den Befehl noch überlagert.

Für eine Installation nur für dich genügt `./install.sh "$HOME/.local/bin"`, sofern dieses Verzeichnis im `PATH` steht. Ohne Installation funktioniert auch `python3 src/python/img2picture.py foto.png`.

## Verwendung

| Befehl | Ergebnis |
| --- | --- |
| `img2picture foto.png > foto.html` | Alle vier Formate und das HTML in einer Datei |
| `avif -q 75 foto.png` | AVIF mit Qualität 75 |
| `webp -q lossless logo.png` | Verlustfreies WebP |
| `jpeg -b '#ffffff' logo.png` | JPEG mit weißem Hintergrund. `jpg` ist gleichwertig |
| `png -c 9 foto.jpg` | PNG mit höchster Kompressionsstufe |

Die Bilder landen neben der Eingabedatei. Ein bereits passendes Original bleibt unverändert, auch mit `--force`. Du kannst mehrere Eingaben übergeben, etwa `img2picture *.png > galerie.html`. Animierte und mehrseitige Dateien werden abgelehnt.

- `-q` bzw. `--quality` akzeptiert 1 bis 100 für AVIF, WebP und JPEG (Standard 85). Nur `webp` akzeptiert zusätzlich `lossless`.
- `-c` bzw. `--compression` setzt bei `png` und `img2picture` die PNG-Kompression von 0 bis 9 (Standard 9). Bei `png` kannst du alternativ `-q` verwenden. Die Kompression verändert die Bildqualität nicht.
- `-b`, `--background` oder `--transparent-to` legt bei `jpeg`, `jpg` und `img2picture` die deckende JPEG-Hintergrundfarbe fest (Standard Weiß).
- `-f` bzw. `--force` ersetzt vorhandene Ausgaben. Ohne diese Option führen bestehende Zieldateien zu einem Fehler.
- `--help` zeigt die Optionen des jeweiligen Befehls. `--check` testet die Encoder ohne Konvertierung.

## HTML-Ausgabe

Beispiel für `img2picture foto.png`, wenn AVIF am kleinsten ist und JPEG weniger Bytes als PNG benötigt.

```html
<picture>
  <source type="image/avif" srcset="foto.avif">
  <source type="image/webp" srcset="foto.webp">
  <source type="image/jpeg" srcset="foto.jpg">
  <source type="image/png" srcset="foto.png">
  <img src="foto.jpg" alt="">
</picture>
```

Der Browser wählt die erste unterstützte Quelle. Einzelbefehle berücksichtigen das erzeugte Format und das Original, sofern es AVIF, WebP, JPEG oder PNG ist. Als Rückfallbild dient die kleinere verfügbare JPEG- oder PNG-Datei, sonst die kleinste Variante. Bei transparenten Motiven kann JPEG deshalb den Hintergrund sichtbar verändern.

Die URLs enthalten nur die URL-kodierten Dateinamen. Lege die Bilder neben die Webseite oder passe die Pfade an. Ergänze für inhaltlich relevante Bilder einen passenden Alternativtext.

Bei der Konvertierung geht das HTML an `stdout`, Größenangaben und Fehler gehen an `stderr`. Schlägt eine Variante fehl, entfällt das HTML für diese Eingabe. Bereits erzeugte Dateien bleiben erhalten. Weitere Eingaben werden verarbeitet. Der Exitcode ist 0 bei Erfolg, 1 bei Verarbeitungsfehlern und 2 bei ungültigen Argumenten.
