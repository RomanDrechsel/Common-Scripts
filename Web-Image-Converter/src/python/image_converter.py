"""Shared image conversion and dependency checks for Bash and Zsh commands."""

import argparse
import os
import sys
from html import escape
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

EXTENSIONS = {"avif": ".avif", "webp": ".webp", "jpeg": ".jpg", "png": ".png"}


def quality(value):
    if value.lower() == "lossless":
        return "lossless"

    number = int(value)
    if not 1 <= number <= 100:
        raise argparse.ArgumentTypeError("Quality must be between 1 and 100.")

    return number


def arguments(command, formats):
    parser = argparse.ArgumentParser(prog=command, description="Convert still images to " + ", ".join(formats) + ".")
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
        parser.add_argument("-c", "--compression", type=int, choices=range(10), help="PNG compression (default 9)")

    if "jpeg" in formats:
        parser.add_argument("-b", "--background", "--transparent-to", default="white", help="JPEG background (default white)")

    parser.description += " Print size-sorted <picture> HTML on success."
    parser.add_argument("--alt", default="", help="Alternative text for the image")
    parser.add_argument("--no-html", action="store_true", help="Suppress HTML output")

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
    if fmt == "png":
        return {"compress_level": args.compression}

    if fmt == "webp":
        if args.quality == "lossless":
            return {"lossless": True, "method": 6, "exact": True}
        return {"quality": args.quality or 85, "method": 6}

    if fmt == "avif":
        return {"quality": args.quality or 85, "speed": 4}

    return {"quality": args.quality or 85}


def check_encoders(image, formats, args):
    success = True
    for fmt in formats:
        try:
            mode = "RGBA"
            if fmt == "jpeg":
                mode = "RGB"

            with image.new(mode, (16, 16)) as sample:
                sample.save(BytesIO(), format=fmt.upper(), **options(fmt, args))
        except Exception as error:
            print(f"Error: {fmt.upper()} encoder unavailable ({error}). Install Pillow with {fmt.upper()} support.", file=sys.stderr)
            success = False
        else:
            if args.check:
                print(f"{fmt.upper()}: OK")

    return success


def readable_size(size):
    for unit in ("B", "KiB", "MiB", "GiB"):
        if size < 1024 or unit == "GiB":
            return f"{size:g} {unit}"
        size = round(size / 1024, 2)


def save_image(image, destination, fmt, args, image_module):
    output = image
    if fmt == "jpeg" and image.mode == "RGBA":
        output = image_module.new("RGB", image.size, args.background)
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


def picture_html(source, alt):
    """Include every same-stem variant, even when created by an earlier call."""
    formats = {extension: fmt for fmt, extension in EXTENSIONS.items()}
    formats[".jpeg"] = "jpeg"
    variants = []

    for path in source.parent.iterdir():
        if path.stem != source.stem:
            continue

        fmt = formats.get(path.suffix.lower())
        if fmt and path.is_file():
            variants.append((path.stat().st_size, path.name, fmt))

    if not variants:
        raise ValueError("No matching image files found for HTML output.")

    # Use the filename as a stable tie-breaker for equal sizes.
    variants.sort()
    fallback = next((name for _, name, fmt in variants if fmt in ("jpeg", "png")), variants[0][1])
    lines = ["<picture>"]
    for _, name, fmt in variants:
        url = quote(name, safe="")
        lines.append(f'    <source srcset="{url}" type="image/{fmt}">')

    url = quote(fallback, safe="")
    lines.append(f'    <img src="{url}" alt="{escape(alt)}">')
    lines.append("</picture>")
    return "\n".join(lines)


def convert(source, formats, args, image_module, image_ops, inputs, targets):
    original_size = source.stat().st_size
    with image_module.open(source) as opened:
        if getattr(opened, "n_frames", 1) != 1:
            raise ValueError("Only single-frame images are supported.")

        original_format = opened.format.lower()
        oriented = image_ops.exif_transpose(opened)
        mode = "RGB"
        if "A" in oriented.getbands() or "transparency" in oriented.info:
            mode = "RGBA"

        image = oriented.convert(mode)
        image.info.clear()
        if oriented.mode in ("RGB", "RGBA") and oriented.info.get("icc_profile"):
            image.info["icc_profile"] = oriented.info["icc_profile"]

    success = True
    emit_html = not args.no_html
    log = sys.stdout
    if emit_html:
        log = sys.stderr

    for fmt in formats:
        if original_format == fmt:
            print(f"Skip {source} (already {fmt.upper()})", file=log)
            continue

        destination = source.with_suffix(EXTENSIONS[fmt])
        key = destination.resolve()
        try:
            if key in inputs or key in targets:
                raise ValueError("Output conflicts with an input or another output.")

            targets.add(key)
            save_image(image, destination, fmt, args, image_module)
            size = destination.stat().st_size
            print(f"{source} → {destination}  {readable_size(original_size)} → {readable_size(size)} ({size / original_size - 1:+.1%})", file=log)
        except FileExistsError:
            print(f"Error: {destination} exists. Use --force to replace it.", file=sys.stderr)
            success = False
        except Exception as error:
            print(f"Error writing {destination}: {error}", file=sys.stderr)
            success = False

    if success and emit_html:
        print(picture_html(source, args.alt))

    return success


def main(command):
    formats = [command]
    if command == "img2picture":
        formats = list(EXTENSIONS)

    args = arguments(command, formats)
    try:
        from PIL import Image, ImageColor, ImageOps
    except (ImportError, OSError) as error:
        print(f"Error: Pillow unavailable ({error}). Install Pillow in {sys.executable} (see README).", file=sys.stderr)
        return 1

    if not check_encoders(Image, formats, args):
        print("For all formats use Pillow >= 11.3 with AVIF and WebP support. See README.", file=sys.stderr)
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
            if not convert(source, formats, args, Image, ImageOps, inputs, targets):
                status = 1
        except Exception as error:
            print(f"Error reading {source}: {error}", file=sys.stderr)
            status = 1

    return status
