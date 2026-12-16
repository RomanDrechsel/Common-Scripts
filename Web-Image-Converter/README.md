# img2picture

[🇩🇪 Deutsch](README.de.md)

Convert still images from Bash or Zsh. Use `png photo.jpg` for one format or `img2picture photo.jpg` to create AVIF, WebP and PNG alongside the original JPEG. The command creates image files at the original resolution. See the HTML example below for using them on a website.

## Installation

Extract the folder to `~/.local/share/img2picture` or adjust the paths below. Use Python 3.9+ with Pillow 11.3+ built with the required codecs. A current Python version is recommended. No external converters are required.

If your distribution already supplies Python and Pillow, try this first.

```sh
. "$HOME/.local/share/img2picture/load.sh"
img2picture --check
```

If Pillow or an encoder is missing, use a dedicated virtual environment. Install Python 3 with venv and pip support through your distribution first (on Debian/Ubuntu, install `python3-venv` if needed).

```sh
cd "$HOME/.local/share/img2picture"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
IMG2PICTURE_PYTHON="$PWD/.venv/bin/python"
. ./load.sh
img2picture --check
```

Add the following to `~/.bashrc` or `~/.zshrc`. Omit the first line when using system Python. Start a new terminal. Bash uses `dirname` and `readlink -f` to locate the scripts.

```sh
IMG2PICTURE_PYTHON="$HOME/.local/share/img2picture/.venv/bin/python"
. "$HOME/.local/share/img2picture/load.sh"
```

Both `.` and `source` load functions into the current Bash or Zsh session. Executing the loader in a separate process cannot change the parent shell. The previous Zsh entry point `load.zsh.sh` still works. Check for conflicting aliases with `type png` before loading.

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

## HTML example

After `img2picture photo.jpg`, use the original JPEG as the fallback. For transparent graphics, use PNG as the fallback instead.

```html
<picture>
    <source srcset="photo.avif" type="image/avif">
    <source srcset="photo.webp" type="image/webp">
    <img src="photo.jpg" alt="Mountain lake at sunrise">
</picture>
```

## Limits and tests

Inputs must be readable by Pillow. Multi-frame images are rejected. Conversion applies EXIF orientation and uses 8-bit RGB or RGBA. RGB profiles are passed to the encoders. Other metadata such as EXIF and GPS is omitted from new files. Original files retain their metadata. Keep your originals, especially for high-bit-depth and CMYK images.

Run `python3 -B tests/test_cli.py -v` from this folder with the configured Python interpreter and all codecs available.
