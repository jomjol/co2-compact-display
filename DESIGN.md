# CO₂ Round Display (Compact) – Design Documentation

[🇩🇪 Deutsch](ENTWURF.md) · 🇬🇧 English

Technical background on concept, PCB and case. Overview, parts list and commissioning are in the [README](README.md). The first, hand-wired version lives in [`alt-handverdrahtet/`](alt-handverdrahtet/README.md) (German) and is called the "original" here.

Status: 28 Nov 2026 (LED pads corrected; boards of the version dated 15 Nov 2026 have mirrored LED pads) · Concept and PCB design (ESP32-C3 SuperMini, 1N4007 and R1 mounted flat, SK6812 5050 SMD LED, two-layer), not manufactured, not printed.
Display dimensions are measured; ESP32, SCD30, button and LED dimensions are datasheet or assumed values → check before manufacturing.

![Concept](kompakt_konzept.png)
![PCB](platine_layout.png)
![Assembled PCB](platine_bestueckt.png)

---

## 1. Starting point: first version (mechanical)

| Feature | Original (alt-handverdrahtet) |
|---|---|
| Outer size | 61.6 × 83.6 × 25.0 mm (W × H × D), envelope volume ≈ 129 cm³ |
| Construction | front shell + back cover, rebate joint, 4× M2 × 10 countersunk in corner bosses |
| Zones | **top:** display (tab pointing down) directly behind the front, ESP32 DevKit sits *behind* the display; **bottom:** SCD30, thermally separated by a partition, ventilation at front and sides |
| Mounting | display in a ring pocket of the front; ESP32 and SCD30 on supports/guides in the cover; button and LED behind a thin skin each on the front |
| Wiring | loose wires |
| Size drivers | **width** = ESP32 DevKit 55 mm + USB overhang; **depth** = DevKit pin headers (8.5 mm) + display; **height** = display + tab + partition + SCD30 zone stacked |

Conclusion: the DevKit determines width and depth. Display (Ø 38 + tab) and SCD30 (35 × 23 × 7) are the real lower limits.

---

## 2. ESP32 variant: ESP32-C3 SuperMini

The **ESP32-C3 SuperMini** (22.52 × 18 mm, clone, 4-pack from Amazon) was chosen. It replaces the originally planned Seeed XIAO ESP32-C3; layout, case concept and documentation are switched to the SuperMini.

**GPIO needed: 8** (display SCK, MOSI, DC, RST · I²C 2 · button 1 · SK6812 1). Display CS is tied to GND.

### Differences to the XIAO

| | XIAO ESP32-C3 | SuperMini |
|---|---|---|
| Connection | 14 castellated pads, SMD soldered flat | **2 × 8 holes, 2.54 mm, row spacing 15.24 mm**, pin header through the PCB |
| Mounting height above the PCB | 3.5 mm | **7.0 mm** (2.5 mm header body as spacer + 4.5 mm module) |
| Antenna | U.FL socket, external antenna | **ceramic antenna only** (shorter Wi-Fi range, already marginal at −72 dB in the original) |
| Usable GPIO | 11 | 13 (2, 8, 9 are strapping pins and stay free) |

### Pinout (SuperMini, adapted to the PCB layout)

View of the PCB from the back, component side of the module visible, USB-C on the left. Upper hole row from left to right: **5V, GND, 3V3, G4, G3, G2, G1, G0**; lower row: **G5, G6, G7, G8, G9, G10, G20, G21**. This matches the description "USB on top: right 5V·GND·3V3·4·3·2·1·0, left 5·6·7·8·9·10·20·21".

| Module pin | GPIO | Function | Note |
|---|---|---|---|
| G4 | 4 | Display RST | |
| G3 | 3 | Display DC | |
| G1 | 1 | Display SDA (MOSI) | |
| G0 | 0 | Display SCL (SPI clock) | |
| – | – | Display CS → **GND** | fixed on the PCB |
| G10 | 10 | Button (to GND, internal pull-up) | |
| G5 | 5 | SK6812 DIN via R1 330 Ω | |
| G6 | 6 | SCD30 SDA | |
| G7 | 7 | SCD30 SCL | |
| G2, G8, G9, G20, G21 | – | free | G2/G8/G9 strapping (G8 = blue LED, G9 = BOOT button), G20/G21 = UART0 |
| 3V3 | – | Display VCC, SCD30 VDD | |
| 5V | – | LED via D1 (≈ 4.2–4.4 V) | |

