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
  if curl -fs --max-time 2 "$url/api/tags" >/dev/null; then break; fi
  sleep 2
done
model_listed() {
  curl -fsS --max-time 5 "$url/api/tags" |
    jq -e --arg model "$AIFEOW_MODEL" 'any(.models[]?; (.name // .model) == $model)' >/dev/null
}

if ! model_listed; then
  pull_log=/var/lib/aifeow/model-pull.jsonl
  pull_status=0
  curl --fail --silent --max-time 3300 \
    -H 'Content-Type: application/json' \
    -d "$(jq -cn --arg model "$AIFEOW_MODEL" '{model:$model,stream:true}')" \
    "$url/api/pull" >"$pull_log" || pull_status=$?
  if (( pull_status != 0 && pull_status != 18 )); then
    printf 'Hailo model download failed (curl exit %s). See %s.\n' "$pull_status" "$pull_log" >&2
    exit "$pull_status"
  fi
  # Hailo 5.1.1 can close the HTTP transfer after reporting a successful pull.
  if ! jq -se 'all(.[]; .error == null) and .[-1].status == "success"' "$pull_log" >/dev/null || ! model_listed; then
    printf 'Hailo did not confirm a completed model download. See %s.\n' "$pull_log" >&2
    exit 1
  fi
fi
curl --fail --silent --show-error --max-time 180 \
  -H 'Content-Type: application/json' \
  -d "$(jq -cn --arg model "$AIFEOW_MODEL" '{model:$model,stream:false,messages:[{role:"user",content:"Reply with the single word Ready."}]}')" \
  "$url/api/chat" | jq -e '(.message.content // "") | length > 0' >/dev/null
install -d -m 0755 /var/lib/aifeow
date --iso-8601=seconds >/var/lib/aifeow/model-verified
printf 'Hailo-10H inference verified.\n'
