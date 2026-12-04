# Axiom AI Edition v1.8.0-alpha.4

This preview fixes a model-download error observed on a Raspberry Pi 5 with an AI HAT+ 2. The Hailo server could report a successful download and then close the HTTP transfer early. Axiom now checks the server's final download status, confirms that the model appears in its local model list, and generates a test reply before marking AI setup complete.

A physical Pi 5 booted the preceding alpha.3 image, brought up the portal, started downloading the library, and generated a reply on the Hailo-10H. The alpha.4 image and model-download regression tests passed on a workstation. Complete library setup and routing still need end-to-end hardware testing.

For a new installation, flash the `.img.xz` to a 1 TB card with Raspberry Pi Imager and connect wired internet for the first boot. See the [AI Edition guide](https://github.com/Joe-CST/axiom-recovery-library/blob/main/docs/AI-EDITION.md). The [standard 256 GB, 512 GB, and 1 TB images](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.7.2) remain the stable release.
