#!/usr/bin/env bash
# For the artists: copies the viewer, the texture cooker and their shaders from your build folder to build/tools.
#   bash src/gfx/publish_tools.sh build/<you>        build test_gfx_view and bfcook there first, and let test_gfx_features pass
# Everything is swapped in by renaming, so copies that are running are not disturbed.
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/../.."; from=${1:?"which build folder? for example: bash src/gfx/publish_tools.sh build/gfx_core"}; to=build/tools; mkdir -p "$to/shaders"
put() { cp "$1" "$2.new"; mv "$2.new" "$2"; }
for f in shaders/*.vert shaders/*.frag shaders/*.comp; do n=$(basename "$f").spv; [ "$from/shaders/$n" -nt "$f" ] || { echo "$n is older than its source: build again first"; exit 1; }; done
for f in shaders/*.vert shaders/*.frag shaders/*.comp; do n=$(basename "$f").spv; put "$from/shaders/$n" "$to/shaders/$n"; done
put "$from/test_gfx_view" "$to/view.bin"; put "$from/bfcook" "$to/bfcook"
cat > "$to/view.new" <<'EOS'
#!/usr/bin/env bash
# Pictures of meshes, materials and maps drawn by the game's renderer. Never opens a window. See src/gfx/README.md or run: build/tools/view --help
# --cpu as the first option: use the processor instead of waiting for the graphics card (slower, same picture).
d="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; export BF_SHADERS="$d/shaders"
if [ "$1" = --cpu ]; then shift; BF_GPU=llvmpipe LP_NUM_THREADS=4 exec nice -n 5 "$d/view.bin" "$@"; fi
exec "$d/../../tools/gpu.sh" light "$d/view.bin" "$@"
EOS
chmod +x "$to/view.new"; mv "$to/view.new" "$to/view"; echo "published from $from"
