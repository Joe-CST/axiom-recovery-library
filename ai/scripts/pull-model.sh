#!/usr/bin/env bash
set -Eeuo pipefail

MODEL="${1:-${AIFEOW_MODEL:-qwen2:1.5b}}"
URL="${AIFEOW_LLM_URL:-http://127.0.0.1:8000}"

curl --fail --show-error --silent \
  --header 'Content-Type: application/json' \
  --data "$(jq -cn --arg model "${MODEL}" '{model:$model,stream:true}')" \
  "${URL%/}/api/pull"

printf '\nModel ready: %s\n' "${MODEL}"
