#!/usr/bin/env bash
# The way to a newer version as a player sees it: the real game, started with its play.sh, full screen on the invisible desktop of wayland.sh, with a real mouse and a real keyboard. Three evenings:
#   1. Sam and Alex have the older version. Alex types the password of Sam's room once and is in.
#   2. Sam has the newer one. Alex starts his game, clicks the room under "Recent rooms", reads the question and clicks "Get it". From then on he touches nothing: the game ends, starts again
#      as the new version and stands in Sam's lobby. They play, he leaves, and the main menu shows him what is new.
#   3. Alex starts the game from its entry in the app launcher.
#   tools/gpu.sh light tests/scripts/wayland_update.sh <finished game, older> <finished game, newer> <folder for the pictures>        DESKTOP=hyprland before it: on the desktop of the players
# In the folder afterwards: pictures of every step and a film from the click on the room to the match. Both games are copied first. Sam is a copy without a window. Everything lives in a network that contains nobody else. BF_UPDATE_TEST=1 before it when the two are signed with the key of the tests.
set -u; here="$(cd "$(dirname "$0")" && pwd)"; old="$(readlink -f "${1:?older game}")"; new="$(readlink -f "${2:?newer game}")"; out="$(readlink -m "${3:?folder}")"
for g in "$old" "$new"; do [ -x "$g/play.sh" ] && [ -f "$g/blackfriday.list" ] || { echo "wayland_update: $g is not a finished game"; exit 2; }; done
case "${4:-}" in                                            # the player stays the ordinary user in there (Hyprland does not start for "root"), and the rights to build the network are given up right after it
    "") exec unshare -Un --map-current-user --keep-caps --kill-child --fork "$0" "$old" "$new" "$out" network ;;
    network) ip link set lo up && ip link add home0 type dummy && ip addr add 192.168.77.2/24 brd + dev home0 && ip link set home0 up || { echo "wayland_update: no network of our own"; exit 1; }
        exec setpriv --ambient-caps=-all --inh-caps=-all "$0" "$old" "$new" "$out" go ;;
esac
mkdir -p "$here/../../build/two" "$out"; tmp=$(mktemp -d "$(cd "$here/../../build/two" && pwd)/window.XXXXXX"); sam=0; trap '[ $sam = 0 ] || kill $sam 2>/dev/null; rm -rf "$tmp"' EXIT
mkdir -p "$tmp/Alex" "$tmp/Sam" "$tmp/home"; cp -a --reflink=auto "$old" "$tmp/Alex/BlackFriday"; game="$tmp/Alex/BlackFriday"; export KEEP_HOME="$tmp/home" EXPECT=60
was=$("$old/blackfriday" --version); will=$("$new/blackfriday" --version); bad=0; ok() { if [ "$2" = 1 ]; then echo "ok    $1"; else echo "BAD   $1"; bad=1; fi; }
HOME="$tmp/home" XDG_DATA_HOME="$tmp/home/data" "$game/play.sh" --install > /dev/null; entry="$tmp/home/data/applications/blackfriday.desktop"; ok "from $was to $will. The older one is in the app launcher" "$([ -f "$entry" ] && echo 1 || echo 0)"
open_room() {                                               # Sam with that version, and what he does when Alex is in
    rm -rf "$tmp/Sam/BlackFriday"; cp -a --reflink=auto "$1" "$tmp/Sam/BlackFriday"; printf 'load store 7\nmenu main\nhost "Sam'"'"'s store" "mop-bucket-27"\nwait until players == 2 200\n%b\nwait 600\n' "$2" > "$tmp/sam.txt"
    ( cd "$tmp/Sam/BlackFriday" && mkdir -p "$tmp/sam_home" && HOME="$tmp/sam_home" XDG_DATA_HOME="$tmp/sam_home" exec ./play.sh --script "$tmp/sam.txt" --name Sam --net internet=off ) >> "$out/sam.log" 2>&1 & sam=$!; sleep 2.5
}
gone() { kill $sam 2>/dev/null; wait $sam 2>/dev/null; sam=0; }
play() { local n=$1; shift; echo "$n"; "$here/wayland.sh" "$1" "$2" "$3" --name Alex; local c=$?; ok "$n" "$([ $c = 0 ] && echo 1 || echo 0)"; }
MAIN='wait 3\nkey space\nwait 1.5\n'; BYE='at 1542 936\nclick\nwait .8\nkey left\nkey enter\nwait 3\n'; : > "$out/sam.log"

open_room "$old" ""; printf "${MAIN}at 900 936\nclick\nwait 5\nat 600 284\nclick\nwait 1\nkey m\nkey o\nkey p\nkey space\nkey b\nkey u\nkey c\nkey k\nkey e\nkey t\nkey space\nkey 2\nkey 7\nwait .3\nkey enter\nexpect Sam\xe2\x80\x9d connected\nwait 1\nkey esc\nwait .8\nkey left\nkey enter\nwait 2\nkey esc\nwait 1\n${BYE}" > "$tmp/1.txt"
play "first evening, both have the older version" "$game/play.sh" "$tmp/1.txt" "$out/1"; gone

open_room "$new" 'wait 5\nstart\nwait until phase == Prep 20'
printf "${MAIN}at 900 936\nclick\nwait 5\nshot 1_join\nfilm the_whole_way\nwait 1\nat 300 267\nclick\nexpect lets us have a look at their version\nexpect MB in\nwait 2\nshot 2_question\nat 745 639\nwait .2\nclick\nwait 2\nshot 3_on_its_way\nexpect lies ready beside the game\nwait .4\nshot 4_ready\nsay Alex touches nothing until he is back in the room\nexpect is in its place, starting it\nexpect Sam\xe2\x80\x9d connected\nexpect has started well\nwait .5\nshot 5_back_in_the_room\nexpect match started\nwait 3\nshot 6_match\nfilm off\nkey esc\nwait .8\nat 308 626\nclick\nwait .8\nkey left\nkey enter\nwait 2.5\nshot 7_what_is_new\n${BYE}" > "$tmp/2.txt"
play "second evening, Sam has the newer version" "$game/play.sh" "$tmp/2.txt" "$out/2"; gone
ok "Alex's folder holds the new version, byte for byte" "$(diff -r "$new" "$game" > /dev/null && echo 1 || echo 0)"; ok "nothing is left beside it" "$([ "$(ls -A "$tmp/Alex")" = BlackFriday ] && echo 1 || echo 0)"
ok "the password is not in what the game writes down" "$(grep -rlqi "mop.bucket" "$out"/*/game.log "$tmp/home/data/blackfriday/log.txt" 2>/dev/null && echo 0 || echo 1)"; ok "the note with the way back is gone" "$([ ! -e "$tmp/home/data/blackfriday/rejoin" ] && echo 1 || echo 0)"

start=$(sed -n 's/^Exec=//p' "$entry" | tr -d '"'); printf "wait 3\nshot 1_title\nkey space\nwait 1.5\nshot 2_main\n${BYE}" > "$tmp/3.txt"
play "third evening, from the app launcher" "$start" "$tmp/3.txt" "$out/3"; ok "what the app launcher starts is $will" "$([ "$("$(dirname "$start")/blackfriday" --version)" = "$will" ] && echo 1 || echo 0)"
[ $bad = 0 ] && echo "the real window: all good" || echo "the real window: something is wrong, see $out/*/game.log and $out/sam.log"; exit $bad
