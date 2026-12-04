# Build the Axiom AI image

This builder uses the Axiom installer from the repository root and embeds the
AI application, configuration, and Hailo package in the boot partition.

Use a clean 64-bit Raspberry Pi OS Lite Trixie `.img` and the matching
Hailo GenAI Model Zoo 5.1.1 ARM64 Debian package from the
[official Raspberry Pi documentation](https://www.raspberrypi.com/documentation/computers/ai.html).
Install `pyfatfs` and `passlib` in your build environment. Give the builder a
private credentials text file with `Wi-Fi password:` and
`Local administrator password:` lines. Treat the resulting image as having
the credentials from that input file.

From the repository root:

```sh
python ai/image/build-image.py \
    --base /path/to/raspios-lite-arm64.img \
    --axiom . \
    --hailo-deb /path/to/hailo_gen_ai_model_zoo_5.1.1_arm64.deb \
    --credentials /path/to/private-credentials.txt \
    --output Costa-Axiom-AI-Pi5-1TB-v1.8.0-alpha.3.img
xz -T3 -1 -k Costa-Axiom-AI-Pi5-1TB-v1.8.0-alpha.3.img
xz -t Costa-Axiom-AI-Pi5-1TB-v1.8.0-alpha.3.img.xz
sha256sum Costa-Axiom-AI-Pi5-1TB-v1.8.0-alpha.3.img.xz > Costa-Axiom-AI-Pi5-1TB-v1.8.0-alpha.3.img.xz.sha256
```

The preview uses Axiom's public default credentials and the committed base
installer, including first-boot clock synchronization and strict APT updates.
Run the disconnected first-boot checks in the [AI guide](../../docs/AI-EDITION.md)
on a physical Pi before promoting an AI image to a stable release.
