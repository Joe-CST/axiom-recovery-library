#!/usr/bin/env bash
set -Eeuo pipefail

ZIM_DIR=/srv/aifeow/library/kiwix
mapfile -d '' ZIMS < <(find "${ZIM_DIR}" -maxdepth 1 -type f -name '*.zim' -print0 | sort -z)

if (( ${#ZIMS[@]} == 0 )); then
  exec python3 -m http.server 8080 --bind 127.0.0.1 --directory /usr/share/aifeow-no-content
fi

exec kiwix-serve --address=127.0.0.1 --port=8080 "${ZIMS[@]}"
