#!/usr/bin/env bash
# Every test of the network that runs inside one PC, cut into parts that run side by side. Opens no window, and nothing leaves the PC.
#
#   tests/net/all.sh build/<role>              builds them there and runs them, two to three minutes
#   tests/net/all.sh build/<role> address      the same under the address and undefined sanitizers, in a build folder of their own: build/<role>_address
#   tests/net/all.sh build/<role> thread       under the thread sanitizer, in build/<role>_thread
#
# JOBS=6 before it: so many parts at the same time (3). Exit: 0 all good, 1 something failed (its output is printed), 2 wrong use or it does not build.
# Not in here: tests/net/lab.py (real Linux routers, 5 minutes) and test_net_public (the real internet, only by hand).
set -uo pipefail
root=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); dir=${1:-}; kind=${2:-}
if [ -z "$dir" ] || { [ -n "$kind" ] && [ "$kind" != address ] && [ "$kind" != thread ]; }; then sed -n '2,9s/^# \{0,1\}//p' "$0"; exit 2; fi
if [ -n "$kind" ]; then
    dir=${dir%/}_$kind; flags=-fsanitize=$kind; [ "$kind" = address ] && flags="-fsanitize=address,undefined -fno-sanitize-recover=undefined"
    cmake -S "$root" -B "$dir" -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_CXX_FLAGS="$flags" > /dev/null || exit 2
fi
"$root/tools/make.sh" "$dir" test_net_{crypto,link,parse,words,sim,rooms,evenings,peer,sign,haul,visit,frozen} > "$dir/net_tests.txt" 2>&1 || { tail -30 "$dir/net_tests.txt"; exit 2; }
dir=$(cd "$dir" && pwd); out=$(mktemp -d); trap 'rm -rf "$out"' EXIT; export dir out ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1
part() {
    local name="$*" t0; local log="$out/${name// /_}"; t0=$(date +%s%N); timeout 900 "$dir/test_net_$1" ${2:+"$2"} > "$log" 2>&1; local r=$? ms=$((($(date +%s%N) - t0) / 1000000))
    if [ $r = 0 ] && ! grep -qE "Sanitizer|runtime error" "$log"; then printf '%-20s ok      %3d.%d s\n' "$name" $((ms / 1000)) $((ms % 1000 / 100)); return; fi
    printf '%-20s FAILED  exit %d\n%s\n' "$name" $r "$(grep -vE '^\[ *[0-9.]+\] info' "$log" | tail -40)"; touch "$out/failed"
}
export -f part
# the long ones first, so that they do not wait for a free place at the end
printf '%s\n' "rooms many" "sim matrix" "peer" "evenings 60" "sim seeds" "rooms strangers" "rooms silent" "sim life" "rooms twice" "parse" "rooms home" "rooms doors" "rooms list" "rooms notes" "rooms again" "sim places" "sim failures" "sim ports" "sim strangers" "haul" "visit" "crypto" "link" "words" "frozen" "sign" | "$root/tools/room.sh" 3 xargs -P "${JOBS:-3}" -I{} bash -c 'part {}'
if [ -e "$out/failed" ]; then echo "the network: something failed"; exit 1; fi
echo "the network: all good"