**I²C pull-ups:** none external. The SCD30 has internal 45 kΩ pull-ups, plus the internal ones of the ESP; the original also runs without external resistors (50 kHz, short wires).

### ESPHome changes

The complete configuration, tested on hardware, is in [`esphome/co2-compact.yaml`](esphome/co2-compact.yaml) (credentials: copy `esphome/secrets.example.yaml` to `secrets.yaml`). Board name for the SuperMini: `esp32-c3-devkitm-1`.

```yaml
esp32:
  board: esp32-c3-devkitm-1
  variant: esp32c3
  framework:
    type: esp-idf

logger:
  hardware_uart: USB_SERIAL_JTAG   # SuperMini has a native USB port; GPIO20/21 stay free

spi:
  clk_pin: GPIO0
  mosi_pin: GPIO1

i2c:
  sda: GPIO6
  scl: GPIO7
  frequency: 50kHz

display:
  - platform: mipi_spi
    model: GC9A01A
    # no cs_pin: CS is tied to GND
    dc_pin: GPIO3
    reset_pin: GPIO4
    rotation: 180          # tab points up
    invert_colors: true    # this module only shows correct colours inverted (without: white image)
    spi_mode: MODE0        # without a CS pin the default would be MODE3; MODE0 worked in testing
    data_rate: 10MHz

binary_sensor:
  - platform: gpio
    pin: { number: GPIO10, mode: INPUT_PULLUP, inverted: true }

light:
  - platform: esp32_rmt_led_strip
    pin: GPIO5
```

Flashing: the first time, hold BOOT and plug in USB-C (GPIO9 = BOOT), later over the air. The BOOT button of the module is not reachable in the closed case; for the first commissioning, flash the module before assembly.

---

## 3. Compact case

| | Original | Compact |
|---|---|---|
| Outer size (W × H × D) | 61.6 × 83.6 × 25.0 mm | **47.8 × 59.8 × 20.8 mm** |
| Envelope volume | 128.7 cm³ | **59.5 cm³ (−54 %)** |
| Front area | 51.5 cm² | 28.6 cm² (−44 %) |
| Wiring | loose wires | carrier PCB 44 × 56 mm, two-layer, no jumper wires |

Collision check (`layout_kompakt.py` and `build_gehaeuse.py`, with SuperMini on a pin header, D1/R1 mounted flat, SMD LED at the front and push button): no collisions, the outer dimensions stay the same. Smallest clearances: display–ring pocket 0.50 mm (play), LED–display tab 4.0 mm, SCD30–screw boss 0.55 mm, button pads–PCB cut-out 0.79 mm, button–display tab 1.0 mm, button–screw boss 1.5 mm, D1–inner wall 1.95 mm, R1–inner wall 2.15 mm, SuperMini–cover 3.4 mm, D1–cover 7.3 mm, R1–cover 7.7 mm.

### z stack (from the front)

```
Front 1.2 | Display 3.3 | Gap 2.6 (pin header) | PCB 1.6 | SCD30: pin header 2.5 + 7  (SuperMini: header 2.5 + 4.1, 3.9 mm below the cover) | Air 1.0 | Cover 1.6  = 20.8 mm
```

Display (measured): PCB Ø 38, thickness 3.8 mm (effective 3.3 mm in the stack, fit test 5 Dec 2026), gap to the carrier PCB 2.6 mm (carrier PCB 5.9 mm behind the display front), visible diameter 33.9 mm, tab 23 mm wide, protruding 7.5 mm beyond the circle, window Ø 33.0.

