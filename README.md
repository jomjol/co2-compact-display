# CO₂ Round Display – ESP32-C3 + GC9A01 + SCD30 (Compact Version)

[🇩🇪 Deutsch](README.de.md) · 🇬🇧 English

A DIY CO₂ monitor with a round display, a push button and a warning LED on a custom carrier PCB in a small 3D-printed case.
It runs ESPHome and integrates with Home Assistant.

Status: 5 Dec 2026

> **Versions:** This is the **main version** (PCB, ESP32-C3 SuperMini, case 47.8 × 59.8 × 20.8 mm).
> The first, hand-wired version with an ESP32 DevKit is kept unchanged in [`alt-handverdrahtet/`](alt-handverdrahtet/README.md) (German).
> Its parts list for the hand-built version is in section 2 of that README.

![Concept](kompakt_konzept.png)

---

## 1. Overview

An ESP32-C3 SuperMini reads an **SCD30** (CO₂, temperature, humidity) over I²C and shows the CO₂ value on a
**1.28" round display (GC9A01, 240×240)** as a gauge with a CO₂ history graph. The values are also available in Home Assistant.
Function and behaviour (display, colour levels, display "off", fresh-air calibration, LED levels) match the first version;
new is the [startup behaviour](#startup-behaviour). The parameters are documented in [`alt-handverdrahtet/README.md`](alt-handverdrahtet/README.md#4-software-esphome) (German).

| | First version (alt) | Compact (main version) |
|---|---|---|
| Construction | ESP32 DevKit, loose wires | carrier PCB 44 × 56 mm, two-layer, no jumper wires |
| Outer size (W × H × D) | 61.6 × 83.6 × 25.0 mm | **47.8 × 59.8 × 20.8 mm** |
| Envelope volume | 128.7 cm³ | **59.5 cm³ (−54 %)** |
| LED | WS2812 | SK6812 5050 (SMD on the PCB) |
| Button | thin skin in the front | 6 × 6 × 7 mm tact switch with a separately printed push button |

---

## 2. Parts list

| Qty | Part | Note |
|---|---|---|
| 1 | Carrier PCB "co2_kompakt" | 44 × 56 mm, two-layer, production data in [`kicad/fertigung/`](kicad/fertigung/) |
| 1 | ESP32-C3 SuperMini (clone) + 2 × pin header 1 × 8, 2.54 mm | keep the plastic body of the headers as a spacer |
| 1 | GC9A01 round display, 1.28", 240×240, SPI | PCB Ø 38 mm, 3.8 mm thick, flex tab 23 mm, 1 × 7 pin header on the module |
| 1 | SCD30 on Sensirion board + pin header 1 × 11, 2.54 mm | keep the plastic body (2.5 mm) as a spacer |
| 1 | Tact switch 6 × 6 × 7 mm, THT | plunger Ø 3.5 mm (measure yours) |
| 1 | SK6812 5050 (5 V, PLCC4) | **not** the MINI version 3.5 × 3.5 mm |
| 1 | Diode 1N4007 (DO-41) | mounted flat, supplies the LED with about 4.2–4.4 V |
| 1 | Resistor 330 Ω, ¼ W | in the LED data line, mounted flat |
| 2 | Screws M2 × 18, self-tapping, countersunk | case, diagonal |
| | Foam tape 0.5 mm | under the display |
| 5 | Printed parts (STL) | front, back cover, push button, light pipe, display spacer |

---

## 3. Pinout (ESP32-C3 SuperMini)

| Module pin | GPIO | Function |
|---|---|---|
| G0 | 0 | Display SCL (SPI clock) |
| G1 | 1 | Display SDA (MOSI) |
| G3 | 3 | Display DC |
| G4 | 4 | Display RST |
| – | – | Display CS tied to GND |
| G5 | 5 | SK6812 DIN via 330 Ω |
| G6 | 6 | SCD30 SDA |
| G7 | 7 | SCD30 SCL |
| G10 | 10 | Button to GND (internal pull-up) |
| 3V3 | – | Display VCC, SCD30 VDD |
| 5V | – | LED via D1 |

G2, G8, G9 (strapping pins) and G20/G21 (UART0) stay unused. There is no schematic; the connections are defined directly in the PCB layout
(see [`kicad/README.md`](kicad/README.md)).

---

## 4. Software (ESPHome)

File: [`esphome/co2-compact.yaml`](esphome/co2-compact.yaml), tested on hardware.

1. Copy `esphome/secrets.example.yaml` to `secrets.yaml` and fill in your values.
2. Compile and flash. For the first flash, hold the BOOT button of the module and plug in USB-C (GPIO9 = BOOT); later updates go over the air.
   The BOOT button is not reachable in the closed case, so flash the module before assembly.
3. Add the device `co2-compact` in Home Assistant.

SuperMini specifics: native USB port for the log (`USB_SERIAL_JTAG`), display without CS pin using `spi_mode: MODE0` and
`invert_colors: true`, I²C at 50 kHz. Details are in [`DESIGN.md`](DESIGN.md#esphome-changes).

### Startup behaviour
1. The display turns on and shows the boot screen.
2. The LED lights red, green, blue and white for 1 s each; a dot on the display shows the expected colour.
3. The boot screen shows the status of LED test, Wi-Fi and SCD30 until Wi-Fi is connected and the SCD30 delivers plausible values
   (CO₂ 350–10000 ppm, valid temperature and humidity).
4. The result stays for 3 s, then the normal view is shown for 30 s, after which the display turns off.

A button press or a fresh-air calibration ends the boot screen early. The `boot_*` parameters are listed under `substitutions`.
By default ESPHome reboots after 15 min without Wi-Fi or without an API connection, which runs the startup sequence again.
The on-screen texts are German.

### Home Assistant
The files in [`homeassistant/`](homeassistant/) are set up for the device `co2-compact` (entity IDs `sensor.co2_compact_…`, action
`esphome.co2_compact_graph_laden`):
- [`co2_compact_dashboard.yaml`](homeassistant/co2_compact_dashboard.yaml): dashboard with standard cards (CO₂ gauge, history, LED, button, calibration).
  Add it through the raw configuration editor of a new dashboard (Home Assistant ≥ 2024.10).
- [`co2_compact_verlauf.yaml`](homeassistant/co2_compact_verlauf.yaml): package that sends the CO₂ history from Home Assistant back to the display after every reconnect.
  Setup (package, access token `co2_compact_ha_token`) is described at the top of the file.

The files of the first version (device `rundes-display`) are kept unchanged in [`alt-handverdrahtet/homeassistant/`](alt-handverdrahtet/homeassistant/).

---

## 5. PCB

Folder: [`kicad/`](kicad/) · Assembly instructions: [`kicad/README.md`](kicad/README.md)

![PCB](platine_layout.png)
![Assembled PCB](platine_bestueckt.png)

- Two-layer, 44 × 56 mm, KiCad 7 (also opens in 8/9). KiCad DRC: 0 violations, 0 unconnected nets.
- Production data (Gerber ZIP, drill and position files, 1:1 print as PDF) in `kicad/fertigung/`.
- The board is generated from [`platine.py`](platine.py) (`kicad/make_kicad.py`). There is deliberately no schematic, so do not sync the nets with
  "Update PCB from Schematic".
- **Important:** Boards of the version dated 15 Nov 2026 have **mirrored LED pads**. The current version (28 Nov 2026) is fixed.
  For boards already manufactured from the older version there is a jumper-wire workaround in [`DESIGN.md`](DESIGN.md#workaround-for-boards-with-a-mirrored-led-footprint-version-of-15-nov-2026).
- Orient the LED by the top view in its datasheet, not by the chamfered corner of the package.

---

## 6. Case

Folder: [`gehaeuse/`](gehaeuse/) · Instructions: [`gehaeuse/README.md`](gehaeuse/README.md)

![Case](gehaeuse/vorschau_3d.png)

Five printed parts, printable without supports: `kompakt_front.stl`, `kompakt_rueck.stl`, `kompakt_knopf.stl`, `kompakt_lichtleiter.stl`
(transparent/natural), `kompakt_abstandshalter.stl`. The case is closed with 2 × M2 × 18 self-tapping screws.

```
pip install manifold3d trimesh numpy shapely matplotlib
python3 layout_kompakt.py    # dimensions, collision check, kompakt_konzept.png
python3 build_gehaeuse.py    # generates the STL files and checks all parts for collisions
python3 render_gehaeuse.py   # preview images
```

---

## 7. Files

| Path | Content |
|---|---|
| `README.md`, `README.de.md` | this documentation (English, German) |
| `DESIGN.md`, `ENTWURF.md` | design documentation: concept, trade-offs, detailed pinout, workaround for old boards (English, German) |
| `esphome/` | ESPHome configuration `co2-compact.yaml`, template for credentials |
| `homeassistant/` | dashboard and history package for the device `co2-compact` |
| `kicad/` | KiCad project, generator, production data |
| `platine.py`, `router.py`, `routing_auto.py`, `bestueckt.py` | PCB layout, routing, assembly image |
| `layout_kompakt.py`, `build_gehaeuse.py`, `render_gehaeuse.py` | case concept, parametric 3D model, preview images |
| `gehaeuse/` | print-ready STL files and preview images |
| `alt-handverdrahtet/` | first version (ESP32 DevKit, loose wires) with its own README (German), case, ESPHome, Home Assistant files and wiring diagram |

---

## 8. Verification status

- **Tested:** ESPHome configuration including the startup behaviour on the ESP32-C3 SuperMini.
- **Checked (by calculation):** collisions of all parts with the case, push button and light pipe (`build_gehaeuse.py`, all STL files watertight);
  KiCad DRC of the PCB.
- **Test assembly:** the printed case fits (5 Dec 2026).
- **Not verified:** long-term durability of the springs in the cover. The dimensions of the SCD30, button, plunger and LED are datasheet or assumed values and
  should be measured before printing if you use other parts. The Home Assistant package has not yet run with the compact device.
- **Limitations:** Wi-Fi range is marginal because of the ceramic-only antenna. Display "off" means a black image with a faint glow,
  because the backlight of the module is tied to VCC.

---

## 9. License

MIT License, see [`LICENSE`](LICENSE). This applies to the software, the PCB and case design files and the documentation of this repository.
