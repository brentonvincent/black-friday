#!/usr/bin/env bash
# The pictures behind the small HUD preview in the settings, taken with the finished game:  art/ui/preview.sh [build/<role>/blackfriday]
# Do it again when the look of the store or of the people has changed. The full-size view of the styles needs no pictures, there a real match plays.
set -e; cd "$(dirname "$0")/../.."; game=${1:-$(ls -t build/*/blackfriday | head -1)}; tools/gpu.sh light "$game" --script art/ui/preview.txt
cook=$(ls -t build/*/bfcook | head -1); "$cook" art/out/tex data/tex ui/preview_; ls -la data/tex/ui/preview_*.bft