### Construction
- **Display** rotated by 180° (tab at the top), plugs with its pin header directly into the PCB and additionally sits in a ring pocket of the front (clearance 1.6 mm on the diameter = 0.8 mm per side, tab cut-out 24 mm instead of 23 mm tab width + 1 mm, ring 1.2 mm wide, 3 mm high; loose spacer under the display, 5 front supports for the PCB) with 0.5 mm foam tape.
- **Button** 6 × 6 mm THT, **7 mm high** (4.3 … 7.1 mm possible, 8 mm not), top left next to the tab. A **separately printed push button** (Ø 5.4) protrudes **1 mm above the front**, runs in a guide collar behind the front (3.0 mm guide) and presses on the plunger from inside; a retaining collar behind the guide collar holds it in place.
- **LED** top right (seen from the front): **SK6812 5050** (5.0 × 5.0 mm, 1.6 mm high, PLCC4, 5 V type) soldered as SMD directly on the **front side** of the PCB (centre x = 18.0, y = 24.0 from the front centre), shining forward. A thick-walled **light channel** (wall 1.9 mm) in the front leads to just above the LED; in it sits a **separately printed light pipe** (Ø 3.6, transparent/natural) that ends flush with the front. This way only the dot lights up and not the whole front. The PCB cut-out is no longer needed; the LED sits next to the display tab (4.0 mm clearance) and below the display level (1.6 mm, header 2.6 mm). **Orient it by the datasheet top view when assembling** (see `kicad/README.md`), not by the chamfered corner of the package.
- **SuperMini** on the back at the top, soldered into the PCB with a pin header (plastic body stays as a 2.5 mm spacer), pins on the front trimmed to ≤ 1 mm. USB-C through the right side wall (seen from the front), **centre 15.6 mm behind the front** (12.9 mm for the XIAO; adjust the wall cut-out accordingly).
- **SCD30** on the back at the bottom on a **standard pin header 1 × 11 (plastic body 2.5 mm as spacer, like the display and SuperMini)**, sensor side towards the cover, **pin row on the lower long side** (away from the module); **partition rib** on the cover + **milled slot** 1.2 mm in the PCB between SuperMini and SCD30.
- **Screws:** 2× M2 × 18 self-tapping, diagonal (seen from the front top left, bottom right) into corner bosses on the wall; PCB with radius cut-outs R 2.65.
- **Ventilation:** cover behind the SCD30 + bottom wall (supply air), top wall (exhaust air).
- **Antenna:** the ceramic antenna sits at the module end opposite the USB-C (PCB centre, left seen from the front). The ground plane is cleared underneath, and there are no traces in front of it. For poor Wi-Fi: antenna modification of the SuperMini (wire stub) or a different module.
- **D1 and R1 mounted flat** at the upper PCB edge (back): D1 1N4007 pitch 7.62 mm (body 5.0 mm long, Ø 2.7, 2.7 mm high), R1 330 Ω pitch 10.16 mm (body 6.3 mm, Ø 2.3, 2.3 mm high). They stand about 3 mm instead of 6–7 mm above the PCB; 6.3 / 6.7 mm of air to the cover, 1.95 / 2.15 mm to the upper inner wall.

---

## 4. Carrier PCB

Files: `platine_layout.png` (overview), `kicad/fertigung/platine_1zu1_druck.pdf` (copper side and front side 1:1 on A4 landscape, with component outlines and a 50 mm check scale, generated by `kicad/make_druck_pdf.py`), `platine.py` (geometry, routing, DRC).

**KiCad project and production data:** folder [`kicad/`](kicad/README.md) – `co2_kompakt.kicad_pcb`, Gerber ZIP to upload to the manufacturer, drill and position files. KiCad DRC: 0 violations, 0 unconnected nets.

**Key data:** 44 × 56 mm, FR4 1.6 mm, **two-layer (B.Cu back + F.Cu front)**, 25 vias (Ø 0.7 / drill 0.35 mm, 24 of them GND connection between the two ground planes, 1 signal via), no jumper wire. Traces 0.4 mm (signal), 0.5 mm (3V3/5V/VDD), minimum clearance 0.32 mm achieved (rule 0.25 mm, manufacturers can do 0.15 mm). Ground plane on **both** layers, connected through the THT pads and the vias. No copper in the **antenna keep-out** (8 × 12 mm at the module end, both layers). No trace runs between two holes of a hole row any more; smallest trace width 0.4 mm.

**DRC result:** no clearance violation, no copper closer than 0.3 mm to the edge/slot, nothing in the antenna keep-out, all 13 nets connected across both layers (the own check in `platine.py` and the KiCad DRC agree).

