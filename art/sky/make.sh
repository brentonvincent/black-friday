#!/usr/bin/env bash
# make.sh [folder of the project]: makes the clouds and the water of the open skies and cooks them into data/tex. About a minute with all cores and 1 GB.
set -e; here="$(cd "$(dirname "$0")" && pwd)"; root="${1:-$(cd "$here/../.." && pwd)}"; tmp="$(mktemp -d "${BF_TMP:-$root/build}/sky.XXXX")"; trap 'rm -rf "$tmp"' EXIT; mkdir -p "$tmp/png"
g++ -std=c++20 -O3 -march=x86-64-v3 -ffast-math -o "$tmp/clouds" "$here/clouds.cpp" -pthread; nice "$tmp/clouds" "$tmp/clouds.raw" 4096; ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 4096x1024 -i "$tmp/clouds.raw" "$tmp/png/sky_clouds_m.png"
python3 "$here/sea.py" "$tmp/png/sky_sea_m.png"; mkdir -p "$root/art/out/tex"; [ -n "$SKY_KEEP" ] && cp "$tmp"/png/*.png "$SKY_KEEP/"; "${BFCOOK:-$root/build/tools/bfcook}" "$tmp/png" "$root/data/tex" --force --jobs 10
