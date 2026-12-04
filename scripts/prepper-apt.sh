#!/usr/bin/env bash

prepper_wait_for_clock() {
  local attempt
  if [[ $(timedatectl show --property=NTPSynchronized --value 2>/dev/null) == yes ]]; then
    return 0
  fi
  if timedatectl set-ntp true; then
    printf 'Waiting up to 90 seconds for the network to synchronize the clock.\n'
    for attempt in {1..18}; do
      sleep 5
      if [[ $(timedatectl show --property=NTPSynchronized --value 2>/dev/null) == yes ]]; then
        printf 'Clock synchronized: %s\n' "$(date -u --iso-8601=seconds)"
        return 0
      fi
    done
  fi
  printf 'Network time is unavailable. Checking signed repositories with the current UTC clock: %s\n' \
    "$(date -u --iso-8601=seconds)"
}

prepper_apt_install() {
  local attempt
  prepper_wait_for_clock
  for attempt in 1 2; do
    if apt-get -o Acquire::Retries=2 --error-on=any update; then
      if apt-get -o Acquire::Retries=2 install -y --no-install-recommends "$@"; then
        return 0
      fi
    else
      printf 'Package index refresh failed. Check Ethernet and the system clock with timedatectl.\n' >&2
    fi
    if (( attempt == 1 )); then
      printf 'Retrying with a fresh package index in 15 seconds.\n' >&2
      sleep 15
    fi
  done
  printf 'Package setup could not finish. See the APT errors above.\n' >&2
  return 100
}
