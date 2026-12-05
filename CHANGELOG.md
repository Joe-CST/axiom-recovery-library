# Changelog

## 1.8.0-alpha.6

- Added the full U.S. and Puerto Rico offline place catalog to AI chat and the route planner. Named places provide local citations and map pins.

## 1.7.3

- Added 21,863,009 named coordinates to the library and map in all three standard images. First boot downloads and verifies one shared catalog that works offline after setup.

## 1.8.0-alpha.5

- Install Debian's Docker command-line package and check the Docker engine during AI setup.
- Follow Geofabrik checksum redirects and validate the checksum record before downloading road data.

## 1.8.0-alpha.4

- Fixed a first-boot error when Hailo reports a successful model download and then closes the HTTP transfer early. The installer confirms the model is listed and generates a test reply on the HAT before marking setup complete.

## 1.8.0-alpha.3

- Added offline landmark lookup shared by chat and the map and named routes with follow-up preferences.
- Improved retrieval from searchable Kiwix archives and local manuals for conversational questions.
- Reduced the AI Edition download reserve to 10 GiB.
- Fixed a missing AI configuration file that stopped the alpha.2 installer after base setup.
- Delegated the AI image’s account setup to cloud-init and made the optional SMART monitor skip systems with no monitorable devices.

## 1.8.0-alpha.2

- Enabled network clock synchronization before the first package installation.
- Required a fresh, signed package index before each install attempt. This
  fixes the stale-index fallback that caused first-boot package downloads to
  return 404 when the Pi clock was behind.
- Added regression tests for clock sync, strict package validation, and retry.

## 1.8.0-alpha.1

- Added the 1 TB Axiom AI Edition preview for Raspberry Pi 5 and AI HAT+ 2.
- Added local question answering with citations to installed reference material.
- Added offline directions with a highway preference and user-entered exclusion areas.
- Included the installer resume and map-download fixes listed below in the AI image.
- Preserved the three standard v1.7.1 downloads as the stable release.

## 1.7.2

- Enabled network clock synchronization and required a fresh, signed package index before installing packages.
- Let cloud-init create the local account and made optional SMART monitoring skip systems with no compatible drive.
- Removed the `cloud-final.service` ordering dependency that prevented the
  automatic installer from resuming after a reboot.
- Prevented the persistent content service and the automatic installer from
  running the same download orchestration at the same time.
- Made North America map extraction memory-aware, reduced range-request
  overfetch, and added bounded retries for interrupted upstream transfers.
- Removed the retired WikiEM archive from the required Kiwix plan while
  retaining the current medical collections.
- Replaced the NRC manual link with the script-friendly official NRC document
  endpoint.
- Clarified when the Axiom hotspot becomes available during first boot.

## 1.7.1 — 2026-10-14

- Added automatic hotspot and portal recovery checks that test the actual
  `wlan0` access point path instead of only checking whether services exist.
- Disabled Wi-Fi power saving and pinned the hotspot to WPA2/RSN with CCMP for
  more reliable phone connections.
- Prevented overlapping Kiwix downloads from creating duplicate `.1.zim`
  archives.
- Made the Kiwix index resilient to an incomplete or duplicate archive so one
  bad file cannot take the whole search service offline.
- Kept archives out of the live Kiwix index until their download verification
  marker exists.
- Removed the full reindex from every Kiwix service start; downloads still
  rebuild the index after verification, without making boot wait on huge files.
- Added image-build verification for the hotspot, portal, downloader lock, and
  resilient Kiwix indexer fixes.

## 1.7.0 — 2026-10-13

- Added separate 256 GB, 512 GB, and 1 TB image editions.
- Added Raspberry Pi 3 Model B/B+ support alongside Pi 4B and Pi 5B.
- Reduced Kiwix worker threads automatically on Pi 3.
- Added capacity-specific content selections and protected free-space reserves.
- Ensured interrupted downloads resume using the image's original capacity tier.
- Added professional installation, hardware, security, and troubleshooting docs.
- Added North America maps, expanded practical content, and Costa branding from
  the earlier 1.6 work.

## 1.6.0 — 2026-10-12

- Added North America and Puerto Rico offline maps.
- Expanded first aid, agriculture, food, power, machinery, repair, shelter, and
  community-recovery content.
- Added the Costa mobile design and phone-first recovery guide.
- Added full 1 TB content profile and resumable progress reporting.
