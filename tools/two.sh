#!/usr/bin/env bash
# Two to four copies of the real game on this PC play one scene together: each with its own player, script, data folder and network. No window, no sound, and nothing can leave this PC.
#
#   tools/two.sh build/<role>/blackfriday tests/scripts/two/aisle.txt          plays that scene and prints what each copy says about it
#   tools/two.sh build/<role>/blackfriday                                      every scene in tests/scripts/two that takes no pictures, several at a time
#   tools/two.sh build/<role>/blackfriday <scene> --delay 80 --loss 5          on a bad line
#   tools/two.sh build/<role>/blackfriday <scene> --homes normal,difficult     in two homes with real routers and firewalls between them
#
# All options: tools/two.sh --help. How a scene is written: tests/scripts/README.md, "Playing together".
exec python3 "$(dirname "$(readlink -f "$0")")/two.py" "$@"
