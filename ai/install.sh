#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${PROJECT_DIR}/config.env"

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

[[ ${EUID} -eq 0 ]] || die "Run this installer with sudo."
[[ -f "${CONFIG_FILE}" ]] || die "Copy config.env.example to config.env and edit it first."
# shellcheck disable=SC1090
source "${CONFIG_FILE}"

for required in HOTSPOT_SSID HOTSPOT_PASSWORD WIFI_COUNTRY BOX_HOSTNAME HOTSPOT_ADDRESS; do
  [[ -n "${!required:-}" ]] || die "${required} is missing from config.env"
done
(( ${#HOTSPOT_PASSWORD} >= 12 )) || die "The hotspot password must be at least 12 characters."
[[ "${HOTSPOT_ADDRESS}" == "10.10.10.1/24" ]] || die "HOTSPOT_ADDRESS must stay 10.10.10.1/24 for the recovery URL."

[[ -r /proc/device-tree/model ]] || die "No Raspberry Pi device tree detected."
MODEL="$(tr -d '\0' </proc/device-tree/model)"
[[ "${MODEL}" == *"Raspberry Pi 5 Model B"* ]] || die "This AI edition requires a Raspberry Pi 5. Detected: ${MODEL}"
[[ "$(dpkg --print-architecture)" == "arm64" ]] || die "Install 64-bit Raspberry Pi OS."

# AI HAT+ 2 packages currently target Raspberry Pi OS Trixie.
# shellcheck disable=SC1091
source /etc/os-release
[[ "${VERSION_CODENAME:-}" == "trixie" ]] || die "Install 64-bit Raspberry Pi OS Trixie. Detected: ${VERSION_CODENAME:-unknown}"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  avahi-daemon ca-certificates curl dkms docker.io jq kiwix-tools \
  network-manager nginx openssh-server poppler-utils python3 python3-venv \
  qrencode rfkill rsync smartmontools hailo-h10-all

if ! id aifeow >/dev/null 2>&1; then
  useradd --system --home /srv/aifeow --shell /usr/sbin/nologin --user-group aifeow
fi
usermod -a -G render,video aifeow

MODEL_ZOO_DEB="${HAILO_MODEL_ZOO_DEB:-${PROJECT_DIR}/vendor/hailo_gen_ai_model_zoo_5.1.1_arm64.deb}"
[[ -f "${MODEL_ZOO_DEB}" ]] || die "Place hailo_gen_ai_model_zoo_5.1.1_arm64.deb in vendor/ or set HAILO_MODEL_ZOO_DEB. See docs/INSTALLATION.md."
dpkg -i "${MODEL_ZOO_DEB}" || apt-get install -f -y
command -v hailo-ollama >/dev/null || die "hailo-ollama was not installed by the model zoo package."

install -d -m 0755 /opt/aifeow /etc/aifeow /usr/share/aifeow-web /usr/share/aifeow-no-content
install -d -o aifeow -g aifeow -m 0755 /srv/aifeow/index /srv/aifeow/library /srv/aifeow/library/kiwix /srv/aifeow/maps /srv/aifeow/valhalla
cp -a "${PROJECT_DIR}/src" "${PROJECT_DIR}/pyproject.toml" "${PROJECT_DIR}/VERSION" /opt/aifeow/
cp -a "${PROJECT_DIR}/web/." /usr/share/aifeow-web/
install -m 0644 "${PROJECT_DIR}/web/no-content.html" /usr/share/aifeow-no-content/index.html
install -m 0600 "${CONFIG_FILE}" /etc/aifeow/config.env

python3 -m venv /opt/aifeow/venv
/opt/aifeow/venv/bin/pip install --no-index --no-build-isolation /opt/aifeow

install -m 0644 "${PROJECT_DIR}/nginx/aifeow.conf" /etc/nginx/sites-available/aifeow
ln -sfn /etc/nginx/sites-available/aifeow /etc/nginx/sites-enabled/aifeow
rm -f /etc/nginx/sites-enabled/default

for unit in "${PROJECT_DIR}"/systemd/*; do
  install -m 0644 "${unit}" "/etc/systemd/system/$(basename "${unit}")"
done
install -m 0755 "${PROJECT_DIR}/scripts/healthcheck.sh" /usr/local/sbin/aifeow-healthcheck
install -m 0755 "${PROJECT_DIR}/scripts/pull-model.sh" /usr/local/sbin/aifeow-pull-model
install -m 0755 "${PROJECT_DIR}/scripts/start-kiwix.sh" /usr/local/sbin/aifeow-kiwix-start

hostnamectl set-hostname "${BOX_HOSTNAME}"
rfkill unblock wifi || true
if command -v raspi-config >/dev/null; then raspi-config nonint do_wifi_country "${WIFI_COUNTRY}"; fi
nmcli radio wifi on
nmcli connection delete aifeow-hotspot >/dev/null 2>&1 || true
nmcli connection add type wifi ifname wlan0 con-name aifeow-hotspot ssid "${HOTSPOT_SSID}"
nmcli connection modify aifeow-hotspot \
  connection.autoconnect yes connection.autoconnect-priority 100 connection.autoconnect-retries 0 \
  802-11-wireless.mode ap 802-11-wireless.band bg 802-11-wireless.powersave 2 \
  wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp \
  wifi-sec.psk "${HOTSPOT_PASSWORD}" ipv4.method shared ipv4.addresses "${HOTSPOT_ADDRESS}" \
  ipv4.never-default yes ipv6.method disabled

qrencode -o /usr/share/aifeow-web/wifi-qr.png "WIFI:T:WPA;S:${HOTSPOT_SSID};P:${HOTSPOT_PASSWORD};;"
chown -R root:root /usr/share/aifeow-web /opt/aifeow
chown -R aifeow:aifeow /srv/aifeow/index

systemctl daemon-reload
systemctl enable NetworkManager nginx ssh avahi-daemon docker
systemctl enable hailo-ollama.service aifeow.service aifeow-index.timer aifeow-kiwix.service
systemctl enable aifeow-valhalla.service
systemctl restart NetworkManager nginx ssh avahi-daemon docker
systemctl restart hailo-ollama.service
systemctl restart aifeow-kiwix.service
systemctl restart aifeow.service
systemctl start aifeow-index.timer
nmcli connection up aifeow-hotspot ifname wlan0

printf '\nBase installation complete.\n'
printf 'Portal: http://%s/\n' "${HOTSPOT_ADDRESS%/*}"
printf 'Next: load the offline library, display map, routing graph, and local model as described in docs/INSTALLATION.md.\n'
