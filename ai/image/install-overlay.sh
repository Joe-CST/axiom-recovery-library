#!/usr/bin/env bash
set -Eeuo pipefail

ai=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$ai/image/appliance.env"
export DEBIAN_FRONTEND=noninteractive
# The image ships the Axiom base installer and its shared APT helper.
source "$ai/../scripts/prepper-apt.sh"
prepper_apt_install docker.io docker-cli poppler-utils dkms hailo-h10-all \
  "$ai/vendor/hailo_gen_ai_model_zoo_5.1.1_arm64.deb"
ldd /usr/bin/hailo-ollama | tee /var/log/prepper-library/hailo-libraries.log
if grep -q 'not found' /var/log/prepper-library/hailo-libraries.log; then
  printf 'Hailo Ollama is missing a matching runtime library.\n' >&2
  exit 1
fi

if ! id aifeow >/dev/null 2>&1; then
  useradd --system --home-dir /var/lib/aifeow --shell /usr/sbin/nologin --user-group aifeow
fi
install -d -o aifeow -g aifeow -m 0755 /srv/aifeow/index /var/lib/aifeow /usr/share/hailo-ollama/models/blob
install -d -m 0755 /srv/aifeow/valhalla /srv/aifeow/landmarks /opt/aifeow /etc/aifeow /usr/share/prepper-portal/assistant /usr/share/prepper-portal/planner
cp -a "$ai/src" /opt/aifeow/
install -m 0644 "$ai/web/index.html" "$ai/web/style.css" "$ai/web/app.js" /usr/share/prepper-portal/assistant/
install -m 0644 "$ai/web/maps/index.html" "$ai/web/maps/map.css" "$ai/web/maps/map.js" /usr/share/prepper-portal/planner/
ln -sfnT ../maps/vendor /usr/share/prepper-portal/planner/vendor
for file in index.html guide.html library.html; do
  if ! grep -Fq 'href="/assistant/"' "/usr/share/prepper-portal/$file"; then
    sed -i '/<a href="\/maps\/">Maps<\/a>/a\      <a href="/assistant/">Ask AI</a>' "/usr/share/prepper-portal/$file"
  fi
done
if ! grep -Fq 'Ask the offline AI' /usr/share/prepper-portal/index.html; then
  sed -i '/<a class="button urgent"/i\        <a class="button primary" href="/assistant/">Ask the offline AI</a>' /usr/share/prepper-portal/index.html
fi
if ! grep -Fq 'href="/planner/"' /usr/share/prepper-portal/maps/index.html; then
  sed -i '/id="about-button"/i\    <a class="back" href="/planner/">Plan route</a>' /usr/share/prepper-portal/maps/index.html
fi
sed -i 's@/style.css@/assistant/style.css@; s@/app.js@/assistant/app.js@; s@/library/@/library.html@g; s@/maps/@/planner/@g' /usr/share/prepper-portal/assistant/index.html
sed -i 's@href="/">← AI@href="/assistant/">← AI@' /usr/share/prepper-portal/planner/index.html

cp -a "$ai/image/nginx-ai.inc" /etc/nginx/aifeow.inc
sed -i '/include \/etc\/nginx\/aifeow.inc;/d; /charset utf-8;/a\    include /etc/nginx/aifeow.inc;' /etc/nginx/sites-available/prepper-library
nginx -t
systemctl reload nginx

# Version 5.1.1 reads the vendor JSON configuration.
vendor_config=/etc/xdg/hailo-ollama/hailo-ollama.json
jq '.server.host = "127.0.0.1"' "$vendor_config" >"$vendor_config.tmp"
install -m 0644 "$vendor_config.tmp" "$vendor_config"
rm -f "$vendor_config.tmp"

install -m 0644 "$ai/image/appliance.env" /etc/aifeow/config.env
printf '%s\n' "$AIFEOW_RESERVE_GIB" >/etc/prepper-library/reserve-gib
install -m 0644 "$ai/systemd/aifeow-index.timer" "$ai/image/units/"* /etc/systemd/system/
install -m 0755 "$ai/image/model-setup.sh" /usr/local/sbin/aifeow-model-setup
install -m 0755 "$ai/image/build-routing.sh" /usr/local/sbin/aifeow-build-routing
systemctl daemon-reload
systemctl enable --now docker.service aifeow.service aifeow-index.timer
docker version --format 'Routing Docker engine {{.Server.Version}}'
systemctl enable aifeow-hailo.service aifeow-valhalla.service aifeow-model-setup.service
systemctl start --no-block aifeow-index.service
