"""Build the Axiom AI edition from clean Raspberry Pi OS and a committed Axiom base."""

import argparse
import hashlib
import importlib.util
import io
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


ZOO_HASH = "17d5b476320b72ec199032e7a7b87ba72cb51311d56a9f0604213b7a9056deb9"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("base", "axiom", "hailo-deb", "output", "credentials"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    axiom = args.axiom.resolve()
    if not (axiom / "tools/build_autoinstall_image.py").is_file():
        raise SystemExit("Pass the root of the Axiom Recovery Library checkout.")
    if args.output.exists():
        raise SystemExit("Choose a new output filename.")
    if hashlib.sha256(args.hailo_deb.read_bytes()).hexdigest() != ZOO_HASH:
        raise SystemExit("The Hailo Model Zoo 5.1.1 package checksum does not match.")

    spec = importlib.util.spec_from_file_location("base_builder", axiom / "tools/build_autoinstall_image.py")
    base_builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base_builder)
    credentials = args.credentials.read_text(encoding="utf-8-sig")
    wifi = re.search(r"^Wi-Fi password: (.+)$", credentials, re.M).group(1)
    admin = re.search(r"^Local administrator password: (.+)$", credentials, re.M).group(1)

    with TemporaryDirectory() as temp:
        build = Path(temp)
        (build / "autoinstall").mkdir()
        for name in ("prepper-stage1.sh", "prepper-autoinstall.service", "user-data.template", "meta-data", "network-config"):
            (build / "autoinstall" / name).write_bytes((axiom / "autoinstall" / name).read_bytes())
        (build / "autoinstall/prepper-autoinstall.sh").write_bytes((root / "image/prepper-autoinstall.sh").read_bytes())

        archive_path = build / "builder.zip"
        upstream = subprocess.check_output(
            ["git", "-C", str(axiom), "archive", "--format=zip", "HEAD", "VERSION",
             "assets", "content", "nginx", "scripts", "systemd", "install.sh"]
        )
        prefix = "prepper-pi4-image/"
        with ZipFile(io.BytesIO(upstream)) as original, ZipFile(archive_path, "w", ZIP_DEFLATED, compresslevel=3) as payload:
            for item in original.infolist():
                if not item.is_dir():
                    payload.writestr(prefix + item.filename, original.read(item))
            for directory in ("image", "src", "web", "systemd"):
                for item in sorted((root / directory).rglob("*")):
                    if item.is_file() and "__pycache__" not in item.parts and "vendor" not in item.parts:
                        payload.write(item, prefix + "ai/" + item.relative_to(root).as_posix())
            payload.write(args.hailo_deb, prefix + "ai/vendor/hailo_gen_ai_model_zoo_5.1.1_arm64.deb")

        sys.argv = [sys.argv[0], "--base-image", str(args.base), "--output-image", str(args.output),
                    "--builder-zip", str(archive_path), "--project-dir", str(build),
                    "--credentials-file", str(build / "private-credentials.txt"), "--profile", "full",
                    "--country", "US", "--ssid", "Axiom", "--hotspot-password", wifi,
                    "--admin-password", admin, "--fixed-identity"]
        if base_builder.main():
            raise SystemExit("The Axiom image builder failed.")

        from passlib.hash import sha512_crypt
        from pyfatfs.PyFatFS import PyFatFS

        with PyFatFS(str(args.output), offset=base_builder.mbr_fat_offset(args.output), preserve_case=True) as fat:
            cmdline = fat.readtext("cmdline.txt").strip()
            # Cloud-init owns the prepper account on this appliance.
            boot_flag = "systemd.mask=userconfig.service"
            if boot_flag not in cmdline.split():
                fat.writetext("cmdline.txt", f"{cmdline} {boot_flag}\n")
            assert boot_flag in fat.readtext("cmdline.txt").split()
            fat.writetext("PREPPER-READ-ME.txt",
                "Costa Axiom Recovery Library AI Edition\r\n\r\n"
                "Use a Raspberry Pi 5, an AI HAT+ 2 and a 1 TB card.\r\n"
                "Connect wired internet on the first boot. Keep power connected.\r\n"
                "Setup attempts network clock sync before installing packages.\r\n"
                "Join Axiom Wi-Fi and open http://10.10.10.1/\r\n"
                "See PREPPER-INSTALL.log, AIFEOW-MODEL.log and AIFEOW-ROUTING.log.\r\n")
            embedded = fat.readbytes("prepper-autoinstall/prepper-builder.zip")
            assert embedded == archive_path.read_bytes()
            with ZipFile(io.BytesIO(embedded)) as verified:
                for filename in ("appliance.env", "smart-check.sh", "smart-devices.conf"):
                    path = root / "image" / filename
                    assert verified.read(prefix + "ai/image/" + filename) == path.read_bytes()
            image_config = fat.readtext("prepper-autoinstall/prepper-config.env")
            assert "HOTSPOT_SSID=Axiom\n" in image_config
            assert "CONTENT_PROFILE=full\n" in image_config
            assert "UNIQUE_CLONE_IDENTITY=false\n" in image_config
            user_data = fat.readtext("user-data")
            password_hash = re.search(r'passwd: "(\$6\$[^"]+)"', user_data).group(1)
            assert sha512_crypt.verify(admin, password_hash)
            assert "ssh_pwauth: true" in user_data
            assert fat.readbytes("prepper-autoinstall/prepper-autoinstall.sh") == (root / "image/prepper-autoinstall.sh").read_bytes()
            unit = fat.readtext("prepper-autoinstall/prepper-autoinstall.service")
            assert "After=network-online.target\n" in unit and "cloud-final.service" not in unit
        print("Verified embedded payload, Axiom settings, SSH login and first-boot installer.")


if __name__ == "__main__":
    main()
