# Costa Axiom Recovery Library v1.7.2

This maintenance release updates the standard 256 GB, 512 GB, and 1 TB flash images for Raspberry Pi 3 Model B/B+, Pi 4 Model B, and Pi 5 Model B.

- First boot attempts to synchronize the clock before package installation. APT requires a fresh, signed package index and retries transient failures.
- Cloud-init provisions the `prepper` account. The legacy user setup service is masked to avoid a conflicting first-boot setup.
- The optional SMART monitor skips systems with no drive that supports SMART, including most microSD setups. Other monitoring errors still surface.
- The installer resumes after a reboot without starting a competing content download. Map downloads use less memory on older Pis and retry interrupted transfers. The library plan drops the retired WikiEM archive, retains medical collections, and uses a direct link for the NRC manual. [Installer and download fixes](https://github.com/Joe-CST/axiom-recovery-library/pull/4)

Choose the image that matches your storage capacity. Verify its SHA-256 file, flash the `.img.xz` with Raspberry Pi Imager using **Use custom**, skip Imager OS customization, and connect wired internet for the first boot. Join **Axiom** and open `http://10.10.10.1`. See the [installation guide](https://github.com/Joe-CST/axiom-recovery-library/blob/main/docs/INSTALL.md) for detailed steps.

The release images passed boot-partition, embedded installer, and compressed-image checks on a workstation. A complete first boot on each Pi model still needs hardware testing.

The [1 TB AI Edition preview](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.8.0-alpha.3) already includes the applicable boot and installer fixes. It requires a Raspberry Pi 5 and AI HAT+ 2.
