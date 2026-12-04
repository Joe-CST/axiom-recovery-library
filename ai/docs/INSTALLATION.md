# Raspberry Pi installation

This is the alpha installation path for a Raspberry Pi 5 with AI HAT+ 2. It is not yet a one-click public image. The goal of the hardware-validation phase is to turn these exact steps into that image.

## 1. Prepare the hardware

Use:

- Raspberry Pi 5
- Raspberry Pi AI HAT+ 2
- Raspberry Pi Active Cooler
- the heatsink supplied with the HAT
- a reliable Pi 5 power supply
- a 1 TB device with at least 900 GiB usable capacity
- wired Ethernet during setup

Install the HAT while power is disconnected. Follow the official [AI HAT+ assembly and thermal instructions](https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html).

## 2. Install the operating system

Flash the current 64-bit Raspberry Pi OS Trixie image. Enable SSH and create your own login during imaging. Boot, connect Ethernet, and update once:

```bash
sudo apt update
sudo apt full-upgrade -y
sudo reboot
```

## 3. Obtain the Hailo GenAI package

The Raspberry Pi AI software guide currently documents Hailo GenAI model zoo package `5.1.1` for AI HAT+ 2. Obtain `hailo_gen_ai_model_zoo_5.1.1_arm64.deb` through the official Raspberry Pi/Hailo path described in the [Raspberry Pi AI software documentation](https://www.raspberrypi.com/documentation/computers/ai.html).

Place it here before running the installer:

```text
vendor/hailo_gen_ai_model_zoo_5.1.1_arm64.deb
```

The file is intentionally ignored by Git and is not redistributed by this source repository.

## 4. Configure the appliance

From this repository:

```bash
cp config.env.example config.env
nano config.env
```

Set a unique hotspot password. Keep `HOTSPOT_ADDRESS=10.10.10.1/24` unless you also update every recovery URL and captive-portal redirect.

## 5. Run the base installer

```bash
sudo ./install.sh
```

The installer:

- verifies Raspberry Pi 5, arm64, and Trixie;
- installs the AI HAT+ 2 driver package;
- installs the official Hailo GenAI package you staged;
- installs nginx, Kiwix, Docker, NetworkManager, SSH, and indexing tools;
- installs the local Python service and mobile web UI;
- creates the Wi-Fi hotspot and shares wired internet through it;
- enables the local model, API, Kiwix, index, and routing services.

Verify the HAT after installation:

```bash
hailortcli fw-control identify
```

## 6. Load a supported local model

Start the Hailo service and inspect the models the package exposes:

```bash
sudo systemctl restart hailo-ollama
curl --silent http://127.0.0.1:8000/hailo/v1/list | jq .
```

Set `AIFEOW_MODEL` in `/etc/aifeow/config.env` to an exact available tag. With Ethernet connected, pull it once:

```bash
sudo -u aifeow --preserve-env=AIFEOW_MODEL /usr/local/sbin/aifeow-pull-model
sudo systemctl restart aifeow
```

The default is `qwen2:1.5b` because it is one of the initial models documented for the Hailo Ollama integration. Do not assume an arbitrary Ollama model is compatible with Hailo-10H.

## 7. Load the recovery library

Use this layout:

```text
/srv/aifeow/library/
  kiwix/       *.zim archives
  medical/     PDFs, EPUBs, HTML, Markdown, or text
  water/
  food/
  shelter/
  energy/
  community/
```

To reuse content from an existing Axiom device, copy its Kiwix archives and manuals into the corresponding folders. Do not move them until the new system is verified.

Then run:

```bash
sudo chown -R aifeow:aifeow /srv/aifeow/library
sudo systemctl restart aifeow-kiwix
sudo systemctl start aifeow-index
sudo journalctl -u aifeow-index -f
```

PDF extraction uses `pdftotext`. Scanned image-only PDFs need OCR before they can be used as answer evidence.

## 8. Load the display map

Place the North America PMTiles archive at:

```text
/srv/aifeow/maps/north-america.pmtiles
```

The archive is only for drawing the map. It does not contain a routable graph.

## 9. Load the routing graph

Valhalla needs a separate graph built from OpenStreetMap data. For the 1 TB image, build and validate the graph before cloning the card. Whole-continent graph construction is I/O- and memory-intensive; do not make every end user rebuild it on a microSD card.

The included service expects:

```text
/srv/aifeow/valhalla/valhalla_tiles.tar
```

and the ARM64 image:

```text
ghcr.io/valhalla/valhalla-scripted:3.8.3-arm64
```

While Ethernet is available, load the container image with Docker, or use a pre-exported image tar during image assembly. The official [Valhalla Docker documentation](https://github.com/valhalla/valhalla/blob/master/docker/README.md) explains graph builds and prebuilt tile use.

After the graph and container image are present:

```bash
sudo systemctl restart aifeow-valhalla
curl --silent http://127.0.0.1:8002/status | jq .
```

The image-production pipeline should pin the container digest, record the OpenStreetMap extract date, and test representative routes in the United States, Puerto Rico, Canada, and Mexico.

## 10. Verify the complete system

```bash
sudo /usr/local/sbin/aifeow-healthcheck
sudo systemctl --no-pager --full status aifeow hailo-ollama aifeow-kiwix aifeow-valhalla nginx
```

Connect a phone to the configured hotspot and open:

```text
http://10.10.10.1
```

Test all of the following while Ethernet is disconnected:

1. Ask a question whose answer exists in a known local manual.
2. Confirm the answer shows a source and verify the original passage.
3. Open the Kiwix library.
4. Open and zoom the offline map.
5. Add a test incident boundary.
6. Calculate a route that crosses the boundary without it and avoids it with the boundary active.
7. Request a no-highway route and confirm the UI warns if the returned summary still reports highway use.

## 11. Clone only after validation

Before publishing a flashable image:

- stop services cleanly;
- remove SSH host keys and machine identity so first boot regenerates them;
- remove shell history and build credentials;
- preserve models, library, maps, indexes, and routing graph;
- run filesystem checks;
- shrink only with a tested image process;
- flash a second card and repeat the full disconnected test.
