# Axiom AI Edition developer notes

**An offline recovery library, local AI assistant, and travel router for Raspberry Pi 5 with the AI HAT+ 2.**

Ask a question from your phone and get a plain-English answer grounded in the guides and archives stored on the Pi. You can follow the citations, browse the original material, and plan routes on offline maps. The Hailo-10H on the AI HAT+ 2 runs the language model. Prompts stay on the Pi.

This directory contains the AI application and image build tools for
[Costa Axiom Recovery Library](../README.md). The AI Edition adds **Ask AI**
and **Plan route** to the same Axiom portal and hotspot.

## Use it as a travel router

Plug the Pi into a network with wired internet and it shares that connection with devices on **Axiom** Wi-Fi. When the wired connection drops, the local library, AI, and maps stay available after first-time setup.

## Flash and connect

See the [AI Edition guide](../docs/AI-EDITION.md) for the 1 TB preview and its
hardware requirements.

1. In Raspberry Pi Imager, choose **Use custom** and select the provided `.img.xz` file. Flash it directly to the 1 TB card. This erases the selected card. Skip Imager OS customisation.
2. Install the HAT with the power off. Insert the card, connect wired Ethernet with internet access, and power on. First boot automatically provisions the software, downloads the library, model, and maps, and builds the offline road graph. This can take many hours.
3. Join **Axiom** on your phone and open [http://10.10.10.1](http://10.10.10.1). Open **Ask AI** from the home page or **Plan route** from the map. The original library may be usable before the AI and road graph are ready.
4. Once `PREPPER_READY.txt` appears on the boot partition, disconnect Ethernet and check a cited answer and a route. See [START-HERE](image/START-HERE.txt) for setup logs and more details.

> [!CAUTION]
> Check consequential answers against their sources. The route planner uses stored roads and the exclusion areas you enter. It has no live damage, road closure, or hazard information offline.

## What is implemented in this alpha

| Capability | Status |
|---|---|
| Mobile-first Costa-themed chat interface | Implemented |
| Local Hailo Ollama-compatible model connection | Implemented |
| Grounded answers with local source citations | Implemented |
| SQLite full-text index for PDF, EPUB, HTML, Markdown, and text | Implemented |
| On-demand Kiwix archive bridge | Implemented |
| Offline PMTiles map display | Implemented |
| Local Valhalla route API integration | Implemented |
| User-defined incident polygons and uncertainty buffers | Implemented |
| Highway and toll preferences | Implemented for driving |
| Raspberry Pi installer and systemd services | First alpha; requires hardware validation |
| 1 TB flashable first-boot image | Built locally for hardware validation |
| North America road graph | Built during first-boot setup |
| Recovery library and model weights | Downloaded during first-boot setup |

The first physical Pi test covers HAT inference, the full road graph build, storage use, and operation with Ethernet unplugged.

## How answers work

The AI is not used as a search-results page.

1. The user asks a normal question.
2. The local retrieval layer finds relevant passages in the offline library and, when available, Kiwix archives.
3. The local model receives those passages as evidence and writes a direct answer.
4. The answer cites sources as `[S1]`, `[S2]`, and so on.
5. If the library does not support a claim, the assistant is instructed to say what is unknown.

This is retrieval-augmented generation (RAG): retrieval happens behind the scenes, but the user gets a synthesized, conversational answer and can still open the original material.

## Map and incident workflow

The map is deterministic tooling, not model imagination:

1. Tap a start point and destination.
2. Add an incident location.
3. Enter a boundary radius obtained from a trusted source, plus an uncertainty buffer.
4. Choose driving, cycling, or walking and optional road preferences.
5. Valhalla calculates a route using stored OpenStreetMap data and excludes roads intersecting the incident polygon.
6. The AI can explain the returned maneuvers, assumptions, and warnings.

The software deliberately does **not** invent blast, fallout, flood, fire, chemical-plume, or meteor-impact boundaries from an incident name alone. Those depend on facts the offline Pi may not know. The user must enter a planning boundary.

Valhalla documents that `use_highways: 0` is a strong preference, not an absolute guarantee. The UI checks the route summary and warns if a highway segment remains.

## Target hardware

- Raspberry Pi 5
- Raspberry Pi AI HAT+ 2 (Hailo-10H, 40 TOPS INT4, 8 GB onboard memory)
- Raspberry Pi Active Cooler and the heatsink supplied with the HAT
- 1 TB high-endurance microSD card or a supported USB/NVMe storage device
- Reliable USB-C power supply
- Wired Ethernet for the initial build and large downloads

AI HAT+ 2 currently requires a Raspberry Pi 5 and 64-bit Raspberry Pi OS Trixie. The HAT can run supported small language models locally; it does not turn a Pi into a cloud-scale model server. See the official [AI HAT+ documentation](https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html) and [Raspberry Pi AI software documentation](https://www.raspberrypi.com/documentation/computers/ai.html).

## Architecture

```text
iPhone / laptop on local Wi-Fi
          |
        nginx
      /    |     \
   web   /api   /library
    |      |        |
PMTiles  Python   Kiwix
 map      API     archives
           |
   +-------+--------+
   |                |
SQLite FTS      Hailo Ollama
local index     local language model
   |
Valhalla route engine + user-entered incident polygons
```

The API binds to `127.0.0.1`. nginx is the only browser-facing service. The hotspot uses NetworkManager's shared IPv4 mode, so a wired internet connection can be shared while it exists; the local AI, library, and maps keep working when it does not.

## Repository layout

```text
src/aifeow/        local API, retrieval, model, incident, and routing code
web/               mobile chat and map interface
systemd/           Pi services and indexing timer
nginx/             local portal and API proxy
scripts/           model, Kiwix, and health helpers
config/            1 TB storage safety budget
docs/              installation, architecture, safety, and storage notes
tests/              offline unit tests
```

## Developer quick start

The Python backend uses only the standard library. A Hailo model, Kiwix, and Valhalla are optional at development time; status endpoints report which services are missing.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
```

Run a local API with temporary paths:

```bash
export AIFEOW_INDEX="$PWD/data/knowledge.sqlite3"
export AIFEOW_CONTENT_ROOT="$PWD/data/library"
aifeow-index --root "$AIFEOW_CONTENT_ROOT" --db "$AIFEOW_INDEX"
aifeow-server
```

Serve `web/` with any static server and proxy `/api/` to `127.0.0.1:8090`, or use the included nginx configuration on Linux.

## Pi installation

Read [docs/INSTALLATION.md](docs/INSTALLATION.md). The short version is:

```bash
cp config.env.example config.env
# Edit config.env and use a unique hotspot password.
sudo ./install.sh
```

This manual setup is useful for developing the AI service separately. Use the
[Axiom AI flash image](../docs/AI-EDITION.md) for an integrated install. To
rebuild it, use [Build the AI image](image/BUILD.md).

## 1 TB plan

The current safety envelope is stored in [config/storage-plan.toml](config/storage-plan.toml):

| Area | Budget |
|---|---:|
| Offline reference library | 600 GiB |
| Display map archive | 140 GiB |
| Routing graph | 120 GiB |
| AI models and indexes | 35 GiB |
| OS and updates | 25 GiB |
| Required free reserve | 10 GiB |

These are build limits, not estimates of third-party download sizes. The image builder must measure the real artifacts and fail before the free reserve is consumed.

## Safety and privacy principles

- Local by default: prompts, incident records, and answers stay on the Pi.
- Evidence before fluency: answer from retrieved sources and admit missing evidence.
- Tools before guessing: routes come from Valhalla, not from language-model memory.
- Visible assumptions: show incident radii, buffers, map age, route preferences, and remaining highway use.
- Source access: preserve the original Kiwix archives and documents for verification.
- No silent live-data claim: offline means no automatic knowledge of current conditions.

See [docs/SAFETY.md](docs/SAFETY.md) for the threat model and non-goals.

## Upstream projects and data

- [Raspberry Pi AI HAT+ 2](https://www.raspberrypi.com/products/ai-hat-plus-2/)
- [Hailo Ollama integration on Raspberry Pi](https://www.raspberrypi.com/documentation/computers/ai.html)
- [Valhalla routing API](https://valhalla.github.io/valhalla/api/route/api-reference/)
- [Kiwix](https://www.kiwix.org/)
- [PMTiles](https://docs.protomaps.com/pmtiles/)
- [OpenStreetMap](https://www.openstreetmap.org/)

Map data is © OpenStreetMap contributors. Each offline archive and manual retains its own license and attribution requirements.
