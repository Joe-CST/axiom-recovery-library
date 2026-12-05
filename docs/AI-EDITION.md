# Axiom AI Edition

The AI Edition is a 1 TB edition of Costa Axiom Recovery Library for Raspberry
Pi 5 with the Raspberry Pi AI HAT+ 2. It adds **Ask AI** and **Plan route** to
the existing Axiom portal.

## Flash and connect

1. Get the image and SHA-256 file from the
   [v1.8.0-alpha.6 preview release](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.8.0-alpha.6).
2. In Raspberry Pi Imager, select Pi 5, choose **Use custom**, and select the
   `.img.xz` file. Flash a 1 TB microSD card and skip Imager OS customisation.
   Flashing erases the selected card.
3. With the Pi powered off, fit the AI HAT+ 2 and its heatsink. Insert the
   flashed card and connect Ethernet with internet access. Boot the Pi.
4. Join **Axiom** Wi-Fi and open [http://10.10.10.1](http://10.10.10.1).
   The portal opens before all downloads finish. Use the Wi-Fi and SSH defaults
   in the [main README](../README.md#5-connect-your-phone).
5. Allow time for the model download, library downloads, maps, and road graph
   build. The setup writes `PREPPER_READY.txt` to the boot partition when its
   checks complete. The full first boot can take many hours.

| Boot-partition file | What it shows |
|---|---|
| `PREPPER-INSTALL.log` | Clock synchronization, package installation, and library progress |
| `AIFEOW-MODEL.log` | Hailo detection, model download, and test inference |
| `AIFEOW-ROUTING.log` | Road data download and local graph construction |

The installer enables network time synchronization before installing packages.
If sync is unavailable, setup continues only after APT validates fresh signed
package lists with the current clock. If that check fails, leave Ethernet
connected so the installer can retry. The log records the Pi’s UTC time and
any package verification errors.

## Ask AI and plan a route

Open **Ask AI** to ask a question and follow the citations to the original
manuals or archive pages. The language model runs on the AI HAT+ 2. The Pi
handles document indexing, retrieval, and route calculation.

The included U.S. and Puerto Rico landmark catalog adds named points to
**Library → Find an offline place**, **Ask AI**, and the route planner. Search
for a name or use `name, city, state` to narrow the results. When chat finds
several places with the same name, it shows the matches on the map so you can
choose one. Map points retain the local catalog source and category.

First boot downloads and verifies the shared catalog. It occupies about
9.3 GiB at `/srv/prepper-library/landmarks/landmarks.sqlite`, with
`coverage.json` and source notices beside the database. `AIFEOW_LANDMARKS` can
point at a different local copy for chat and the planner. Curated named pins
are available before the full database is installed.

Open **Maps → Plan route** to choose a start, destination, and travel mode.
For driving, select **Try to avoid highways** if you prefer local roads. The
result reports highway use if a highway segment remains. Add a radius and
optional buffer around an incident with a known location. Axiom evaluates
the exclusion areas you supply against the stored road graph. Follow current
official directions and posted closures when available.

The same offline landmark directory is available in chat and the map. Try
“Show the White House on the map,” “Walk from the Lincoln Memorial to the
White House,” or “Avoid highways” after a driving route. The map can use a
landmark as a start, destination, or incident location. Public landmark pins
are approximate and may need a nearby access point or map tap. Use map taps
or coordinates for places outside the directory.
[See the catalog’s sources, coverage, and attribution.](../content/landmarks/README.md)

Chat retrieves passages from indexed local manuals and searchable English
Kiwix archives. For a follow-up question, it can reuse the topic from the
recent conversation. The model answers from the passages it retrieves. Sources
such as image-only documents and archives without a text index have limited
chat coverage and remain accessible in the library.

After setup, unplug Ethernet and test a cited answer, a library link, the
offline map, and a route. Test a route with an exclusion area before relying
on that workflow. When wired internet is available again, the hotspot shares
it with connected devices.

## Preview status

The flash image embeds the installer and Hailo software. First boot obtains
the model weights, library, and maps, and builds the route graph. Large
optional collections may be skipped to protect the 10 GiB storage reserve.
Creating the road graph still needs temporary workspace during setup.
This preview still needs first-boot and disconnected validation on a
physical Pi 5 with an AI HAT+ 2.

If first boot reports an account or SMART service error, check the journal
with `sudo journalctl -b -u userconfig -u smartmontools --no-pager`. The AI
image provisions `prepper` through cloud-init and skips the legacy interactive
account wizard. The SMART monitor skips startup if its probe detects no
monitorable devices. Other probe errors remain visible.

Developer notes and source are under [`ai/`](../ai/).
