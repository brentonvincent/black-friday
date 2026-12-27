#!/bin/bash
# The group pictures of the cast, taken in the real game: shots/people/<name>.png
#   art/characters/gear_p_kit/pictures/pictures.sh [enemies] [players] [players_dark] [looters] [revive]        (all of them: about a minute)
#   BUILD=build/<role> SIZE=1280x720 ...                                                              other build, smaller pictures
cd "$(dirname "$(readlink -f "$0")")/../../../.." || exit 1; H=art/characters/gear_p_kit/pictures; SIZE=${SIZE:-2560x1440}
B=${BUILD:-$(ls -td build/*/blackfriday 2>/dev/null | head -1 | xargs -r dirname)}; [ -x "$B/blackfriday" ] || { echo "no program in '$B', build it first"; exit 1; }
T=$(mktemp -d build/pictures.XXXX) || exit 1; trap 'rm -rf "$T"' EXIT; mkdir -p shots/people; bad=0
for n in ${@:-enemies players players_dark looters revive}; do
    [ -f $H/$n.txt ] || { echo "there is no $n"; bad=1; continue; }; touch $T/start; more=()          # the old picture stays until the game writes the new one
    if [ $n = players ]; then                   # four enemy kinds in the clothes of the players, only for this picture
        mkdir -p $T/data; for f in data/*; do [ $f = data/outfits.json ] || ln -sfn "$PWD/$f" $T/data/; done; more=(--data "$PWD/$T/data")
        python3 -c "import json; j = json.load(open('data/outfits.json')); j['looks'].update({k: [{'mesh': f'fit_player_{n}'}] for n, k in enumerate(('assault', 'handler', 'heavy', 'marksman'), 1)}); json.dump(j, open('$T/data/outfits.json', 'w'))"
    fi
    if grep -q "^Sam:" $H/$n.txt; then tools/two.sh $B/blackfriday $H/$n.txt --size $SIZE --set preset=ultra --out $T/two > $T/log 2>&1; mv $T/two/${n}_Sam.png shots/people/$n.png 2>/dev/null
    else tools/gpu.sh light $B/blackfriday --script $H/$n.txt --size $SIZE "${more[@]}" > $T/log 2>&1; fi
    grep -E "ERROR|[1-9][0-9]* failed" $T/log; [ -s shots/people/$n.png ] && [ shots/people/$n.png -nt $T/start ] && ls -la shots/people/$n.png | cut -d' ' -f5- || { echo "$n: no new picture"; tail -5 $T/log; bad=1; }
done; exit $bad
