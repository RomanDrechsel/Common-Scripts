#!/bin/sh
# Install the shared module next to the executable entry points.
set -eu

cd "$(dirname "$0")"
destination=${1:-/usr/local/bin}

install -d -- "$destination"
install -m 644 -- src/python/image_converter.py "$destination/image_converter.py"

for command_name in avif webp jpeg png img2picture
do
    install -m 755 -- "src/python/$command_name.py" "$destination/$command_name"
done

install -m 755 -- src/python/jpeg.py "$destination/jpg"
