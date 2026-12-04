#!/usr/bin/env bash
set -Eeuo pipefail

API_URL="${AIFEOW_API_URL:-http://127.0.0.1:8090/api/status}"
PORTAL_URL="${AIFEOW_PORTAL_URL:-http://10.10.10.1/}"

curl --fail --silent --show-error --max-time 8 "${API_URL}" | jq .
curl --fail --silent --show-error --max-time 8 "${PORTAL_URL}" >/dev/null
printf 'Portal and local API are responding.\n'
