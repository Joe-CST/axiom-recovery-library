# Axiom AI Edition v1.8.0-alpha.3

- Look up public landmarks offline and open them on the map.
- Ask for routes between known landmarks and refine a route in chat.
- Get cited answers from installed manuals and searchable English Kiwix
  archives, with recent question context available for follow-ups.
- Download more library content with a 10 GiB free-space reserve for the AI
  edition. Road graph creation still uses temporary build space.

This build includes the clock fix verified in the alpha.2 installation log
and adds the AI configuration file that alpha.2 failed to install. Cloud-init
owns account creation. The SMART service skips the no-monitorable-device
case and continues to report other failures.

Flash with Raspberry Pi Imager and connect wired internet for first boot.
See the [AI Edition guide](https://github.com/Joe-CST/axiom-recovery-library/blob/main/docs/AI-EDITION.md)
for hardware requirements and logs. This is a hardware-test preview. The
standard v1.7.1 images remain the stable releases.
