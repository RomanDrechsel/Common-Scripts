"""Shared image conversion and dependency checks for Bash and Zsh commands."""

import argparse
import os
import sys
from html import escape
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

try:
    from PIL import Image, ImageColor, ImageOps
except (ImportError, OSError) as exc:
    PILLOW_ERROR = str(exc)
else:
    PILLOW_ERROR = None

ENCODER_ERRORS = (OSError, ValueError, KeyError, RuntimeError, ImportError, OverflowError)
EXTENSIONS = {"avif": ".avif", "webp": ".webp", "jpeg": ".jpg", "png": ".png"}


def quality(value):
    """Parse a quality percentage or the lossless WebP setting."""
    if value.lower() == "lossless":
        return "lossless"

    number = int(value)
    if not 1 <= number <= 100:
        raise argparse.ArgumentTypeError("Quality must be between 1 and 100.")

    return number


def arguments(command, formats):
    """Parse and validate the options for the selected command."""
    description = "Convert still images to " + ", ".join(formats) + " and print HTML."
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("-s", "--script", help="Display name for usage text")
    parser.add_argument("--check", action="store_true", help="Test required encoders and exit")
    parser.add_argument("-f", "--force", action="store_true", help="Replace existing outputs")
    parser.add_argument("files", nargs="*", help="Input files")

    hint = "Quality 1–100 (default 85)"
    if command == "webp":
        hint += " or lossless"
    elif command == "png":
        hint = "Map 1–100 to PNG compression 0–9"

    parser.add_argument("-q", "--quality", type=quality, help=hint)
    if "png" in formats:
        parser.add_argument(
            "-c", "--compression", type=int, choices=range(10), help="PNG compression (default 9)"
        )

    if "jpeg" in formats:
        parser.add_argument(
            "-b", "--background", "--transparent-to", default="white",
            help="JPEG background (default white)"
        )

    if len(sys.argv) > 2 and sys.argv[1] in ("-s", "--script"):
        parser.prog = sys.argv[2]

    args = parser.parse_args()
    if not args.check and not args.files:
        parser.error("Provide at least one file or use --check.")

    if command != "webp" and args.quality == "lossless":
        parser.error("Only webp accepts -q lossless.")

    if command == "png" and args.compression is not None and args.quality is not None:
        parser.error("Use either -c or -q for PNG.")

    if "png" in formats and args.compression is None:
        args.compression = 9
        if command == "png" and args.quality is not None:
            args.compression = min(9, args.quality // 10)

    return args


def options(fmt, args):
    """Build Pillow encoder options for the requested format."""
    if fmt == "png":
        return {"compress_level": args.compression}

    if fmt == "webp":
        if args.quality == "lossless":
            return {"lossless": True, "method": 6, "exact": True}
        return {"quality": args.quality or 85, "method": 6}

    if fmt == "avif":
        return {"quality": args.quality or 85, "speed": 4}

    return {"quality": args.quality or 85}


def check_encoders(formats, args):
    """Test each requested encoder with an in-memory image."""
    success = True
    for fmt in formats:
        try:
            mode = "RGBA"
            if fmt == "jpeg":
                mode = "RGB"

            with Image.new(mode, (16, 16)) as sample:
                sample.save(BytesIO(), format=fmt.upper(), **options(fmt, args))
        except ENCODER_ERRORS as error:
            print(
                f"Error: {fmt.upper()} encoder unavailable ({error}). "
                f"Install Pillow with {fmt.upper()} support.",
                file=sys.stderr
            )
            success = False
        else:
            if args.check:
                print(f"{fmt.upper()}: OK")

    return success


def readable_size(size):
    """Format a byte count using binary units."""
    for unit in ("B", "KiB", "MiB"):
        if size < 1024:
            return f"{size:g} {unit}"
        size = round(size / 1024, 2)

    return f"{size:g} GiB"


def save_image(image, destination, fmt, args):
    """Write an image without replacing existing files unless requested."""
    output = image
    if fmt == "jpeg" and image.mode == "RGBA":
        output = Image.new("RGB", image.size, args.background)
        output.paste(image, mask=image.getchannel("A"))

    settings = options(fmt, args)
    if "icc_profile" in image.info:
        settings["icc_profile"] = image.info["icc_profile"]

    # Exclusive creation also works on filesystems without hard links.
    if not args.force:
        with destination.open("xb") as stream:
            try:
                output.save(stream, format=fmt.upper(), **settings)
                stream.flush()
            except BaseException:
                destination.unlink()
                raise
        return

    # Keep existing files intact until the replacement has been encoded.
    with TemporaryDirectory(dir=str(destination.parent)) as directory:
        temporary = Path(directory) / destination.name
        output.save(temporary, format=fmt.upper(), **settings)
        os.replace(temporary, destination)


def load_image(source):
    """Load a single frame and apply its EXIF orientation."""
    with Image.open(source) as opened:
        if getattr(opened, "n_frames", 1) != 1:
            raise ValueError("Only single-frame images are supported.")

        original_format = opened.format.lower()
        oriented = ImageOps.exif_transpose(opened)
        mode = "RGB"
        if "A" in oriented.getbands() or "transparency" in oriented.info:
            mode = "RGBA"

        image = oriented.convert(mode)
        image.info.clear()
        if oriented.mode in ("RGB", "RGBA") and oriented.info.get("icc_profile"):
            image.info["icc_profile"] = oriented.info["icc_profile"]

    return image, original_format


def picture_html(variants):
    """Build relative image URLs in ascending byte order with a legacy fallback."""
    ordered = sorted(variants.items(), key=lambda item: item[1].stat().st_size)
    urls = {fmt: escape(quote(path.name)) for fmt, path in ordered}
    legacy = (url for fmt, url in urls.items() if fmt in ("jpeg", "png"))
    fallback = next(legacy, next(iter(urls.values())))
    lines = ["<picture>"]
    for fmt, url in urls.items():
        lines.append(f'  <source type="image/{fmt}" srcset="{url}">')

    lines.extend([f'  <img src="{fallback}" alt="">', "</picture>"])
    return "\n".join(lines)


def write_variant(source, image, fmt, args, destination):
    """Report conversion statistics separately from the HTML output."""
    original_size = source.stat().st_size
    save_image(image, destination, fmt, args)
    size = destination.stat().st_size
    print(
        f"{source} → {destination}  {readable_size(original_size)} → "
        f"{readable_size(size)} ({size / original_size - 1:+.1%})",
        file=sys.stderr
    )


def convert(source, formats, args, inputs, targets):
    """Emit one picture element only when all requested outputs succeeded."""
    image, original_format = load_image(source)
    variants = {}
    if original_format in EXTENSIONS:
        variants[original_format] = source

    success = True
    for fmt in formats:
        if original_format == fmt:
            print(f"Skip {source} (already {fmt.upper()})", file=sys.stderr)
            continue

        destination = source.with_suffix(EXTENSIONS[fmt])
        try:
            key = destination.resolve()
            if key in inputs or key in targets:
                raise ValueError("Output conflicts with an input or another output.")

            targets.add(key)
            write_variant(source, image, fmt, args, destination)
            variants[fmt] = destination
        except FileExistsError:
            print(f"Error: {destination} exists. Use --force to replace it.", file=sys.stderr)
            success = False
        except ENCODER_ERRORS as error:
            print(f"Error writing {destination}: {error}", file=sys.stderr)
            success = False

    if success:
        print(picture_html(variants))

    return success


def main(command):
    """Run the selected conversion command and return its exit status."""
    formats = [command]
    if command == "img2picture":
        formats = list(EXTENSIONS)

    args = arguments(command, formats)
    if PILLOW_ERROR is not None:
        print(
            f"Error: Pillow unavailable ({PILLOW_ERROR}). "
            f"Install Pillow in {sys.executable} (see README).",
            file=sys.stderr
        )
        return 1

    if not check_encoders(formats, args):
        print(
            "For all formats use Pillow >= 11.3 with AVIF and WebP support. See README.",
            file=sys.stderr
        )
        return 1

    if "jpeg" in formats:
        try:
            args.background = ImageColor.getrgb(args.background)
            if len(args.background) != 3:
                raise ValueError("JPEG background must be opaque.")
        except ValueError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 2

    if args.check:
        return 0

    sources = [Path(name) for name in args.files]
    try:
        inputs = {path.resolve() for path in sources}
    except (OSError, RuntimeError) as error:
        print(f"Error resolving inputs: {error}", file=sys.stderr)
        return 1
    targets = set()
    status = 0

    for source in sources:
        try:
            if not convert(source, formats, args, inputs, targets):
                status = 1
        except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError) as error:
            print(f"Error reading {source}: {error}", file=sys.stderr)
            status = 1

    return status
