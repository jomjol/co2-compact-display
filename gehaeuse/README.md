# Compact Case (3D printing)

[🇩🇪 Deutsch](LIESMICH.md) · 🇬🇧 English

Status: 5 Dec 2026 · generated with `../build_gehaeuse.py` (dimensions from `../layout_kompakt.py`). Revised after the first fit test (0.5 mm gap between display and front, springs); this revision fits in the test assembly (5 Dec 2026).

![Sections](vorschau_schnitte.png)
![3D](vorschau_3d.png)

## Parts

| File | Part | Orientation on the print bed | Filament | Supports |
|---|---|---|---|---|
| `kompakt_front.stl` | Front shell (window Ø 33, guide ring 3 mm, 5 front supports, 2 screw bosses, guide collar, light channel, USB-C cut-out, ventilation) | front side down | **dark/opaque** | no |
| `kompakt_rueck.stl` | Back cover (rebate lip, partition rib, 1 stop post, 3 angled leaf springs, ventilation, countersinks) | outer side down | any | no |
| `kompakt_knopf.stl` | Push button, protrudes 1 mm above the front | top side down | any | no (45° chamfer under the retaining collar) |
| `kompakt_lichtleiter.stl` | Light pipe for the LED, flush with the front | flange down | **transparent/natural** | no |
| `kompakt_abstandshalter.stl` | Display spacer (loose part, arc with a grip tab, 2.5 mm thick) | flat | any | no |

Outer size 47.8 × 59.8 × 20.8 mm. The STL files are already mirrored/rotated into the right-handed print coordinate system (button top left, LED top right, USB-C on the right, each seen from the front).
Recommendation: 0.2 mm layer height, PETG or PLA, 3 walls.

## Layout (z stack from the front)

```
Front 1.2 | Display 3.3 | Gap 2.6 | PCB 1.6 | Header 2.5 + SuperMini 4.1 / SCD30 7.0 | Air 1.0 | Cover 1.6 = 20.8 mm
```

PCB = 5.9 mm behind the display front (z = 7.1). SuperMini and SCD30 sit on standard pin headers (2.5 mm). The USB-C centre is 5.0 mm above the back of the PCB (z = 13.7); the cut-out is centred on it. The tallest part is the SCD30 (top edge 9.5 mm above the back of the PCB) with 1.0 mm of air to the cover; 3.9 mm remain above the SuperMini because the SCD30 sets the depth.

## Display: window, ring, spacer, front supports

- **Window Ø 33.0** (visible display 33.9): the display edge rests 0.45 mm all around on the inside of the front.
- **Guide ring** inner Ø 39.6 mm (display Ø 38.0, i.e. 0.8 mm play per side) and tab cut-out 24.0 mm wide (tab 23.0 mm, 0.5 mm per side) to absorb manufacturing and assembly tolerances; 3.0 mm high (z 1.2 … 4.2), the display back is at z = 4.5, so the ring touches no solder joint on the back of the display.
- **Spacer** (`kompakt_abstandshalter.stl`): arc (radius 16.0 … 18.6, angle 200° … 340° = lower half) with a grip tab pointing down, 2.5 mm thick (gap 2.6, 0.05 mm of air on each side). **Before inserting into the shell**, slide it in from below between display and PCB until the arc rests on the lower edge of the display. It keeps the display from giving way at the solder tab when the glass is pressed.
- **Front supports** (5 posts Ø 3.0 from the inside of the front up to 0.2 mm before the front of the PCB; end stop only, normally the springs press the display against the front): top at (−3.0 / 26.8), right and left at the wall at (21.0 / 9.0) and (−21.0 / 10.0), bottom left (−21.0 / −24.5, at the wall) and right (19.0 / −19.0). All lie outside the display, ring, button, guide collar, LED, light channel, screw bosses and spacer (at least 0.9 mm clearance); the four outer ones merge with the wall.

## Push button (1 mm raised)

The button (Ø 5.2) protrudes 1.0 mm above the front at rest (parameter `PROTRUDE`). It runs in a hole (Ø 5.9, 0.35 mm play per side) through the front and a **guide collar** (Ø 7.2) behind the front, giving 1.9 mm of guide length together. The retaining collar (Ø 6.6) sits behind the collar. The bore (Ø 4.2) in the button takes the plunger; its bottom is 0.5 mm above the plunger tip. Compared with the first version the button moves much more freely: play increased from 0.2 to 0.35 mm, shorter guide, free travel from 0.3 to 0.5 mm (printed holes come out about 0.1–0.2 mm smaller). If needed, increase `HOLE_D` further.

- **Assembly:** insert the button into the front shell from the inside **before** the PCB is fitted.
- **Free travel** 0.5 mm, switch travel about 0.25 mm: the button sinks about 0.75 mm when pressed. It never rests preloaded on the switch. The retaining collar stays 1.0 mm in front of the switch body and does not hit before the switching point.
- **Switch height:** the plunger tip is `7.1 − BTN_H` mm behind the front. At least 0.55 mm of material remains above the button bore, hence a **maximum of 7.0 mm** (switch measured from the PCB surface to the plunger end, usually 4.3 … 7 mm). An 8 mm switch does not work. At 7 mm (model) 0.6 mm of material remains above the bore (3 layers), the plunger tip is at z = 0.1 and the bore bottom at z = −0.4. The button adapts to the switch height: only change `BTN_H`, the bore depth follows. The tolerance is ±0.5 mm downwards (free travel) and 0 upwards (a taller switch pushes the button out of its rest position). The default in the model is 7 mm (at the limit); for other heights change `BTN_H` in `build_gehaeuse.py`, the script reports unsuitable values.
- The pressure on the button goes through the switch into the PCB. A **rigid stop post in the cover** stands directly behind it (0.2 mm of air to the PCB); the PCB gives way by that amount when the button is pressed.

