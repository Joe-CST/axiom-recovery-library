<p align="center">
  <img src="docs/images/axiom-hero.png" alt="Costa Axiom Recovery Library on two phones" width="100%">
</p>

<h1 align="center">Costa Axiom Recovery Library</h1>

<p align="center">
  A private, offline survival and rebuilding library that runs on a Raspberry Pi.<br>
  Connect with your phone. No internet required after setup.
</p>

<p align="center">
  <img alt="Standard release" src="https://img.shields.io/badge/standard-v1.7.3-08bddd">
  <a href="https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.8.0-alpha.6"><img alt="AI edition preview" src="https://img.shields.io/badge/AI%20edition-v1.8.0--alpha.6-6d5bd0"></a>
  <img alt="Raspberry Pi" src="https://img.shields.io/badge/Raspberry%20Pi-3B%2FB%2B%20%7C%204B%20%7C%205B-c51a4a">
  <img alt="Works offline" src="https://img.shields.io/badge/works-offline-1f9d72">
  <img alt="Phone friendly" src="https://img.shields.io/badge/phone-friendly-6d5bd0">
  <a href="https://www.linkedin.com/in/jose-armando-costa"><img alt="Jose Armando Costa on LinkedIn" src="https://img.shields.io/badge/LinkedIn-Jose%20Armando%20Costa-0A66C2?logo=linkedin&amp;logoColor=white"></a>
</p>

## What this project does

Axiom turns a Raspberry Pi and a large SD card or SSD into a small offline
knowledge server. Ready-to-flash editions are available for **256GB, 512GB,
and 1TB** SD cards or SSDs, so you can choose the version that fits your storage
and the depth of content you want. The Pi creates its own Wi-Fi network named
**Axiom**. Connect your phone, open `http://10.10.10.1`, and use:

- first-aid, sanitation, food-growing, shelter, repair, power, communications,
  and community-recovery manuals;
- full illustrated English Wikipedia;
- searchable Kiwix archives;
- offline street maps for the United States, Puerto Rico, Canada, Mexico,
  Alaska, Hawaii, and U.S. territories;
- offline lookup for 21.8 million named places across the U.S. and Puerto Rico;
- a step-by-step recovery guide designed for a phone screen.

### Axiom AI Edition

The **1 TB AI Edition** adds **Ask AI** and **Plan route** to the familiar
Axiom portal. It requires a **Raspberry Pi 5 with the AI HAT+ 2** and a
**1 TB microSD card**. Chat runs on the HAT and answers questions in plain
English using passages from installed manuals and Kiwix archives. You can
open the cited sources from the answer.

The offline planner gives turn-by-turn directions from landmark names, map taps,
or coordinates. Try asking “Walk from the Lincoln Memorial to the White House.”
It can try to avoid highways and route around exclusion areas you enter. It
uses stored road data and has no live hazard information or road closures.

**[Download the 1 TB AI preview](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/v1.8.0-alpha.6)**
· [AI Edition setup guide](docs/AI-EDITION.md)

## One box, two jobs: travel router and offline library

> **Axiom is useful every day—not only during a disaster.**

Connect the Pi's Ethernet port to a wired network with internet access and
Axiom shares that connection with phones, tablets, and computers on its private
**Axiom** Wi-Fi network. That means the same small device can serve as a handy
travel router in a hotel, cabin, workshop, RV, or temporary location.

If the internet connection fails—or there is no internet at all—the Axiom
Wi-Fi network and the entire local knowledge library **keep working**. You can
still open `http://10.10.10.1`, read the guides, search the offline archives,
and use the downloaded maps. On the AI Edition, chat and route planning also
work offline once their first-boot setup completes. No cloud service or
subscription is required.

## 1. Choose the correct download

Choose by the **actual capacity of the card or SSD you will flash**. Do not put
the 512 GB or 1 TB edition on a 256 GB card.

