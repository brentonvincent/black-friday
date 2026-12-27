#!/usr/bin/env bash
# Downloads Black Friday into ~/Games/BlackFriday and puts it into the app launcher.
# Everything stays in your home folder, and no administrator password is needed.
#   BLACKFRIDAY_DIR=/some/folder   puts it somewhere else
set -euo pipefail
url="${BLACKFRIDAY_URL:-https://github.com/brentonvincent/black-friday/releases/latest/download}"
games="${BLACKFRIDAY_DIR:-$HOME/Games}"; game="$games/BlackFriday"; file="BlackFriday-linux-x86_64.tar.zst"
stop() { echo "$1" >&2; exit 1; }

main() {
    [ "$(uname -s) $(uname -m)" = "Linux x86_64" ] || stop "Black Friday runs on 64 bit Linux only."
    for p in curl tar zstd sha256sum; do command -v "$p" > /dev/null || stop "Please install '$p' first, then run this line again."; done
    if [ -e "$game" ] && [ ! -f "$game/blackfriday.list" ]; then stop "There is a folder $game already that is not this game. Move it away, or choose another place with BLACKFRIDAY_DIR."; fi
    for p in $(pgrep -x blackfriday || true); do [ "$(readlink "/proc/$p/exe" || true)" != "$game/blackfriday" ] || stop "The game is running. Close it, then run this line again."; done
    mkdir -p "$games"; [ "$(df --output=avail -k "$games" | tail -1)" -gt 4500000 ] || stop "The download needs 4.5 GB of free space in $games."
    tmp="$(mktemp -d "$games/.blackfriday.XXXXXX")"; trap 'rm -rf "$tmp"' EXIT
    echo "Downloading Black Friday (about SIZE_GB GB) ..."
    curl -fL --retry 3 --progress-bar -o "$tmp/$file" "$url/$file" || stop "The download did not work. Is the internet there? Then run this line again."
    curl -fsSL --retry 3 -o "$tmp/$file.sha256" "$url/$file.sha256" || stop "The download did not work. Please run this line again."
    (cd "$tmp" && sha256sum --check --status "$file.sha256") || stop "The download arrived damaged. Please run this line again."
    echo "Unpacking ..."; tar -C "$tmp" -xf "$tmp/$file"; [ -x "$tmp/BlackFriday/play.sh" ] || stop "The download is not complete. Please run this line again."
    [ ! -e "$game" ] || mv "$game" "$tmp/before"; mv "$tmp/BlackFriday" "$game"; "$game/play.sh" --install

    need=""; lib() { ldconfig -p 2> /dev/null | grep -q "$1.*x86-64" || [ -e "/usr/lib/$1" ] || [ -e "/usr/lib64/$1" ]; }
    if command -v pacman > /dev/null; then how="sudo pacman -S --needed"; sdl=sdl3; vulkan=vulkan-icd-loader
    elif command -v dnf > /dev/null; then how="sudo dnf install"; sdl=SDL3; vulkan=vulkan-loader
    elif command -v apt > /dev/null; then how="sudo apt install"; sdl=libsdl3-0; vulkan=libvulkan1
    elif command -v zypper > /dev/null; then how="sudo zypper install"; sdl=libSDL3-0; vulkan=libvulkan1
    else how="Install with your package manager:"; sdl="SDL 3"; vulkan="the Vulkan loader"; fi
    lib libSDL3.so.0 || need="$need $sdl"; lib libvulkan.so.1 || need="$need $vulkan"
    echo; [ -z "$need" ] || { echo "One thing is still missing on this computer. Run:"; echo; echo "    $how$need"; echo; }
    echo "Black Friday is installed. Start it from the app launcher, or with  $game/play.sh"
}
main "$@"
