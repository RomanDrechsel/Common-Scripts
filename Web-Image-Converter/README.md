# Web Image Converter

🇬🇧 English · [🇩🇪 Deutsch](README.de.md)

Convert still images for your website. Each command prints one HTML `<picture>` element per successful input. Sources appear in ascending order by file size so browsers can load the smallest supported variant and reduce transfer size.

## Installation on Manjaro and Arch Linux

You need Python 3 and Pillow with the encoders you plan to use. For all formats, use Pillow 11.3 or later with AVIF and WebP support. A virtual environment is optional. You can use the system Python directly if it provides the required encoders.

Run these commands from the directory containing `install.sh`. Check for existing files with the same names in `/usr/local/bin` first. The installer replaces them.

```bash
sudo pacman -S --needed python python-pillow
python3 src/python/img2picture.py --check
sudo ./install.sh
img2picture --check
```

The installer copies the commands to `/usr/local/bin` without the `.py` extension. Keep the shared module `image_converter.py` alongside them. The commands use the first `python3` on your `PATH`. If an encoder is missing, run `command -v python3` to see whether an active virtual environment takes precedence over system Python. For a single format, test just that command, for example `webp --check`.

If `/usr/local/bin` is on your `PATH`, Bash and Zsh find the commands directly. Remove the old line sourcing `load.sh` from `~/.bashrc` or `~/.zshrc`. Open a new terminal and run `type -a img2picture` to check for old shell functions that might still take precedence.

For a user-only installation, run `./install.sh "$HOME/.local/bin"` if that directory is on your `PATH`. To run directly from the source tree, use `python3 src/python/img2picture.py photo.png`.

## Usage

| Command | Result |
| --- | --- |
| `img2picture photo.png > photo.html` | All four formats and an HTML file |
| `avif -q 75 photo.png` | AVIF at quality 75 |
| `webp -q lossless logo.png` | Lossless WebP |
| `jpeg -b '#ffffff' logo.png` | JPEG with a white background. `jpg` works too |
| `png -c 9 photo.jpg` | PNG at maximum compression |

Images are saved beside the input. A matching original stays unchanged even with `--force`. Multiple inputs are supported, for example `img2picture *.png > gallery.html`. Animated and multipage files are rejected.

- `-q` or `--quality` accepts 1 to 100 for AVIF, WebP and JPEG (default 85). Only `webp` also accepts `lossless`.
- `-c` or `--compression` sets PNG compression from 0 to 9 (default 9) for `png` and `img2picture`. The `png` command also accepts `-q` as an alternative. Compression does not affect PNG image quality.
- `-b`, `--background` or `--transparent-to` sets the opaque JPEG background for `jpeg`, `jpg` and `img2picture` (default white).
- `-f` or `--force` replaces existing outputs. Otherwise existing targets trigger an error.
- `--help` shows command-specific options. `--check` tests the encoders without converting files.

## HTML output

Example for `img2picture photo.png` when AVIF is smallest and JPEG is smaller than PNG.

```html
<picture>
  <source type="image/avif" srcset="photo.avif">
  <source type="image/webp" srcset="photo.webp">
  <source type="image/jpeg" srcset="photo.jpg">
  <source type="image/png" srcset="photo.png">
  <img src="photo.jpg" alt="">
</picture>
```

The browser selects the first supported source. Single-format commands include the output and the original if it is AVIF, WebP, JPEG or PNG. The fallback is the smallest available JPEG or PNG, or the smallest variant if neither exists. For transparent images, selecting JPEG may visibly change the background.

URLs contain only URL-encoded filenames. Place the images beside the web page or adjust the paths. Add descriptive alt text for meaningful images.

During conversion, HTML goes to `stdout` and size reports and errors go to `stderr`. If any variant fails, the command omits HTML for that input, keeps completed files and continues with subsequent inputs. Exit codes are 0 for success, 1 for processing errors and 2 for invalid arguments.
