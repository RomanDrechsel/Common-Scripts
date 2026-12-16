# Source this file in Bash or Zsh.
if [ -n "${ZSH_VERSION:-}" ]
then
    _img2picture_root=${${(%):-%x}:A:h}
elif [ -n "${BASH_VERSION:-}" ]
then
    _img2picture_root=$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")") || return 1
else
    printf '%s\n' 'img2picture requires Bash or Zsh.' >&2
    return 1
fi

_img2picture_run()
{
    local script="$1"
    shift
    local interpreter="${IMG2PICTURE_PYTHON:-python3}"

    if ! command -v "$interpreter" >/dev/null 2>&1
    then
        printf 'img2picture: Python 3 not found (%s). Set IMG2PICTURE_PYTHON.\n' "$interpreter" >&2
        return 127
    fi

    "$interpreter" -B "$_img2picture_root/src/python/$script.py" -s "$script" "$@"
}

png()
{
    _img2picture_run png "$@"
}

jpeg()
{
    _img2picture_run jpeg "$@"
}

webp()
{
    _img2picture_run webp "$@"
}

avif()
{
    _img2picture_run avif "$@"
}

img2picture()
{
    _img2picture_run img2picture "$@"
}