### Routing principle
- **Two layers:** the traces change layers almost only through the plated-through pads (THT parts); a single signal via (DIN0) is needed. The remaining vias connect the ground planes.
- **By hand (B.Cu):** display bus (RST, DC, MOSI, SCK) as a staircase in four levels between the upper hole row and the display header, without crossings; SDA and SCL as a staircase under the SCD30; button (G10) under the module to the right and up.
- **By the router (`router.py`, 0.1 mm grid, both layers):** 3V3 (→ display header and SCD30), DIN (R1 → LED) and VDD (D1 cathode → LED) on **F.Cu**, 5V (→ D1 anode) on B.Cu, DIN0 (G5 → R1) on B.Cu with one via to F.Cu. The result is stored in `routing_auto.py` and checked by `platine.py`.
- **Ground:** the GND plane on both layers connects the GND pads (SuperMini, display header CS/GND, button, SCD30 GND/SEL, LED) without dedicated traces; 24 stitching vias on an 8 mm grid. Pads are fully connected to the plane (no thermal spokes) – use a slightly higher soldering temperature.
- **SCD30:** SDA (G6), SCL (G7), GND and 3V3 arrive at the pin row in the order SDA, SCL, GND, VIN. SEL is tied to GND (I²C mode), RDY and PWM stay open, the four unlabelled pads are mechanical only.
- **LED branch:** 5V → D1 → VDD (the 1N4007 drops to ≈ 4.2–4.4 V so that 3.3 V data is reliably detected as high; SK6812 threshold at 0.7 × VDD ≈ 3.0 V), DIN via R1 (330 Ω). DOUT of the LED is unused (pad without net).
- **Antenna:** in the keep-out at the module end there is neither copper nor a trace nor a via on either layer.

### PCB parts list

| Ref. | Part | Package | Side |
|---|---|---|---|
| U1 | ESP32-C3 SuperMini (clone) + 2 × pin header 1 × 8, 2.54 mm (keep the plastic body, long pin ends towards the PCB) | THT, row spacing 15.24 mm | back |
| J1 | Display GC9A01 (pin header 1 × 7, 2.54 mm, on the module) | THT | front |
| J2 | SCD30 on a standard pin header 1 × 11 (plastic body 2.5 mm stays as a spacer; at least pins 1–7) | THT | back |
| SW1 | Tact switch 6 × 6 × 7 mm (4.3 … 7.1 mm; 8 mm does not fit), plunger Ø 3.5 mm, plus separately printed push button | THT | front |
| LED1 | SK6812 5050 (5.0 × 5.0 mm, PLCC4, 5 V type) | SMD, pads 1.5 × 1.0 mm, pitch 3.2 mm | front |
| D1 | 1N4007 (DO-41, axial) | THT, **flat**, pitch 7.62 mm, body 5.0 × Ø 2.7 mm | back |
| R1 | 330 Ω, 1/4 W (axial) | THT, **flat**, pitch 10.16 mm, body 6.3 × Ø 2.3 mm | back |

### Component positions (view from the front, origin lower left corner)

| Reference point | X | Y |
|---|---|---|
| J1 pin VCC / pin RST | 14.38 / 29.62 | 49.50 |
| Display centre | 22.00 | 25.50 |
| SW1 centre | 6.50 | 48.00 |
| LED1 centre (SK6812 5050, light pipe) | 40.00 | 52.00 |
| D1 anode / cathode (flat, pitch 7.62) | 34.90 / 27.28 | 53.00 |
| R1 pin 1 / pin 2 (flat, pitch 10.16) | 24.00 / 13.84 | 53.00 |
| U1 centre | 32.74 | 36.88 |
| U1 pin 1 (5V, upper row) | 41.63 | 44.50 |
| J2 pin VIN (pitch 2.54 to the right, 11 pads) | 6.50 | 2.50 |
| Screw cut-outs R 2.65 | 1.70 / 42.30 | 54.30 / 1.70 |
| Milled slot 1.2 mm | X 2.0 … 30.5 | Y 23.5 … 24.7 |

