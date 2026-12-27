#!/bin/sh
# Starts Black Friday. First checks what this computer needs for it and says what to do when something is missing. Changes nothing by itself.
#   ./play.sh              play
#   ./play.sh --install    put Black Friday into the app launcher (your own user only)
#   ./play.sh --uninstall  take it out again
#   ./play.sh --check      only the check
here=$(dirname "$(readlink -f "$0")"); quiet=""
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"; icons="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"

say() {                                                     # in the terminal, or as a notification when started from the launcher. The second word: what stands above it
    printf '%s\n' "$1" >&2; above="Black Friday can't start"; [ -z "$2" ] || above="$2"
    if [ -z "$quiet" ] && [ ! -t 2 ] && command -v notify-send >/dev/null 2>&1; then notify-send -a "Black Friday" -u critical "$above" "$1"; fi
}
library() { ldconfig -p 2>/dev/null | grep -q "$1.*x86-64" || [ -e "/usr/lib/$1" ] || [ -e "/usr/lib/x86_64-linux-gnu/$1" ]; }
driver() { for f in /usr/share/vulkan/icd.d/$1 /etc/vulkan/icd.d/$1; do [ -e "$f" ] && return 0; done; return 1; }

check() {
    [ "$(uname -m)" = x86_64 ] || { say "This game needs a 64 bit Intel or AMD computer."; return 1; }
    [ -f "$here/blackfriday" ] && [ -f "$here/blackfriday.pak" ] || { say "Some game files are missing. Unpack the whole folder again."; return 1; }
    need=""; nvidia=""; amd=""
    library libSDL3.so.0 || need="$need sdl3"
    library libvulkan.so.1 || need="$need vulkan-icd-loader"
    for d in /sys/bus/pci/devices/*; do                     # graphics chips only, read from files, so a sleeping chip stays asleep
        case "$(cat "$d/class" 2>/dev/null)" in 0x03*) ;; *) continue ;; esac
        case "$(cat "$d/vendor" 2>/dev/null)" in 0x10de) nvidia=1 ;; 0x1002) amd=1 ;; esac
    done
    [ -n "$nvidia" ] && ! driver 'nvidia*' && need="$need nvidia-utils"
    [ -n "$amd" ] && [ -z "$nvidia" ] && ! driver 'radeon*' && need="$need vulkan-radeon"
    if [ -n "$need" ]; then say "Something is missing. Open a terminal and run:

    sudo pacman -S --needed$need

Then start the game again."; return 1; fi
    if [ -z "$nvidia$amd" ]; then
        if command -v supergfxctl >/dev/null 2>&1; then say "The NVIDIA chip of this laptop is switched off. Turn it on in the Omarchy menu (Toggle, Hybrid GPU), restart, and start the game again."
        else say "No NVIDIA or AMD graphics card was found. The game needs an RTX 2050, an RX 6600 or better."; fi
        return 1
    fi
    [ -n "$nvidia" ] && [ ! -e /proc/driver/nvidia/version ] && { say "The NVIDIA driver is installed but not running. This happens after a system update: restart the computer and start the game again."; return 1; }
    return 0
}

case "$1" in
    --install)
        case "$here" in *[\"\$\`\\%\|]*) say "The app launcher cannot start games from a folder with one of these signs in its name: \" \$ \` \\ % |   Rename the folder and try again."; exit 1 ;; esac
        dir=$(printf '%s' "$here" | sed 's/&/\\&/g')         # in sed a bare & would mean "what was found"
        mkdir -p "$apps" "$icons" && cp "$here/blackfriday.png" "$icons/blackfriday.png" && sed "s|@DIR@|$dir|g" "$here/blackfriday.desktop" > "$apps/blackfriday.desktop" &&
            echo "Black Friday is in the app launcher now. Keep this folder where it is: $here"
        exit ;;
    --uninstall) rm -f "$apps/blackfriday.desktop" "$icons/blackfriday.png"; echo "Black Friday is out of the app launcher. To delete the game, delete the folder $here"; exit ;;
    --check) quiet=1; check && echo "Everything is there."; exit ;;
esac

# A version that has just come in from another player (the game puts it into its place itself) has a file .first_start until its title screen was there. If it does not get that far, the version before it comes back.
first="$here/.first_start"; side="$(dirname "$here")/.$(basename "$here")"; old="$side.old"; [ -f "$old/.replaced" ] || old="$side.new"
if [ -f "$first" ] && [ -f "$old/.replaced" ] && [ -x "$old/blackfriday" ]; then {      # in braces: the shell has read all of this before the folders change places
    tries=$(grep -c "^start" "$first"); echo "start" >> "$first"
    if [ "$tries" -lt 2 ] && check; then
        (cd "$here" && exec ./blackfriday "$@"); code=$?
        if [ $code -eq 0 ] || [ ! -f "$first" ]; then exit $code; fi
    fi
    "$old/blackfriday" --put-back || exit 1; cd "$here"      # this folder is another one now
    say "The new version does not start on this computer. The one before it is back in its place." "Black Friday"
    for a do shift; [ "$a" = --rejoin ] || set -- "$@" "$a"; done
    cd "$here" && exec ./blackfriday "$@"; exit 1
}; fi
check || exit 1
cd "$here" && exec ./blackfriday "$@"
