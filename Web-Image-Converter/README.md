# img2picture

[🇩🇪 Deutsch](README.de.md)

Convert still images from Bash or Zsh. Use `png photo.jpg` for one format or `img2picture photo.jpg` to create AVIF, WebP and PNG alongside the original JPEG. The command creates image files at the original resolution. After a successful conversion, `img2picture` prints a ready-to-use `<picture>` element. This can reduce image transfer sizes on your website by letting the browser load the smallest supported variant.

## Installation

From the project directory, run only the two commands for your distribution.

The installer checks image format support and installs the five commands in `/usr/local/bin` and the Python files in `/usr/local/lib/img2picture`. To update, run `sudo ./install.sh` again.

For all four formats, use Pillow 11.3 or later with AVIF and WebP support. Older distribution packages may lack some encoders.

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

## Usage

| Command | Result |
| --- | --- |
| `png -c 9 "my photo.jpg"` | Lossless PNG compression from 0 to 9, default 9 |
| `jpeg -b "#294B72" logo.png` | `logo.jpg` with a solid background, default white |
| `webp -q lossless logo.png` | Lossless WebP |
| `avif -q 80 *.jpg` | One AVIF per JPEG |
| `img2picture -q 85 -c 6 -b white photo.tif` | AVIF, WebP, JPEG and PNG |
| `png -- -photo.jpg` | Filename beginning with a dash |

- `-q, --quality` accepts 1–100 for JPEG, WebP and AVIF (default 85). In `img2picture`, PNG uses `-c, --compression` independently. Standalone `png -q` divides by ten, rounds down and caps at 9. Use either option for standalone PNG.
- `-b, --background, --transparent-to` controls JPEG transparency replacement. Use a named color or quoted RGB hex code.
- Files use the input directory and stem. Matching formats are skipped, so `photo.jpeg` stays `photo.jpeg`. Existing targets cause an error unless you use `-f, --force`. Inputs and duplicate targets in the same invocation are protected. Avoid batches with identical stems.
- `--check` tests the requested encoders in memory. Each conversion runs this check first. If AVIF fails, try `png --check` or `webp --check` individually. Codec support depends on your Pillow build. Use `-h` for help or run directly with `python3 src/python/png.py photo.jpg` from the project directory.
- Exit codes are 0 for success or a matching format, 1 for dependency or file errors, 2 for invalid options and 127 for a missing Python interpreter in the shell. File errors do not roll back successful outputs.

## Add image variants incrementally

```sh
png photo.jpg
webp photo.jpg > picture.html
```

All five commands print HTML after successful processing. Starting with just `photo.jpg`, the first block includes JPEG and PNG. The second command finds the existing PNG and lists JPEG, PNG and WebP in file size order. Use `--alt` to set alternative text or `--no-html` to suppress HTML.

Only the output directory is scanned. The filename stem must match exactly, including case. Extensions `.jpg`, `.jpeg`, `.png`, `.webp` and `.avif` are matched case-insensitively. Multiple files of the same format are included. Discovery does not verify image contents or freshness. Remove outdated variants before publishing.

## Reduce image transfer sizes on your website

```sh
img2picture --alt "Mountain lake at sunrise" photo.jpg > picture.html
```

For each successful input, the script sorts all matching `<source>` elements by actual file size in bytes, smallest first. It includes the original if it is already JPEG, PNG, WebP or AVIF. The browser selects the first supported source without downloading all the candidates to compare them.

For example, if WebP is smallest, followed by AVIF, JPEG and PNG, the output looks like this.

```html
<picture>
    <source srcset="photo.webp" type="image/webp">
    <source srcset="photo.avif" type="image/avif">
    <source srcset="photo.jpg" type="image/jpeg">
    <source srcset="photo.png" type="image/png">
    <img src="photo.jpg" alt="Mountain lake at sunrise">
</picture>
```

The final `<img>` uses the smallest available JPEG or PNG as a fallback. If neither exists, it uses the smallest matching file. That file also appears in the sorted sources so a particularly small JPEG or PNG can win.

- Without redirection, the code appears in your terminal. Only HTML goes to `stdout`. Sizes and diagnostics go to `stderr`. A failed input produces no HTML block for that image. Use `--no-html` for the previous output.
- Upload every referenced file. URLs contain only the filename. If images live in a subdirectory, add its path to every `srcset` and `src`. Special characters in filenames are URL-encoded.
- `--alt` applies to every image in one invocation. It defaults to `alt=""`. Supply meaningful descriptions for informative images.
- Ranking considers file size only. JPEG replaces transparency with the background color. To preserve transparency, remove the JPEG source and use PNG for `<img>`. Actual savings depend on the image and browser.

## Limits and tests

Inputs must be readable by Pillow. Multi-frame images are rejected. Conversion applies EXIF orientation and uses 8-bit RGB or RGBA. RGB profiles are passed to the encoders. Other metadata such as EXIF and GPS is omitted from new files. Original files retain their metadata. Keep your originals, especially for high-bit-depth and CMYK images.

Run `python3 -B tests/test_cli.py -v` from this folder with the configured Python interpreter and all codecs available.