### Check before manufacturing
1. **Pin order of the display header.** According to the owner's feedback from the module: seen from the front with the tab at the top VCC, GND, SCL, SDA, DC, CS, RST (left → right); on the copper side therefore mirrored RST … VCC. According to the owner, the tab protrudes 7.5 mm beyond the circle (2.5 mm shorter than assumed before), the pin row lies 2.5 mm before the end of the tab (assumed, verify). Please check both on the printout.
2. **Position of the SCD30 pin row:** on the long side, estimated from the photo: centre of the VIN pad 2.0 mm from the short and 2.0 mm from the long module edge. Measure it and enter it in `platine.py` (`SCD_VIN_TO_SHORT_EDGE`, `SCD_ROW_TO_LONG_EDGE`), then run `kicad/make_kicad.py` and `kicad/fertigung.sh` again.
3. **Check the SK6812 footprint** against the datasheet (pinout 1 VDD, 2 DOUT, 3 GND, 4 DIN, like the WS2812B). Seen from the front on the PCB (= top view of the LED) VDD is top left, DOUT bottom left, GND bottom right, DIN top right, numbered counter-clockwise like the KiCad footprint `LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm`. The chamfered corner of the package is not a reliable pin-1 mark (for WS2812B types it marks GND); always orient by the top view in the datasheet of the part you bought, and check the pinout with a multimeter (diode test VDD/GND) before soldering. **Correction 28 Nov 2026:** in the version of 15 Nov 2026 the LED pads were mirrored left/right (VDD ↔ DIN, GND ↔ DOUT swapped); for boards already manufactured from that version see the section "Workaround for boards with a mirrored LED footprint" below; pads 1.5 × 1.0 mm at ±2.45 / ±1.6 mm. Test-fit the LED on the 1:1 printout (page 2: square 5 × 5 mm and circle Ø 5 mm for the light pipe). Important: use the 5 V type SK6812 in the 5×5 mm package (not the MINI 3.5 × 3.5 mm).
4. **1:1 printout** (`platine_1zu1_druck.pdf`, "actual size", measure the 50 mm bar) to test-fit SuperMini, button and display.
5. **Pin order and dimensions of the SuperMini:** pin order as given by the owner (see section 2); row spacing 15.24 mm and pin 1 centred in the grid (2.37 mm from the USB edge) are assumptions. Measure and enter in `platine.py` (`SM_ROW`, `SM_PIN1_FROM_USB`). Clones sometimes differ by tenths of a millimetre.
6. Production data is in `kicad/fertigung/` (see `kicad/README.md`). Status 28 Nov 2026: regenerated with KiCad 7.0.11 (SuperMini, two-layer, D1/R1 flat, SK6812 5050 SMD, LED pads corrected), KiCad DRC 0 violations, 0 unconnected nets, 67 holes (42 component and 25 via holes).

---

### Workaround for boards with a mirrored LED footprint (version of 15 Nov 2026)

The LED pads of these boards are swapped left/right (pad nets seen from the front: top left DIN, top right VDD_LED, bottom left GND, bottom right unconnected). The LED is therefore **not soldered onto the pads** but connected with 3 wires:

1. Stick Kapton tape (about 5 × 5 mm) onto the pad areas under the LED body; the outer pad ends (about 0.7 mm per pad) stay free.
2. Glue the LED in the normal orientation (lens facing forward) onto the tape (same position as intended, fits the light pipe).
3. Connect with enamelled copper wire (0.1–0.2 mm) (view from the front, LED pins by the datasheet top view): LED VDD (top left) → pad end top right (VDD_LED); LED DIN (top right) → pad end top left (LED_DIN); LED GND (bottom right) → pad end bottom left (GND); DOUT stays open. The two upper wires cross (enamelled wire is insulated).

First check the pinout of the LED you bought against the datasheet and test the LED on a breadboard.

---

## 5. Trade-offs

- **Temperature:** the SCD30 sits closer to the module and to the backlight than in the original. Rib + slot + chimney ventilation mitigate this; determine `temperature_offset` after assembly. CO₂ is hardly affected.
- **CS tied to GND:** common for single devices on an SPI bus; a second SPI device is therefore not possible.
- **Two layers** (now implemented) simplify routing and ground considerably and still allow CS on a GPIO if desired later. The PCB stays 44 × 56 mm; the gain is in untangling, ground planes and flat-mounted D1/R1.
- **Pads fully on ground:** the GND pads connect to the ground plane without thermal spokes (otherwise too few spokes would remain between the tight pads). Plan for a bit more heat when soldering the GND pins.

## Files

| File | Content |
|---|---|
| `DESIGN.md`, `ENTWURF.md` | this document (English, German) |
| `layout_kompakt.py` | case concept, collision check, `kompakt_konzept.png` |
| `build_gehaeuse.py`, `gehaeuse/` | **3D case (front, cover, push button as STL)**, collision check with all parts, preview images, [instructions](gehaeuse/README.md) |
| `platine.py` | PCB layout, DRC, `platine_layout.png` |
| `bestueckt.py`, `platine_bestueckt.png` | illustration of the assembled PCB (from the layout data, not a photo) |
| `kicad/` | KiCad project, generator, Gerber ZIP, drill and position files, `platine_1zu1_druck.pdf` |
