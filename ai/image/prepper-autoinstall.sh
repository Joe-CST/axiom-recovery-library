#!/usr/bin/env bash
set -Eeuo pipefail

boot=/boot/firmware
state=/var/lib/prepper-autoinstall
builder=/opt/prepper-pi4-image
payload=/opt/prepper-autoinstall
install -d -m 0755 "$state" /var/log/prepper-library
exec > >(tee -a /var/log/prepper-library/autoinstall.log "$boot/PREPPER-INSTALL.log") 2>&1

failed() {
  local code=$?
  printf 'Setup needs attention (exit %s). See PREPPER-INSTALL.log. The service retries automatically.\n' "$code" >"$boot/PREPPER_FAILED.txt"
  exit "$code"
}
trap failed ERR
rm -f "$boot/PREPPER_FAILED.txt"
grep -aq 'Raspberry Pi 5 Model B' /proc/device-tree/model
[[ $(dpkg --print-architecture) == arm64 ]]
source /etc/os-release
[[ $VERSION_CODENAME == trixie ]]
if ! getent passwd prepper >/dev/null; then
  printf 'Cloud-init did not create the prepper account. Check the cloud-init logs before retrying.\n' >&2
  false
fi

# Wait for Raspberry Pi OS to expand the filesystem after the flash.
for attempt in {1..90}; do
  bytes=$(df -B1 --output=size / | tail -n 1)
  (( bytes >= 880 * 1024 ** 3 )) && break
  sleep 2
done
if (( bytes < 880 * 1024 ** 3 )); then
  printf 'Use a 1 TB card and allow Raspberry Pi OS to expand its root filesystem.\n'
  false
fi

if [[ ! -e "$state/base-installed" ]]; then
  python3 - "$payload/prepper-builder.zip" <<'PY'
from zipfile import ZipFile
import sys
with ZipFile(sys.argv[1]) as bundle:
    bundle.extractall("/opt")
PY
  install -m 0600 "$payload/prepper-config.env" "$builder/config.env"
  install -Dm 0755 "$builder/ai/image/smart-check.sh" /usr/local/sbin/prepper-smart-check
  install -Dm 0644 "$builder/ai/image/smart-devices.conf" \
    /etc/systemd/system/smartmontools.service.d/20-axiom-smart-devices.conf
  systemctl daemon-reload
  PREPPER_AUTOINSTALL=true bash "$builder/install.sh"
  /usr/local/sbin/prepper-firstboot
  touch "$state/base-installed"
fi

if [[ ! -e "$state/ai-installed" ]]; then
  bash "$builder/ai/image/install-overlay.sh"
  touch "$state/ai-installed"
fi

systemctl start --no-block aifeow-model-setup.service

if [[ ! -e "$state/essential-library-installed" ]]; then
  /usr/local/sbin/prepper-download-all sd256
  touch "$state/essential-library-installed"
fi

if [[ ! -e "$state/routing-installed" ]]; then
  /usr/local/sbin/aifeow-build-routing
  touch "$state/routing-installed"
fi

if [[ ! -e "$state/full-library-installed" ]]; then
  /usr/local/sbin/prepper-download-all full
  /usr/local/sbin/prepper-healthcheck
  touch "$state/full-library-installed"
fi
systemctl start aifeow-index.service
if [[ ! -e /var/lib/aifeow/model-verified ]]; then
  printf 'Library and road graph are installed. Waiting for AI HAT+ 2 inference verification.\n'
  false
fi
systemctl is-active --quiet aifeow-valhalla.service
systemctl is-active --quiet aifeow.service
printf 'Axiom AI is ready. Join Axiom and open http://10.10.10.1/\n' >"$boot/PREPPER_READY.txt"
rm -f "$boot/PREPPER_FAILED.txt"
touch "$state/complete"