## Hidden springs in the cover (tolerance compensation)

Three leaf springs rise at 45° from the cover floor to the PCB: 3.5 mm wide, 0.9 mm thick, about 15.6 mm long. The back stays closed, and 45° prints without supports. Contact points: (19.5 / 25.2), (19.8 / −12.0), (−19.8 / −12.0).

- **Preload** 0.5 mm: the springs press PCB and display against the inside of the front, calculated about 0.34 N per spring in PETG without friction. The tip slides about 0.5 mm on the PCB while compressing, so friction makes the force during assembly somewhat higher.
- **Material:** PETG recommended. PLA creeps under constant load and loses spring force over time, especially when warm.
- In the STL the springs are relaxed and therefore reach 0.5 mm into the PCB plane. Handle the open cover with care, the layers run at an angle to the spring.
- Adjust with `SPRING_PRE`, `SPRING_T`, `SPRING_W` in `build_gehaeuse.py`.

## LED light channel

A channel (bore Ø 4.2, outer Ø 8.0, wall 1.9 mm) leads from the front to 4.45 mm behind the front, just above the LED. The **light pipe** (Ø 3.6, 0.3 mm play per side) sits in the channel. Its flange (Ø 6.4, 0.8 mm) lies behind the end of the channel, limits the depth (tip flush with the front) and leaves 0.25 mm of air to the LED. The light reaches the surface only through the light pipe; the front stays dark as long as the shell is printed in opaque filament.

- **Assembly:** insert the light pipe into the channel from the inside (light press fit, a drop of glue if needed), then fit the PCB.
- For a strip piece instead of the SMD LED (height 2.6 instead of 1.6 mm) set `LED_H` to 2.6.
- With white or transparent filament in the shell the front still glows slightly. In that case print the shell in black or dark grey.

## Assembly

1. Insert the button and the light pipe into the front shell from the inside.
2. Fully populate the PCB (display with the tab at the top, SuperMini and SCD30 each on their pin header), **slide the spacer in from below between display and PCB** and place the unit in the shell. The display sits in the guide ring, the springs in the cover push the PCB forward until the display rests against the front.
3. Put on the cover (rebate lip) and screw it diagonally with 2 × M2 × 18 self-tapping screws (countersunk).
4. Route the USB-C cable through the cut-out on the right. The cut-out is 12.5 × 7 mm (centre z = 13.7) and reaches up to the rebate, so plugs with strain relief fit as well.

## Ventilation

- **SCD30 zone (bottom):** slots in the bottom (7), in both side walls (4 each) and in the cover behind the sensor (7). The partition rib in the cover and the milled slot in the PCB separate it thermally from the SuperMini.
- **SuperMini zone (top):** 5 slots in the top wall as exhaust.
- The rib meets the PCB with a 0.3 mm gap, so the zones are practically separate. There is therefore no chimney flow from bottom to top; the sensor is ventilated through the bottom, sides and cover.

## Checks

`python3 build_gehaeuse.py` checks all parts (display, pin headers, PCB with cut-outs, switch with plunger and legs, LED, SuperMini, USB-C receptacle, D1, R1, SCD30 with header) against shell, cover, button and light pipe: **no collisions**, all STL files watertight. Smallest clearances: guide collar – display tab 0.4 mm, retaining collar – display tab 0.7 mm, light channel – upper inner wall 0.3 mm, front supports – parts ≥ 0.9 mm, display – ring 0.8 mm (tab – cut-out 0.5 mm).

## Check before printing (assumptions)

- **Switch height and plunger Ø** (default 7 mm / 3.5 mm), switch body 3.5 mm high.
- **LED:** SK6812 5050 SMD, top edge 1.6 mm above the PCB, centre x = 18.0 / y = 24.0 (seen from the front).
- **USB-C:** centre 5.0 mm above the back of the PCB (measured); receptacle width and height (8.9 × 3.2) are assumptions.
- **Spacer:** assumes that no parts stand on the back of the display in the area r > 16 mm (lower half). Otherwise adjust `SP_R0`, `SP_R1`, `SP_A0`, `SP_A1` in `build_gehaeuse.py`.
- **Display:** gap 2.6 mm (measured). Effective thickness 3.3 mm: 3.8 mm was measured, but the first fit test left a 0.5 mm gap to the front.
- **PCB corners:** the PCB has sharp corners; the inner corners of the shell therefore have only R 0.8 (outside R 4).
- All dimensions come from `../layout_kompakt.py` (datasheet or assumed values, see `../DESIGN.md`). The first print should serve as a fit test.

## Customising

```
pip install manifold3d trimesh numpy shapely matplotlib
python3 build_gehaeuse.py     # generates the five STL files and checks collisions
python3 render_gehaeuse.py    # preview images
```

Parameters are in the `PARAMETER` block of `build_gehaeuse.py`; part and PCB dimensions in `layout_kompakt.py`.