| Edition | Best for | Included content | Download |
|---|---|---|---|
| **256 GB** | Lowest-cost complete setup | [OpenStreetMap](https://www.openstreetmap.org/) maps, 54 manuals, illustrated [Wikipedia](https://www.wikipedia.org/), medical, agriculture, repair, power, engineering, and practical collections | **[Download 256 GB image](https://github.com/Joe-CST/axiom-recovery-library/releases/download/v1.7.3/Costa-Axiom-Pi3-Pi4-Pi5-256GB-v1.7.3.img.xz)** |
| **512 GB** | Best balance of cost and depth | Everything in 256 GB, plus [Wiktionary](https://www.wiktionary.org/), [Wikiversity](https://www.wikiversity.org/), and the historical [Survivor Library](https://www.survivorlibrary.com/) | **[Download 512 GB image](https://github.com/Joe-CST/axiom-recovery-library/releases/download/v1.7.3/Costa-Axiom-Pi3-Pi4-Pi5-512GB-v1.7.3.img.xz)** |
| **1 TB** | Maximum offline library | Everything in 512 GB, plus [Khan Academy](https://www.khanacademy.org/) and [Project Gutenberg](https://www.gutenberg.org/) | **[Download 1 TB image](https://github.com/Joe-CST/axiom-recovery-library/releases/download/v1.7.3/Costa-Axiom-Pi3-Pi4-Pi5-1TB-v1.7.3.img.xz)** |
| **1 TB AI preview** | Pi 5 + AI HAT+ 2 | Axiom library and maps, cited local AI chat, offline landmark search, and route planning. Optional archives depend on available space. | **[Download AI Edition](https://github.com/Joe-CST/axiom-recovery-library/releases/download/v1.8.0-alpha.6/Costa-Axiom-AI-Pi5-1TB-v1.8.0-alpha.6.img.xz)** |

The image is a compact installer. On first boot, the Pi downloads and verifies
the selected library. Every edition installs the same
[U.S. and Puerto Rico place catalog](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/landmarks-us-pr-2026-12-04),
which uses about 9.3 GiB on the Pi. First setup can take many hours or several
days depending on the edition and internet speed.

### What is in each edition?

| Feature | 256 GB | 512 GB | 1 TB | 1 TB AI preview |
|---|:---:|:---:|:---:|:---:|
| Raspberry Pi support | 3B/B+, 4B, 5B | 3B/B+, 4B, 5B | 3B/B+, 4B, 5B | 5B + AI HAT+ 2 |
| Axiom Wi-Fi, mobile portal, SSH, and Ethernet sharing | ✅ | ✅ | ✅ | ✅ |
| North America and Puerto Rico offline maps | ✅ | ✅ | ✅ | ✅ |
| Offline landmark search and map pins in the U.S. and Puerto Rico | ✅ | ✅ | ✅ | ✅ |
| Practical manuals and full illustrated English Wikipedia | ✅ | ✅ | ✅ | ✅ |
| Medical, agriculture, energy, repair, engineering, and practical Q&A | ✅ | ✅ | ✅ | ✅ |
| Wiktionary and Wikiversity | ❌ | ✅ | ✅ | If space permits |
| Historical Survivor Library | ❌ | ✅ | ✅ | If space permits |
| Khan Academy and Project Gutenberg | ❌ | ❌ | ✅ | If space permits |
| On-device AI chat with local citations | ❌ | ❌ | ❌ | ✅ |
| Offline directions and exclusion areas | ❌ | ❌ | ❌ | ✅ |
| Protected free-space reserve | 24 GiB | 48 GiB | 80 GiB | 10 GiB |

[See the detailed edition comparison →](docs/IMAGE-EDITIONS.md)

## 2. What you need

At minimum:

- Raspberry Pi 3 Model B/B+, Pi 4 Model B, or Pi 5 Model B;
- a genuine 256 GB, 512 GB, or 1 TB card/SSD;
- the correct power supply for that Pi;
- an Ethernet cable and internet connection for the first setup;
- another computer for flashing the image.

For the AI Edition, use a Pi 5, the **AI HAT+ 2**, its heatsink, an Active
Cooler, and a 1 TB microSD card. Check that your case clears the HAT.

For most people, the best low-cost combination is a **Pi 4 with a 256 GB
microSD card**. For the full library, use a **Pi 5, active cooling, and a
premium 1 TB A2/V30 microSD card**.

> **Affiliate disclosure:** As an Amazon Associate I earn from qualifying purchases. The Amazon links below are paid links.

### Budget build

- [Raspberry Pi 4 Model B on Amazon (paid link)](https://www.amazon.com/s?k=Raspberry+Pi+4+Model+B&tag=jcostamz-20)
- **Budget storage:** [256 GB A2/U3 microSD card on Amazon (paid link)](https://www.amazon.com/s?k=256GB+A2+U3+microSD+card&tag=jcostamz-20)
- **Premium storage:** [256 GB high-endurance A2 microSD card on Amazon (paid link)](https://www.amazon.com/s?k=256GB+high+endurance+A2+microSD+card&tag=jcostamz-20)
- [Raspberry Pi 4 case with fan on Amazon (paid link)](https://www.amazon.com/s?k=Raspberry+Pi+4+case+with+fan&tag=jcostamz-20)
- [Official-style 15 W Pi 4 USB-C power supply on Amazon (paid link)](https://www.amazon.com/s?k=Raspberry+Pi+4+official+15W+USB-C+power+supply&tag=jcostamz-20)
- [Ethernet cable on Amazon (paid link)](https://www.amazon.com/s?k=Cat6+Ethernet+cable&tag=jcostamz-20)

### Premium build

- [Raspberry Pi 5 8 GB on Amazon (paid link)](https://www.amazon.com/s?k=Raspberry+Pi+5+8GB&tag=jcostamz-20)
- [Pi 5 active-cooling case on Amazon (paid link)](https://www.amazon.com/s?k=Raspberry+Pi+5+active+cooler+case&tag=jcostamz-20)
- [Official 27 W Pi 5 power supply on Amazon (paid link)](https://www.amazon.com/s?k=Raspberry+Pi+5+official+27W+power+supply&tag=jcostamz-20)
- **Budget storage:** [1 TB A2/U3 microSD card on Amazon (paid link)](https://www.amazon.com/s?k=1TB+A2+U3+microSD+card&tag=jcostamz-20)
- **Premium storage:** [1 TB A2/V30 microSD card from a recognized manufacturer on Amazon (paid link)](https://www.amazon.com/s?k=1TB+A2+V30+microSD+card+SanDisk+Lexar+Kingston&tag=jcostamz-20)
- [Ethernet cable on Amazon (paid link)](https://www.amazon.com/s?k=Cat6+Ethernet+cable&tag=jcostamz-20)

Want solar backup and protected storage? See the
[budget, premium, solar, battery, and weather-resistant hardware guide](docs/HARDWARE.md).
Prices and sellers change; verify compatibility before buying.

## 3. Flash the image

1. Download the edition that matches your card or SSD.
2. Download and install [Raspberry Pi Imager](https://www.raspberrypi.com/software/).
3. Insert the card or connect the SSD to your computer.
4. Open Raspberry Pi Imager.
5. Click **Choose Device** and select your Raspberry Pi model.
6. Click **Choose OS**, then **Use custom**.
7. Select the downloaded `.img.xz` file. Do **not** extract it first.
8. Choose the correct storage device.
9. Click **Next**, then choose **No** when Imager offers OS customisation.
10. Confirm the erase and wait for writing and verification to finish.

Flashing erases the selected card or SSD. Double-check the device before you
confirm.

## 4. First boot

1. Put the card in the Pi, or connect the flashed SSD.
2. Connect the Pi to your router with Ethernet.
3. Connect stable power.
4. Leave the Pi running. Do not unplug it during installation.
5. The Pi first installs its base packages over Ethernet, then creates the
   **Axiom** Wi-Fi network. The portal works while the much longer knowledge
   and map downloads continue.
6. Installation is complete when `PREPPER_READY.txt` appears on the boot
   partition or the portal reports that the library is ready.

Downloads resume after a reboot or connection loss. The 1 TB edition can take
days on a slower connection.

The **AI Edition** also downloads its Hailo model and builds a separate road
graph on first boot. The regular library status can show ready earlier. Wait
for `PREPPER_READY.txt` before running the full disconnected test. The
[AI Edition guide](docs/AI-EDITION.md) lists the model and routing logs.

The map installer adjusts detail to available memory so low-memory boards do
not run out of RAM: 2 GB systems use maximum zoom 13, 4 GB systems use maximum
zoom 14, and systems with at least 6 GiB of total RAM use maximum zoom 15. Use
an 8 GB Pi when maximum street-level detail is important.

## 5. Connect your phone

1. Open Wi-Fi settings on the phone.
2. Join **Axiom**.
3. Open Safari, Chrome, or another browser.
4. Visit **[http://10.10.10.1](http://10.10.10.1)**.
5. Add the page to the phone's home screen if desired.

<details>
<summary><strong>Default credentials</strong></summary>

- Wi-Fi name: `Axiom`
- Wi-Fi password: `AllWay$Preeped`
- Linux/SSH user: `prepper`
- Linux/SSH password: `Axiom-Prepper-2026`

These defaults are public because this is a public image. Change the Linux
password after setup with `passwd`. See [Security](SECURITY.md) for the hotspot
password command and safe deployment advice.

</details>

## See it on a phone

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/images/portal-mobile.png" alt="Axiom home page and library status" width="390"></td>
    <td width="50%" align="center"><img src="docs/images/recovery-guide-mobile.png" alt="Axiom recovery guide" width="390"></td>
  </tr>
  <tr>
    <td align="center"><strong>Choose urgent needs or search the library</strong></td>
    <td align="center"><strong>Follow a calm recovery sequence</strong></td>
  </tr>
</table>

▶ **[Watch the 77-second phone walkthrough](docs/media/axiom-phone-demo.mp4)**

## More help

- [Complete installation guide](docs/INSTALL.md)
- [Edition comparison](docs/IMAGE-EDITIONS.md)
- [AI Edition setup and testing](docs/AI-EDITION.md)
- [Hardware and off-grid shopping guide](docs/HARDWARE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Security and changing passwords](SECURITY.md)
- [Release notes](CHANGELOG.md)

If something fails, open a [GitHub issue](https://github.com/Joe-CST/axiom-recovery-library/issues)
and include the Pi model, image edition, the last screen message, and the last
30 lines of `PREPPER-INSTALL.log`.

## Important safety note

This library is a reference collection, not a substitute for qualified medical,
structural, electrical, food-safety, or radiation-safety professionals. Some
historical archives are included for preservation and are clearly identified.
Check old advice against modern guidance before acting on it.

The nuclear material explains principles, radiation safety, and emergency
context. It is not a guide to building a reactor or radioisotope generator.

## Project status

Version **1.7.2** includes first-boot clock, account setup, and download-resume
fixes in all three standard images. The boot partitions, embedded installers,
and compressed images were verified on a workstation. Test one complete first
boot on your hardware before preparing multiple cards.

The **v1.8.0-alpha.6 AI Edition** is a hardware-test preview. A physical Pi 5
booted the alpha.3 image, downloaded the essential library, and answered a
question on the AI HAT+ 2 with local sources. The full place catalog was also
tested on that Pi in the library, map, and chat. The alpha.6 image and full
North America routing graph still need end-to-end first-boot validation on hardware.

## About the creator

**Costa Axiom Recovery Library** is an independent project created and
maintained by [Jose Armando Costa](https://www.linkedin.com/in/jose-armando-costa),
a **Senior Software Development Manager at Amazon Web Services (AWS)**.

Jose creates practical, plain-English technology content that makes complex
systems easier to understand, build, and use. His work includes step-by-step
tutorials, open-source projects, hardware recommendations, architecture
guidance, troubleshooting, security practices, and affordable alternatives for
different budgets. He focuses on turning technical ideas into useful solutions
for developers, makers, technology enthusiasts, families, and small
organizations.

Costa Axiom Recovery Library is one example of that work: an open-source
project that turns a Raspberry Pi into an offline knowledge server and travel
router. Across his work, Jose emphasizes accessibility, reliability,
responsible engineering, and instructions people can confidently follow
without advanced technical experience.

- [Connect with Jose on LinkedIn](https://www.linkedin.com/in/jose-armando-costa)
- [See more projects from Joe-CST on GitHub](https://github.com/Joe-CST)

This is a personal, independent project. It is not sponsored by, affiliated
with, or endorsed by Amazon or AWS.
