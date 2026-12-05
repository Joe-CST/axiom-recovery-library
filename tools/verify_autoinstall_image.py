#!/usr/bin/env python3
"""Verify the boot-partition payload inside a Prepper Library image."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import struct
import sys
from pathlib import Path
from zipfile import ZipFile


FAT_TYPES = {0x01, 0x04, 0x06, 0x0B, 0x0C, 0x0E}


def fat_offset(image: Path) -> int:
    with image.open("rb") as stream:
        mbr = stream.read(512)
    assert mbr[510:512] == b"\x55\xaa", "invalid MBR signature"
    for index in range(4):
        entry = mbr[446 + index * 16 : 462 + index * 16]
        part_type = entry[4]
        first_lba = struct.unpack_from("<I", entry, 8)[0]
        sectors = struct.unpack_from("<I", entry, 12)[0]
        if part_type in FAT_TYPES and first_lba and sectors:
            return first_lba * 512
    raise AssertionError("FAT boot partition not found")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("builder_zip", type=Path)
    parser.add_argument("--dependency-dir", type=Path)
    parser.add_argument(
        "--expected-profile",
        choices=("core", "sd256", "sd512", "full"),
        default="full",
    )
    args = parser.parse_args()
    if args.dependency_dir:
        sys.path.insert(0, str(args.dependency_dir.resolve()))
    from pyfatfs.PyFatFS import PyFatFS

    required = [
        "user-data",
        "network-config",
        "meta-data",
        "PREPPER-READ-ME.txt",
        "prepper-autoinstall/prepper-builder.zip",
        "prepper-autoinstall/prepper-config.env",
        "prepper-autoinstall/prepper-autoinstall.env",
        "prepper-autoinstall/prepper-stage1.sh",
        "prepper-autoinstall/prepper-autoinstall.sh",
        "prepper-autoinstall/prepper-autoinstall.service",
    ]
    fat = PyFatFS(
        str(args.image), offset=fat_offset(args.image), read_only=True, lazy_load=False
    )
    try:
        missing = [path for path in required if not fat.exists(path)]
        assert not missing, f"missing payload files: {missing}"
        embedded_zip = fat.readbytes("prepper-autoinstall/prepper-builder.zip")
        assert digest(embedded_zip) == digest(args.builder_zip.read_bytes()), "builder ZIP mismatch"
        with ZipFile(io.BytesIO(embedded_zip)) as archive:
            assert archive.testzip() is None, "embedded builder ZIP is corrupt"
            version = archive.read("prepper-pi4-image/VERSION").decode().strip()
            expected_version = (
                Path(__file__).resolve().parents[1] / "VERSION"
            ).read_text(encoding="utf-8").strip()
            assert version == expected_version, (
                f"unexpected embedded builder version: {version}; expected {expected_version}"
            )
        user_data = fat.readtext("user-data")
        assert user_data.startswith("#cloud-config\n"), "invalid cloud-init header"
        assert "prepper-stage1.sh" in user_data, "cloud-init launcher is missing"
        assert "__ADMIN_PASSWORD_HASH__" not in user_data, "password placeholder remains"
        assert "ssh_pwauth: true" in user_data, "SSH password authentication is disabled"
        assert "enable_ssh: true" in user_data, "SSH is not enabled on first boot"
        assert "PasswordAuthentication yes" in user_data, "sshd password setting is missing"
        assert "PermitRootLogin no" in user_data, "direct SSH root login is not disabled"
        config = fat.readtext("prepper-autoinstall/prepper-config.env")
        assert "REPLACE-WITH" not in config, "hotspot password placeholder remains"
        assert f"CONTENT_PROFILE={args.expected_profile}" in config, (
            f"image does not use {args.expected_profile} content profile"
        )
        cmdline = fat.readtext("cmdline.txt")
        assert len(cmdline.splitlines()) == 1, "Raspberry Pi boot arguments must be on one line"
        with args.image.open("rb") as stream:
            mbr = stream.read(512)
        disk_id = struct.unpack_from("<I", mbr, 440)[0]
        assert mbr[466] == 0x83, "second partition is not a Linux partition"
        assert f"root=PARTUUID={disk_id:08x}-02" in cmdline.split(), "root partition ID does not match the image"
        assert "rootdelay=10" in cmdline.split(), "boot-device delay is missing"
        assert "systemd.mask=userconfig.service" in cmdline.split(), "legacy account setup is still enabled"
        service = fat.readtext("prepper-autoinstall/prepper-autoinstall.service")
        assert "After=network-online.target" in service, (
            "autoinstall service does not wait for the network"
        )
        assert "cloud-final.service" not in service, (
            "autoinstall service creates a multi-user ordering cycle"
        )
        with ZipFile(io.BytesIO(embedded_zip)) as archive:
            installer = archive.read("prepper-pi4-image/install.sh").decode()
            assert "getent passwd prepper" in installer, "cloud-init account check is missing"
            assert installer.index("prepper-smart-devices.conf") < installer.index("prepper_apt_install"), (
                "SMART guard must be in place before installing packages"
            )
            smart_guard = archive.read("prepper-pi4-image/scripts/prepper-smart-devices.conf")
            assert b"ExecCondition=/usr/local/sbin/prepper-smart-check" in smart_guard
            smart_check = archive.read("prepper-pi4-image/scripts/prepper-smart-check.sh")
            assert b"17) exit 1" in smart_check and b"*) exit 255" in smart_check
            apt_helper = archive.read("prepper-pi4-image/scripts/prepper-apt.sh")
            assert b"set-ntp true" in apt_helper and b"--error-on=any" in apt_helper
            assert "Raspberry Pi 3 Model B" in installer, "Pi 3 support is missing"
            assert "Raspberry Pi 4 Model B" in installer, "Pi 4 support is missing"
            assert "Raspberry Pi 5 Model B" in installer, "Pi 5 support is missing"
            assert "nmcli connection up prepper-hotspot ifname wlan0" in installer, (
                "hotspot activation is not bound to wlan0"
            )
            for setting in (
                "connection.autoconnect-retries 0",
                "802-11-wireless.powersave 2",
                "wifi-sec.proto rsn",
                "wifi-sec.pairwise ccmp",
            ):
                assert setting in installer, f"hotspot reliability setting is missing: {setting}"
            assert "--interface wlan0" in installer, (
                "installer does not verify the portal through the hotspot interface"
            )
            assert "for _attempt in $(seq 1 30)" in installer, (
                "hotspot activation retry loop is missing"
            )
            assert "openssh-server" in installer, "OpenSSH server package is missing"
            assert "prepper-download-maps" in installer, "offline map installer is missing"
            assert "prepper-download-all" in installer, "shared content orchestrator is missing"
            for component in ("prepper-landmarks-serve", "prepper-download-landmarks", "prepper-landmarks.service"):
                assert component in installer, f"place catalog setup is missing: {component}"
            manifest = json.loads(archive.read("prepper-pi4-image/content/landmarks/landmarks-release.json"))
            assert manifest["bytes"] > 9 * 1024**3 and len(manifest["parts"]) == 5
            assert sum(part["bytes"] for part in manifest["parts"]) == manifest["bytes"]
            assert all(part["size"] < 2 * 1024**3 for part in manifest["parts"])
            for path in (
                "ai/src/aifeow/landmarks.py", "content/landmarks/coverage.json",
                "content/landmarks/licenses/CC-BY-4.0.txt", "scripts/prepper-download-landmarks",
                "scripts/prepper-landmarks-serve", "systemd/prepper-landmarks.service",
            ):
                assert "prepper-pi4-image/" + path in archive.namelist(), f"place catalog payload missing: {path}"
            assert "prepper-build-catalog" in installer, "search catalog builder is missing"
            assert "prepper-content-download.service" in installer, (
                "persistent content download service is not enabled"
            )
            assert '"${PREPPER_AUTOINSTALL:-false}" == true' in installer, (
                "installer does not prevent the autoinstall content-service race"
            )
            assert "disable --now prepper-content-download.service" in installer, (
                "installer does not stop the competing content service"
            )
            service = archive.read(
                "prepper-pi4-image/systemd/prepper-content-download.service"
            ).decode()
            assert "EnvironmentFile=/etc/prepper-library/config.env" in service, (
                "content service does not load the selected image profile"
            )
            assert "${CONTENT_PROFILE}" in service, (
                "content service does not resume the selected image profile"
            )
            orchestrator = archive.read(
                "prepper-pi4-image/scripts/prepper-download-all"
            ).decode()
            for profile in ("sd256", "sd512", "full"):
                assert "prepper-download-landmarks" in orchestrator, "place catalog does not install automatically"
                assert profile in orchestrator, f"content profile is missing: {profile}"
            for case, reserve in (("core|sd256", 24), ("sd512", 48), ("full", 80)):
                assert f"{case}) default_reserve={reserve} ;;" in orchestrator, (
                    f"{case} is missing its {reserve} GiB default reserve"
                )
            kiwix_start = archive.read(
                "prepper-pi4-image/scripts/prepper-kiwix-start"
            ).decode()
            assert "Raspberry Pi 3" in kiwix_start and "THREADS=2" in kiwix_start, (
                "Pi 3 memory tuning is missing"
            )
            assert "north-america-region.geojson" in installer, "map coverage is missing"
            assert "pmtiles-linux-arm64.tar.gz" in installer, "PMTiles CLI is missing"
            map_downloader = archive.read(
                "prepper-pi4-image/scripts/prepper-download-maps"
            ).decode()
            assert "build.protomaps.com" in map_downloader, "map source is missing"
            for zoom in ("MAP_MAXZOOM=13", "MAP_MAXZOOM=14"):
                assert zoom in map_downloader, f"low-memory map tuning is missing: {zoom}"
            assert '--maxzoom="${MAP_MAXZOOM}"' in map_downloader, (
                "map downloader does not apply the memory-aware zoom"
            )
            assert "--overfetch=0" in map_downloader, "map downloader still overfetches large ranges"
            assert "MAP_ATTEMPTS" in map_downloader, "map extraction retry loop is missing"
            healthcheck = archive.read(
                "prepper-pi4-image/scripts/prepper-healthcheck"
            ).decode()
            assert "hotspot_connection_ready" in healthcheck, (
                "health check does not verify the hotspot connection"
            )
            assert "portal_ready" in healthcheck and "--interface wlan0" in healthcheck, (
                "health check does not test the portal through wlan0"
            )
            assert "nmcli connection up prepper-hotspot ifname wlan0" in healthcheck, (
                "health check cannot repair a stopped hotspot"
            )
            downloader = archive.read(
                "prepper-pi4-image/scripts/prepper-download-kiwix"
            ).decode()
            assert "kiwix-download.lock" in downloader, (
                "Kiwix downloader is missing the single-instance lock"
            )
            assert '"--auto-file-renaming=false"' in downloader, (
                "Kiwix downloader can create duplicate .1.zim archives"
            )
            reindexer = archive.read(
                "prepper-pi4-image/scripts/prepper-reindex"
            ).decode()
            assert "Skipping an unreadable or duplicate archive" in reindexer, (
                "Kiwix indexer is not resilient to a damaged optional archive"
            )
            assert "has not passed verification" in reindexer, (
                "Kiwix indexer can expose an archive before verification finishes"
            )
            kiwix_service = archive.read(
                "prepper-pi4-image/systemd/prepper-kiwix.service"
            ).decode()
            assert "ExecStartPre" not in kiwix_service, (
                "Kiwix service still blocks every restart on a full reindex"
            )
            map_page = archive.read(
                "prepper-pi4-image/assets/maps/web/index.html"
            ).decode()
            assert "Offline North America Map" in map_page, "offline map page is missing"
            maplibre = archive.read(
                "prepper-pi4-image/assets/maps/web/vendor/maplibre-gl.js"
            ).decode()
            assert "maplibre-gl-worker.js" in maplibre, "MapLibre worker reference is missing"
            assert "maplibre-gl-worker.mjs" not in maplibre, "MapLibre worker uses an unsupported extension"
            worker = archive.read(
                "prepper-pi4-image/assets/maps/web/vendor/maplibre-gl-worker.js"
            )
            assert len(worker) > 400_000, "MapLibre worker is missing or incomplete"
            autoinstall = archive.read(
                "prepper-pi4-image/autoinstall/prepper-autoinstall.sh"
            ).decode()
            assert 'PREPPER_AUTOINSTALL=true bash "${BUILDER_DIR}/install.sh"' in autoinstall, (
                "autoinstall does not claim ownership of the content downloader"
            )
            assert '/usr/local/sbin/prepper-download-all "${CONTENT_PROFILE}"' in autoinstall, (
                "autoinstall does not use the shared content orchestrator"
            )
            kiwix_manifest = archive.read(
                "prepper-pi4-image/content/kiwix-manifest.csv"
            ).decode()
            assert ",wikem," not in kiwix_manifest, "retired WikiEM archive is still required"
            assert ",medicine," in kiwix_manifest, "medical Wikipedia archive is missing"
            for portal_file in ("guide.html", "library.html", "library.js", "costa-logo.png"):
                assert f"prepper-pi4-image/assets/portal/{portal_file}" in archive.namelist(), (
                    f"mobile portal asset is missing: {portal_file}"
                )
    finally:
        fat.close()
    print("PASS: boot partition, cloud-init launcher, configuration, and embedded ZIP verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
