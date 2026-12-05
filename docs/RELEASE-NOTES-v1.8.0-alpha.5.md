# Axiom AI Edition v1.8.0-alpha.5

This preview fixes two first-boot issues that could stall offline directions.

- The installer now installs the Docker command-line package alongside the Docker engine and verifies that the client can reach the engine during AI setup.
- Routing setup follows Geofabrik's checksum redirects and validates the checksum record before fetching the North America and Puerto Rico road data.

The fixes were applied on a physical Pi 5. The Docker client reached the local engine, both road datasets passed verification, and the North America graph build started. The complete graph and first boot still need end-to-end hardware testing.

For a new installation, flash this release's `.img.xz` to a 1 TB card and connect wired internet on first boot. See the [AI Edition guide](https://github.com/Joe-CST/axiom-recovery-library/blob/main/docs/AI-EDITION.md). The [standard v1.7.2 images](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.7.2) remain the stable release.
