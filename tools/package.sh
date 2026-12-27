#!/usr/bin/env bash
# Makes what the players get: dist/BlackFriday/ and dist/BlackFriday-<version>-linux-x86_64.tar.zst, and refuses when it would not run on their computers.
#   tools/package.sh             build, pack, check
#   tools/package.sh --update dist/base/blackfriday-1.1.pak     the same for players who have that pack already: dist/BlackFriday-<version>-update.tar.zst holds only the program and what has changed since then.
#                                They unpack it over their game. Raise VERSION in src/main.cpp first. dist/base/ keeps the packs that were really handed out.
#   tools/package.sh --check     only check what is in dist/ again
#   SOFT=1 tools/package.sh      draw the pictures of the checks with the processor: slower, but it leaves the graphics card alone while somebody plays
# The store lies in blackfriday.pak, every other map in maps/<id>.pak. A map goes out only when its card (data/map/<id>_card.json) says "ready": true, like a gun with weapon_ready(). First the packs of the maps are made, then
# their cards with size and check sum of these, then the game, then the signed list: so the signature of the list holds for the maps, too, although they do not stand in it (older versions would refuse a list with new names).
# The names inside the program stay here, in dist/symbols/. They turn the numbers of a player's crash.txt into places in our code:
#   grep -o '\[0x[0-9a-f]*\]' crash.txt | tr -d '[]' | xargs addr2line -Cfpie dist/symbols/blackfriday-1.0
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"; build="$root/build/release"; dist="$root/dist"; out="$dist/BlackFriday"; MAX_GLIBC=2.38; MAX_SDL=3.2.0
die() { echo "package: $*" >&2; exit 1; }
newer() { [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -1)" = "$1" ]; }

base=""; if [ "${1:-}" = --update ]; then base="$(readlink -f "${2:-}")"; [ -f "$base" ] || die "--update needs the pack the players have, for example dist/base/blackfriday-1.1.pak"; fi

if [ "${1:-}" != --check ]; then
    # Zig's compiler brings the headers of an older system and links its C++ runtime into the program, so the result starts on older installs too.
    zig="$root/toolchain/zig/zig"; [ -x "$zig" ] || die "toolchain/zig/zig is missing"
    export ZIG_GLOBAL_CACHE_DIR="$root/build/zig" ZIG_LOCAL_CACHE_DIR="$root/build/zig"; mkdir -p "$build" "$ZIG_GLOBAL_CACHE_DIR"
    for t in "cxx:c++ -target x86_64-linux-gnu.$MAX_GLIBC" "ar:ar" "ranlib:ranlib"; do printf '#!/bin/sh\nexec "%s" %s "$@"\n' "$zig" "${t#*:}" > "$build/zig-${t%%:*}"; chmod +x "$build/zig-${t%%:*}"; done
    cmake -S "$root" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER="$build/zig-cxx" -DCMAKE_AR="$build/zig-ar" -DCMAKE_RANLIB="$build/zig-ranlib" \
        -DCMAKE_CXX_FLAGS="-DBF_RELEASE -UBF_DEV_DATA_DIR '-DBF_DEV_DATA_DIR=\"\"' -march=x86_64_v2 -ffile-prefix-map=$root/= -g1 -Wno-unused-command-line-argument -fno-sanitize=undefined" -DCMAKE_EXE_LINKER_FLAGS="-Wl,--allow-shlib-undefined" > "$build/configure.txt" || { tail -20 "$build/configure.txt"; die "cmake failed"; }
    python3 -B "$root/art/client/panes.py" --check > /dev/null || python3 -B "$root/art/client/panes.py" > /dev/null || die "art/client/panes.py failed: it makes the burst windows, fridge doors and counters that fit the meshes"
    # Now and then zig's compiler trips over its own predefined text ("<built-in>: source file is not valid UTF-8") in a file that is fine a moment later. Only that is tried again, never a real mistake.
    for try in 1 2 3 4; do
        nice -n 10 ninja -j"${JOBS:-6}" -C "$build" blackfriday > "$build/build.txt" && break
        if [ $try -lt 4 ] && grep -q '^<built-in>:.*not valid UTF-8' "$build/build.txt"; then echo "  the compiler stumbled over itself, once more"; continue; fi
        { grep -E 'error: |FAILED' "$build/build.txt" | head -20; } || true; die "the program does not build (everything the compiler said: $build/build.txt)"
    done
    rm -rf "$out"; mkdir -p "$out"; strip -o "$out/blackfriday" "$build/blackfriday"; chmod 755 "$out/blackfriday"; install -m755 "$root/tools/release/play.sh" "$out/play.sh"; install -m644 "$root/tools/release/blackfriday.desktop" "$root/tools/release/README.txt" "$out/"
    [ -f "$root/tools/release/blackfriday.png" ] && install -m644 "$root/tools/release/blackfriday.png" "$out/" || die "tools/release/blackfriday.png (the icon) is missing"
    [ -f "$root/data/ui/LICENSES.txt" ] && install -m644 "$root/data/ui/LICENSES.txt" "$out/" || die "data/ui/LICENSES.txt is missing: the license of the font has to travel with the game"
    # The light in the store is worked out beforehand and must belong to this very map. When the map or a model is newer, it is made again, which takes seconds.
    BF_BIN="$build/blackfriday" "$root/tools/bake.sh" --if-needed || die "the baked light does not fit the map and could not be made again (tools/bake.sh, needs a graphics card with ray tracing)"
    "$out/blackfriday" --data "$root/data" --shown > "$build/shown.txt" || die "the program does not say what it shows"      # guns, machines and maps that are not ready yet stay here: nobody would see them, and they made up three quarters of an update
    # tools/bfpack.py makes maps/<id>.pak beside the pack first, whichever of the two it is asked for.
    if [ -n "$base" ]; then cp --reflink=auto "$base" "$out/blackfriday.pak"; else python3 "$root/tools/bfpack.py" --shown "$build/shown.txt" "$root/data" "$out/blackfriday.pak"; fi
    # An update that changes nothing belongs to every full package: unpacked over an older game it takes the place of that game's own update, which would not fit the new pack.
    python3 "$root/tools/bfpack.py" --shown "$build/shown.txt" --update "$root/data" "$out/blackfriday.pak" "$out/blackfriday_update.pak"
    [ -d "$out/maps" ] || sed -i '/^  The host picks the map\. /d' "$out/README.txt"            # as long as there is only the store
    # The list of all files with their check sums, signed with the maker's key (private/, never in a package). A game takes a new version from another player only with it.
    "$root/tools/sign_list.sh" "$out" "$("$out/blackfriday" --version | awk '{print $NF}')" ${BF_SIGN_KEY:+"$BF_SIGN_KEY"} || die "the list of files could not be signed"
fi

exe="$out/blackfriday"; [ -x "$exe" ] || die "nothing to check in $out"
echo "checking"
# 1. only libraries every Omarchy has, and no functions newer than an older install knows
libs=$(objdump -p "$exe" | awk '/NEEDED/{print $2}' | sort); for l in $libs; do case "$l" in libSDL3.so.0|libc.so.6|libm.so.6|libdl.so.2|libpthread.so.0|librt.so.1|libresolv.so.2|ld-linux-x86-64.so.2) ;; *) die "the program needs $l, which may be missing on the other computer" ;; esac; done
echo "  libraries: $(echo $libs)"
top=$(objdump -T "$exe" | grep -oE 'GLIBC_[0-9.]+' | sort -Vu | tail -1); top=${top#GLIBC_}; newer "$top" $MAX_GLIBC && { { objdump -T "$exe" | grep -E "GLIBC_$top" | head; } || true; die "needs glibc $top, allowed is $MAX_GLIBC"; }; echo "  oldest system it starts on: glibc $top"
hdr=$(pkg-config --variable=includedir sdl3)/SDL3; n=0
for f in $(objdump -T "$exe" | awk '$4=="*UND*"||/\*UND\*/{print $NF}' | grep '^SDL_' | sort -u); do
    v=$(awk -v f="$f" 'index($0,"available since SDL"){match($0,/3\.[0-9]+\.[0-9]+/); v=substr($0,RSTART,RLENGTH)} $0 ~ "SDLCALL " f "\\(" {print v; exit}' "$hdr"/*.h); [ -n "$v" ] || die "cannot tell how old $f is"
    newer "$v" $MAX_SDL && die "$f only exists since SDL $v"; n=$((n + 1))
done; echo "  $n SDL functions, all in SDL $MAX_SDL"
checked=$("$exe" --check-files) || die "the signed list does not fit the files: $checked"; echo "  signed list: $checked"
# 2. nothing from this computer in the files
if [ -e "$out/private" ] || find "$out" -name '*.pem' | grep . || grep -rlaqF -- "-----BEGIN" "$out"; then die "a secret key is in the package"; fi
if grep -aoE "(/home/|/tmp/|scratch-)[A-Za-z0-9._/-]{3,60}" "$exe" "$out/play.sh" "$out/README.txt" "$out/blackfriday.desktop" | sort -u | grep -v 'XDG' | head -5 | grep .; then die "paths of this computer are in the files above"; fi; echo "  no paths of this computer"
for p in "$out"/blackfriday.pak "$out"/blackfriday_update.pak "$out"/maps/*.pak; do [ ! -f "$p" ] || ! grep -aqF "$root" "$p" || die "$(basename "$p") contains a path of this computer"; done
# 3. it plays from an empty home folder, far away from the project. Not in /tmp: that is memory on this PC, and the copy has two gigabytes
home=$(mktemp -d "${TMPDIR:-/var/tmp}/bf_check.XXXXXX"); trap 'rm -rf "$home"' EXIT; cp -r --reflink=auto "$out" "$home/game"; touch "$home/copied"
for s in smoke waves; do (cd / && env -i HOME="$home" PATH=/usr/bin LANG=C "$home/game/blackfriday" --script "$root/tests/scripts/$s.txt") > "$home/$s.txt" 2>&1 || { tail -15 "$home/$s.txt"; die "the packed game fails $s.txt"; }; echo "  $s: $(tail -1 "$home/$s.txt" | sed 's/.*txt: //')"; done
# Every map is there, fits its card and can be played: two waves without pictures here, the pictures further down.
maps=(); for p in "$out"/maps/*.pak; do [ -f "$p" ] || continue; m=$(basename "$p" .pak); maps+=("$m"); [ "$(stat -c %s "$p")" -le 300000000 ] || echo "  maps/$m.pak is larger than the 300 MB that a map may have"
    printf 'load %s 1\nassert map == %s\nstart\ngod\ngive assembly_required reddot grip\nwave 1\nbot fight\nwait until wave == 2 300\nwait until wave == 3 300\nassert over == 0\nprint kills money time\n' "$m" "$m" > "$home/play_$m.txt"
    (cd / && env -i HOME="$home" PATH=/usr/bin LANG=C "$home/game/blackfriday" --script "$home/play_$m.txt") > "$home/map_$m.txt" 2>&1 || { tail -15 "$home/map_$m.txt"; die "the packed game cannot play $m"; }; grep -q "maps: .*/maps/$m.pak" "$home/map_$m.txt" || die "maps/$m.pak does not fit its card"; echo "  map $m: $(tail -1 "$home/map_$m.txt" | sed 's/.*txt: //')"; done
[ -z "${maps[*]:-}" ] && echo "  maps: only the store" || true
# The same with pictures: every gun, sight and menu, a fight, a blackout, the parking lot. Whatever is missing in the pack shows up as a warning in the log.
soft=(); [ -z "${SOFT:-}" ] || soft=(VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json)
mkdir -p "$home/pictures"; (cd "$home/pictures" && env -i HOME="$home" PATH=/usr/bin LANG=C ${soft[@]+"${soft[@]}"} "$home/game/blackfriday" --script "$root/tests/scripts/package.txt" $([ -n "${SOFT:-}" ] && echo --size 320x180 --set preset=low || echo --size 960x540)) > "$home/package.txt" 2>&1 || { tail -15 "$home/package.txt"; die "the packed game fails package.txt"; }
echo "  package: $(tail -1 "$home/package.txt" | sed 's/.*txt: //')"
for m in ${maps[@]+"${maps[@]}"}; do printf 'load %s 5\nstart\ngod\n' "$m" > "$home/see_$m.txt"; for c in start hero overview title; do printf 'teleport %s\nwait 1\nshot ./map_%s_%s.png\n' $c "$m" $c >> "$home/see_$m.txt"; done
    (cd "$home/pictures" && env -i HOME="$home" PATH=/usr/bin LANG=C ${soft[@]+"${soft[@]}"} "$home/game/blackfriday" --script "$home/see_$m.txt" $([ -n "${SOFT:-}" ] && echo --size 320x180 --set preset=low || echo --size 960x540)) > "$home/map_${m}_pictures.txt" 2>&1 || { tail -15 "$home/map_${m}_pictures.txt"; die "the packed game cannot draw $m"; }; echo "  pictures of $m: $(tail -1 "$home/map_${m}_pictures.txt" | sed 's/.*txt: //')"; done
if grep -hE "WARN|ERROR" "$home"/{smoke,waves,package}.txt $(ls "$home"/map_*.txt 2>/dev/null) | { [ -z "${SOFT:-}" ] && cat || grep -v "software renderer"; } | sort -u | head -12 | grep .; then die "the packed game complains: something is missing in the pack, or in tools/bfpack.py"; fi
find "$home/game" -newer "$home/copied" | grep . && die "the game wrote into its own folder" || true
# 4. the start script finds everything on this computer, puts a valid entry into the app launcher and takes it out again (all inside the empty home folder)
sh -n "$out/play.sh" || die "play.sh has a mistake"
play() { env -i HOME="$home" PATH=/usr/bin "$home/game/play.sh" "$@"; }
echo "  play.sh: $(play --check 2>&1)" ; play --check >/dev/null 2>&1 || die "play.sh would refuse to start the game on this computer"
play --install >/dev/null; entry="$home/.local/share/applications/blackfriday.desktop"; [ -f "$entry" ] || die "play.sh --install made no entry"
if command -v desktop-file-validate >/dev/null; then desktop-file-validate "$entry" || die "the desktop entry is not valid"; fi
play --uninstall >/dev/null; [ ! -e "$entry" ] || die "play.sh --uninstall left its entry behind"; echo "  launcher entry: in and out again"
if [ "${1:-}" != --check ]; then
    v=$("$exe" --version | awk '{print $NF}'); tar="$dist/BlackFriday-$v-linux-x86_64.tar.zst"; leave=(); [ -z "$base" ] || { tar="$dist/BlackFriday-$v-update.tar.zst"; leave=(--exclude=BlackFriday/blackfriday.pak); }
    tar ${leave[@]+"${leave[@]}"} --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-11-27 00:00Z' -C "$dist" -cf - BlackFriday | zstd -q -T"${JOBS:-6}" -9 > "$tar.tmp" && mv "$tar.tmp" "$tar"; echo "ready: $tar ($(du -h "$tar" | cut -f1))"
    mkdir -p "$dist/symbols"; cp "$build/blackfriday" "$dist/symbols/blackfriday-$v"
fi
