#!/usr/bin/env bash
set -Eeuo pipefail
exec > >(tee -a /boot/firmware/AIFEOW-MODEL.log) 2>&1
export LC_ALL=C
modprobe hailo1x_pci || true
if ! hailortcli fw-control identify | grep -Eiq 'hailo[-_ ]?10'; then
  printf 'Hailo-10H detection failed. Check the HAT connection and reboot if the driver was just installed.\n'
  exit 1
fi
systemctl start aifeow-hailo.service
url=http://127.0.0.1:8000
for attempt in {1..45}; do
  if curl -fsS --max-time 2 "$url/api/tags" >/dev/null; then break; fi
  sleep 2
done
if ! curl -fsS --max-time 5 "$url/api/tags" | jq -e --arg model "$AIFEOW_MODEL" 'any(.models[]?; (.name // .model) == $model)' >/dev/null; then
  curl --fail --silent --show-error --max-time 3300 \
    -H 'Content-Type: application/json' \
    -d "$(jq -cn --arg model "$AIFEOW_MODEL" '{model:$model,stream:true}')" \
    "$url/api/pull" | tee /var/lib/aifeow/model-pull.jsonl |
    jq -se 'length > 0 and all(.[]; .error == null)' >/dev/null
fi
curl --fail --silent --show-error --max-time 180 \
  -H 'Content-Type: application/json' \
  -d "$(jq -cn --arg model "$AIFEOW_MODEL" '{model:$model,stream:false,messages:[{role:"user",content:"Reply with the single word Ready."}]}')" \
  "$url/api/chat" | jq -e '(.message.content // "") | length > 0' >/dev/null
install -d -m 0755 /var/lib/aifeow
date --iso-8601=seconds >/var/lib/aifeow/model-verified
printf 'Hailo-10H inference verified.\n'
