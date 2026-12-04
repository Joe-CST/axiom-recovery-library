# Axiom AI Edition v1.8.0-alpha.2

This preview fixes the first-boot clock failure reported on a Pi 5. The
incorrect date caused APT to reject newly signed package lists. APT then used
older lists and failed with HTTP 404 during package installation.

The installer now enables network time synchronization and waits up to
90 seconds. If it cannot sync, it checks the signed package lists with the
current clock. It installs packages only after the update succeeds. Failed
attempts get fresh package lists before retrying. Package signatures and
date validation remain enabled.

Flash the image to a 1 TB microSD card or supported USB SSD and use wired
Ethernet on first boot with the Raspberry Pi 5 and AI HAT+ 2. See the
[AI Edition guide](https://github.com/Joe-CST/axiom-recovery-library/blob/main/docs/AI-EDITION.md)
for instructions and log locations.

The clock handling passed simulated first-boot tests. This release remains
a hardware-test preview. Standard Axiom v1.7.1 remains the stable release.
