#!/usr/bin/env bash
# Writes blackfriday.list into a folder with the finished game: the version, then size and check sum of every file, signed with the maker's key. src/net/sign.cpp reads it; the game takes a new version from another player only with such a list.
#   tools/sign_list.sh <folder> <version> [key.pem]       (private/maker_key.pem when no key is named)
set -euo pipefail
folder="${1:?folder}"; version="${2:?version}"; key="${3:-$(cd "$(dirname "$0")/.." && pwd)/private/maker_key.pem}"; list="$folder/blackfriday.list"; [ -r "$key" ] || { echo "sign_list: $key is missing (private/README.txt)" >&2; exit 1; }
part="$(mktemp -d "${TMPDIR:-/tmp}/bf_list.XXXXXX")"; trap 'rm -rf "$part"' EXIT
{ echo "Black Friday files 1"; echo "version $version"
  for f in blackfriday blackfriday.pak blackfriday_update.pak play.sh blackfriday.png blackfriday.desktop README.txt LICENSES.txt; do [ ! -f "$folder/$f" ] || echo "file $f $(stat -c %s "$folder/$f") $(sha256sum < "$folder/$f" | cut -c1-64)"; done; } > "$part/list"
openssl pkeyutl -sign -rawin -inkey "$key" -in "$part/list" -out "$part/sig"; [ "$(stat -c %s "$part/sig")" = 64 ] || { echo "sign_list: no signature" >&2; exit 1; }
echo "signed $(od -An -v -tx1 "$part/sig" | tr -d ' \n')" >> "$part/list"; install -m644 "$part/list" "$list"
