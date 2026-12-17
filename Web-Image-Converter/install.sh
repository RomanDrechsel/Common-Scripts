#!/usr/bin/env bash
# Install the five commands system-wide as root or locally as a regular user.
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
if (( EUID == 0 ))
then
    prefix=/usr/local
    umask 022
else
    prefix="$HOME/.local"
fi

bin="$prefix/bin"
lib="$prefix/lib/img2picture"
commands=(png jpeg webp avif img2picture)
marker='# Managed by img2picture installer'
interpreter=${IMG2PICTURE_PYTHON:-python3}

if (( EUID == 0 ))
then
    interpreter=/usr/bin/python3
fi

if ! command -v "$interpreter" >/dev/null 2>&1
then
    printf 'Python interpreter missing: %s\n' "$interpreter" >&2
    exit 1
fi

if ! "$interpreter" -B "$root/src/python/img2picture.py" --check
then
    printf 'Some formats may be unavailable. See README for Pillow setup.\n' >&2
fi

for name in "${commands[@]}"
do
    target="$bin/$name"
    if [[ -L "$target" || -e "$target" && ! -f "$target" ]] || { [[ -f "$target" ]] && ! grep -Fxq "$marker" "$target"; }
    then
        printf 'Refusing to overwrite %s\n' "$target" >&2
        exit 1
    fi
done

mkdir -p -- "$bin" "$lib"
install -m 644 -- "$root"/src/python/*.py "$lib/"
for name in "${commands[@]}"
do
    temporary=$(mktemp "$bin/.img2picture.XXXXXXXX")
    {
        printf '%s\n' '#!/usr/bin/env bash' "$marker"
        printf 'default_python=%q\n' "$interpreter"
        printf 'exec "${IMG2PICTURE_PYTHON:-$default_python}" -B %q "$@"\n' "$lib/$name.py"
    } > "$temporary"
    chmod 755 "$temporary"
    mv -fT -- "$temporary" "$bin/$name"
done

printf 'Installed commands in %s\n' "$bin"
if (( EUID == 0 ))
then
    exit 0
fi

case ":${PATH}:" in
    *:"$bin":*) ;;
    *) printf '%s\n' 'Add to your shell configuration: export PATH="$HOME/.local/bin:$PATH"' ;;
esac
