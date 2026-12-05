#!/usr/bin/env bash
set -Eeuo pipefail
source /etc/aifeow/config.env
cd /srv/aifeow/valhalla
exec > >(tee -a /boot/firmware/AIFEOW-ROUTING.log) 2>&1

if [[ ! -e graph-ready ]]; then
  free=$(df -B1 --output=avail . | tail -n 1)
  if (( free < 170 * 1024 ** 3 )); then
    printf 'Road graph construction needs 170 GiB of available workspace.\n' >&2
    exit 1
  fi
  docker pull "$VALHALLA_IMAGE"
  sources=(north-america-261101.osm.pbf north-america/us/puerto-rico-latest.osm.pbf)
  inputs=()
  for source in "${sources[@]}"; do
    pbf="${source##*/}"
    inputs+=("/data/$pbf")
    source_url="https://download.geofabrik.de/$source"
    curl --fail --location --silent --show-error --retry 3 "$source_url.md5" -o "$pbf.md5.tmp"
    read -r expected_hash checksum_file <"$pbf.md5.tmp"
    if [[ ! "$expected_hash" =~ ^[[:xdigit:]]{32}$ || "$checksum_file" != "$pbf" ]]; then
      printf 'Geofabrik returned an invalid checksum for %s.\n' "$pbf" >&2
      exit 1
    fi
    printf '%s  %s\n' "$expected_hash" "$pbf" >"$pbf.md5.tmp"
    mv -f "$pbf.md5.tmp" "$pbf.md5"
    if ! md5sum --status -c "$pbf.md5"; then
      if [[ -f "$pbf" && ! -f "$pbf.aria2" ]]; then mv -f "$pbf" "$pbf.failed"; fi
      aria2c --continue=true --auto-file-renaming=false --allow-overwrite=true \
        --file-allocation=none --summary-interval=30 --out="$pbf" "$source_url"
      md5sum -c "$pbf.md5"
    fi
  done

  graph_options=(
    --mjolnir-tile-dir /data/tiles
    --mjolnir-tile-extract ""
    --mjolnir-admin ""
    --mjolnir-timezone ""
    --mjolnir-concurrency 2
    --httpd-service-listen tcp://127.0.0.1:8002
    --service-limits-max-exclude-polygons-length 1000000
  )
  container=(docker run --rm --pull=never --network none -v "$PWD:/data:rw" -w /data)
  "${container[@]}" --entrypoint valhalla_build_config "$VALHALLA_IMAGE" "${graph_options[@]}" >valhalla.json.tmp
  mv -f valhalla.json.tmp valhalla.json

  swap_file="$PWD/build.swap"
  if ! swapon --noheadings --show=NAME | grep -Fxq "$swap_file"; then
    install -m 0600 /dev/null "$swap_file"
    fallocate -l 24G "$swap_file"
    mkswap "$swap_file"
    swapon "$swap_file"
  fi
  cleanup() {
    docker rm -f aifeow-graph-build >/dev/null 2>&1 || true
    if swapoff "$swap_file"; then rm -f "$swap_file"; fi
  }
  trap cleanup EXIT

  printf 'Building the offline road graph. This stage can take many hours.\n'
  docker rm -f aifeow-graph-build >/dev/null 2>&1 || true
  docker run --pull=never -d --name aifeow-graph-build --network none \
    -v "$PWD:/data:rw" -w /data --entrypoint valhalla_build_tiles \
    "$VALHALLA_IMAGE" -c /data/valhalla.json -j 2 "${inputs[@]}" >/dev/null
  docker logs -f aifeow-graph-build &
  while docker container inspect -f '{{.State.Running}}' aifeow-graph-build 2>/dev/null | grep -Fxq true; do
    free=$(df -B1 --output=avail . | tail -n 1)
    if (( free < AIFEOW_RESERVE_GIB * 1024 ** 3 )); then
      docker stop aifeow-graph-build
      printf 'Road graph build stopped to protect the card’s free-space reserve.\n' >&2
      exit 1
    fi
    sleep 15
  done
  [[ $(docker wait aifeow-graph-build) == 0 ]]
  # Smoke-test real roads before marking this graph ready. The same binary and
  # configuration answer both the CLI test and the locally served requests.
  for nodes in '28.5381 -81.3792 28.5507 -81.3687' '18.4663 -66.1057 18.4507 -66.0698' \
    '43.6515 -79.3835 43.6574 -79.3922' '19.4326 -99.1332 19.4270 -99.1418' \
    '21.3069 -157.8583 21.2944 -157.8551' '61.2181 -149.9003 61.1981 -149.8852'; do
    read -r lat1 lon1 lat2 lon2 <<<"$nodes"
    request=$(jq -cn --argjson a "$lat1" --argjson b "$lon1" --argjson c "$lat2" --argjson d "$lon2" \
      '{locations:[{lat:$a,lon:$b,search_cutoff:1000},{lat:$c,lon:$d,search_cutoff:1000}],costing:"auto"}')
    "${container[@]}" --entrypoint valhalla_service "$VALHALLA_IMAGE" /data/valhalla.json route "$request" |
      jq -e '.trip.status == 0 and (.trip.legs[0].shape | length > 0)' >/dev/null
  done
  printf '%s\n' "${sources[@]}" >graph-ready
  for pbf in "${inputs[@]}"; do
    rm -f "${pbf##*/}" "${pbf##*/}.failed"
  done
  cleanup
  trap - EXIT
fi
systemctl start aifeow-valhalla.service
for attempt in {1..45}; do
  if curl -fsS --max-time 2 http://127.0.0.1:8002/status >/dev/null; then
    exit 0
  fi
  sleep 2
done
printf 'The road graph has been built, but its local HTTP service is unavailable.\n' >&2
exit 1
