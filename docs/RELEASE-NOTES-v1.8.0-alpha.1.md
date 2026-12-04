# Costa Axiom Recovery Library v1.8.0-alpha.1

The **1 TB Axiom AI Edition** is a hardware-test preview for the Raspberry Pi 5
with an AI HAT+ 2. It uses the same Axiom hotspot, mobile portal, guide,
library browser, maps, and wired internet sharing.

- **Ask AI** answers in plain English using installed manuals and Kiwix
  archives with links to its sources. The Hailo-10H runs the language model.
- **Plan route** gives offline directions using stored OpenStreetMap data.
  It can favor local roads and check routes against your exclusion areas.
- The image includes the upstream Axiom fixes for installer resume and
  memory-aware map extraction.

Flash the `.img.xz` directly in Raspberry Pi Imager. Connect wired internet
for the first boot so the Pi can get the model, library, and maps and build
the road graph. The full setup can take many hours. Use the SHA-256 file to
check the download.

The image and application checks ran on a workstation. Full first boot and
disconnected HAT and route validation on a physical Pi are in progress. The
standard [v1.7.1 release](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.7.1)
remains the stable release for the 256 GB, 512 GB, and 1 TB editions.

See the [AI Edition guide](https://github.com/Joe-CST/axiom-recovery-library/blob/main/docs/AI-EDITION.md)
for the hardware requirements, setup steps, and log locations.
