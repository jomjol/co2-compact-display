# CO₂-Rundanzeige (Kompakt) – Entwurfsdokumentation

🇩🇪 Deutsch · [🇬🇧 English](DESIGN.md)

Technische Hintergründe zu Konzept, Platine und Gehäuse. Überblick, Stückliste und Inbetriebnahme stehen in der [README](README.de.md); die erste, von Hand verdrahtete Version liegt in [`alt-handverdrahtet/`](alt-handverdrahtet/README.md) und heißt hier „Original“.

Stand: 28.11.2026 (LED-Pads korrigiert, Platinen der Fassung vom 15.11.2026 haben gespiegelte LED-Pads) · Konzept und Platinenentwurf (ESP32-C3 SuperMini, 1N4007 und R1 liegend, SK6812-LED 5050 (SMD), zweilagig), nicht gefertigt, nicht gedruckt.
Displaymaße gemessen; ESP32-, SCD30-, Taster- und LED-Maße sind Datenblatt-/Annahmewerte → vor der Fertigung prüfen.

![Konzept](kompakt_konzept.png)
![Platine](platine_layout.png)
![Bestückte Platine](platine_bestueckt.png)

---

## 1. Ausgangspunkt: erste Version (mechanisch)

| Merkmal | Original (alt-handverdrahtet) |
|---|---|
| Außenmaß | 61,6 × 83,6 × 25,0 mm (B × H × T), Hüllvolumen ≈ 129 cm³ |
| Aufbau | Frontschale + Rückdeckel, Falz, 4× M2 × 10 Senkkopf in Eckdomen |
| Zonen | **oben:** Display (Fahne nach unten) direkt hinter der Front, ESP32-DevKit liegt *hinter* dem Display; **unten:** SCD30, durch eine Trennwand thermisch getrennt, Lüftung vorn und seitlich |
| Halterung | Display in Ringtasche der Front; ESP32 und SCD30 auf Auflagen/Führungen im Deckel; Taster und LED hinter je einer dünnen Haut auf der Front |
| Verdrahtung | frei fliegend mit Litze |
| Größentreiber | **Breite** = ESP32-DevKit 55 mm + USB-Überstand; **Tiefe** = Stiftleisten des DevKits (8,5 mm) + Display; **Höhe** = Display + Fahne + Trennwand + SCD30-Zone übereinander |

Fazit: Das DevKit bestimmt Breite und Tiefe. Display (Ø 38 + Fahne) und SCD30 (35 × 23 × 7) sind die eigentlichen Untergrenzen.

---

## 2. ESP32-Variante: ESP32-C3 SuperMini

Gewählt ist der **ESP32-C3 SuperMini** (22,52 × 18 mm, Klon, Amazon-4er-Pack). Der ursprünglich vorgesehene Seeed XIAO ESP32-C3 ist ersetzt; Layout, Gehäusekonzept und Doku sind auf den SuperMini umgestellt.

**GPIO-Bedarf: 8** (Display SCK, MOSI, DC, RST · I²C 2 · Taster 1 · SK6812 1). CS des Displays liegt fest auf GND.

### Unterschiede zum XIAO

| | XIAO ESP32-C3 | SuperMini |
|---|---|---|
| Anschluss | 14 castellated Pads, SMD flach aufgelötet | **2 × 8 Löcher, 2,54 mm, Reihenabstand 15,24 mm**, Stiftleiste durch die Platine |
| Einbauhöhe über der Platine | 3,5 mm | **7,0 mm** (2,5 mm Stiftleisten-Körper als Abstandshalter + 4,5 mm Modul) |
| Antenne | U.FL-Buchse, externe Antenne | **nur Keramikantenne** (WLAN-Reichweite schwächer, bei −72 dB im Original bereits grenzwertig) |
| nutzbare GPIO | 11 | 13 (2, 8, 9 sind Strapping-Pins und bleiben frei) |

### Pinbelegung (SuperMini, an das Platinenlayout angepasst)

Platinenansicht von hinten, Bauteilseite des Moduls sichtbar, USB-C links. Obere Lochreihe von links nach rechts: **5V, GND, 3V3, G4, G3, G2, G1, G0**; untere Reihe: **G5, G6, G7, G8, G9, G10, G20, G21**. Das entspricht der Angabe „USB oben: rechts 5V·GND·3V3·4·3·2·1·0, links 5·6·7·8·9·10·20·21“.

| Pin am Modul | GPIO | Funktion | Hinweis |
|---|---|---|---|
| G4 | 4 | Display RST | |
| G3 | 3 | Display DC | |
| G1 | 1 | Display SDA (MOSI) | |
| G0 | 0 | Display SCL (SPI-Takt) | |
| – | – | Display CS → **GND** | fest auf der Platine |
| G10 | 10 | Taster (gegen GND, interner Pull-up) | |
| G5 | 5 | SK6812 DIN über R1 330 Ω | |
| G6 | 6 | SCD30 SDA | |
| G7 | 7 | SCD30 SCL | |
| G2, G8, G9, G20, G21 | – | frei | G2/G8/G9 Strapping (G8 = blaue LED, G9 = BOOT-Taster), G20/G21 = UART0 |
| 3V3 | – | Display VCC, SCD30 VDD | |
| 5V | – | LED über D1 (≈ 4,2–4,4 V) | |

**I²C-Pull-ups:** keine externen. Der SCD30 hat interne 45-kΩ-Pull-ups, dazu kommen die internen des ESP; das Original läuft ebenso ohne externe Widerstände (50 kHz, kurze Leitungen).

### ESPHome-Änderungen

Die vollständige, auf der Hardware getestete Konfiguration liegt in [`esphome/co2-compact.yaml`](esphome/co2-compact.yaml) (Zugangsdaten: `esphome/secrets.example.yaml` nach `secrets.yaml` kopieren). Boardname für den SuperMini: `esp32-c3-devkitm-1`.

```yaml
esp32:
  board: esp32-c3-devkitm-1
  variant: esp32c3
  framework:
    type: esp-idf

logger:
  hardware_uart: USB_SERIAL_JTAG   # SuperMini hat nativen USB-Port; GPIO20/21 bleiben frei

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
    # kein cs_pin: CS liegt auf GND
    dc_pin: GPIO3
    reset_pin: GPIO4
    rotation: 180          # Fahne zeigt nach oben
    invert_colors: true    # dieses Modul zeigt nur invertiert die richtigen Farben (ohne: weißes Bild)
    spi_mode: MODE0        # ohne CS-Pin wäre der Standard MODE3; MODE0 ist im Test gelaufen
    data_rate: 10MHz

binary_sensor:
  - platform: gpio
    pin: { number: GPIO10, mode: INPUT_PULLUP, inverted: true }

light:
  - platform: esp32_rmt_led_strip
    pin: GPIO5
```

Flashen: Beim ersten Mal BOOT halten und per USB-C anstecken (GPIO9 = BOOT). Danach per OTA. Der BOOT-Taster des Moduls ist im geschlossenen Gehäuse nicht erreichbar; für die Erstinbetriebnahme das Modul vor dem Einbau flashen.

---

## 3. Kompakt-Gehäuse

| | Original | Kompakt |
|---|---|---|
| Außenmaß (B × H × T) | 61,6 × 83,6 × 25,0 mm | **47,8 × 59,8 × 20,8 mm** |
| Hüllvolumen | 128,7 cm³ | **59,5 cm³ (−54 %)** |
| Frontfläche | 51,5 cm² | 28,6 cm² (−44 %) |
| Verdrahtung | Litze | Trägerplatine 44 × 56 mm, zweilagig, ohne Drahtbrücke |

Kollisionsprüfung (`layout_kompakt.py` und `build_gehaeuse.py`, mit SuperMini auf Stiftleiste, liegendem D1/R1, SMD-LED vorn und Druckknopf): keine Kollisionen, die Außenmaße bleiben gleich. Kleinste Abstände: Display–Ringtasche 0,50 mm (Spiel), LED–Displayfahne 4,0 mm, SCD30–Schraubdom 0,55 mm, Tasterpads–Platinenausschnitt 0,79 mm, Taster–Displayfahne 1,0 mm, Taster–Schraubdom 1,5 mm, D1–Innenwand 1,95 mm, R1–Innenwand 2,15 mm, SuperMini–Deckel 3,4 mm, D1–Deckel 7,3 mm, R1–Deckel 7,7 mm.

### z-Stapel (von vorn)

```
Front 1,2 | Display 3,3 | Lücke 2,6 (Stiftleiste) | Platine 1,6 | SCD30: Stiftleiste 2,5 + 7  (SuperMini: Leiste 2,5 + 4,1, 3,9 mm unter dem Deckel) | Luft 1,0 | Deckel 1,6  = 20,8 mm
```

Display (gemessen): Platine Ø 38, Dicke 3,8 mm (im Stapel wirksam 3,3 mm, Probeaufbau 05.12.2026), Lücke zur Platine 2,6 mm (Platine 5,9 mm hinter der Displayvorderseite), sichtbarer Durchmesser 33,9 mm, Fahne 23 mm breit, ragt 7,5 mm über den Kreis hinaus, Fenster Ø 33,0.

### Aufbau
- **Display** um 180° gedreht (Fahne oben), steckt mit seiner Stiftleiste direkt in der Platine, sitzt zusätzlich in einer Ringtasche der Front (Spiel 1,6 mm im Durchmesser = 0,8 mm je Seite, Fahnenaussparung 24 mm statt 23 mm Fahnenbreite + 1 mm, Ring 1,2 mm breit, 3 mm hoch; loser Abstandshalter unter dem Display, 5 Frontstützen für die Platine) mit 0,5-mm-Schaumstoffband.
- **Taster** 6 × 6 mm THT, **7 mm hoch** (4,3 … 7,1 mm möglich, 8 mm nicht), links oben neben der Fahne. Ein **separat gedruckter Druckknopf** (Ø 5,4) ragt **1 mm über die Front**, läuft in einem Führungsbund hinter der Front (3,0 mm Führung) und drückt innen auf den Stößel; ein Haltebund hinter dem Führungsbund hält ihn.
- **LED** rechts oben (von vorn): **SK6812 5050** (5,0 × 5,0 mm, 1,6 mm hoch, PLCC4, 5-V-Typ) als SMD direkt auf die **Vorderseite** der Platine gelötet (Mitte x = 18,0, y = 24,0 von der Frontmitte), leuchtet nach vorn. Ein dickwandiger **Lichtkanal** (Wand 1,9 mm) in der Front führt bis knapp über die LED; darin sitzt ein **separat gedruckter Lichtleiter** (Ø 3,6, transparent/natur), der bündig mit der Front abschließt. So leuchtet nur der Punkt und nicht die ganze Front. Der Platinenausschnitt entfällt; die LED liegt neben der Displayfahne (4,0 mm Abstand) und unter dem Display-Niveau (1,6 mm, Leiste 2,6 mm). **Ausrichtung beim Bestücken nach der Datenblatt-Draufsicht** (siehe `kicad/LIESMICH.md`), nicht nach der abgeschrägten Gehäuseecke.
- **SuperMini** auf der Rückseite oben, mit Stiftleiste (Kunststoffkörper bleibt als 2,5-mm-Abstandshalter) in die Platine gelötet, Stifte vorn auf ≤ 1 mm gekürzt. USB-C durch die rechte Seitenwand (Blick von vorn), **Mitte 15,6 mm hinter der Front** (beim XIAO 12,9 mm; Wandausschnitt entsprechend anpassen).
- **SCD30** auf der Rückseite unten auf einer **Standard-Stiftleiste 1 × 11 (Kunststoffkörper 2,5 mm als Abstandshalter, wie Display und SuperMini)**, Sensorseite zum Deckel, **Pinreihe an der unteren Längsseite** (weg vom Modul); **Trennsteg** am Deckel + **Frässchlitz** 1,2 mm in der Platine zwischen SuperMini und SCD30.
- **Verschraubung:** 2× M2 × 18 selbstschneidend diagonal (vorn gesehen oben links, unten rechts) in wandseitigen Eckdomen; Platine mit Radius-Ausschnitten R 2,65.
- **Lüftung:** Deckel hinter dem SCD30 + Bodenwand (Zuluft), obere Wand (Abluft).
- **Antenne:** Die Keramikantenne sitzt am Modulende gegenüber dem USB-C (Platinenmitte, vorn gesehen links). Darunter ist die Massefläche ausgespart, davor liegen keine Leiterbahnen. Bei schlechtem WLAN: Antennen-Modifikation des SuperMini (Drahtstück) oder anderes Modul.
- **D1 und R1 liegen** am oberen Platinenrand (Rückseite): D1 1N4007 Raster 7,62 mm (Körper 5,0 mm lang, Ø 2,7, 2,7 mm hoch), R1 330 Ω Raster 10,16 mm (Körper 6,3 mm, Ø 2,3, 2,3 mm hoch). Sie stehen damit rund 3 mm statt 6–7 mm über der Platine; 6,3 / 6,7 mm Luft zum Deckel, 1,95 / 2,15 mm zur oberen Innenwand.

---

## 4. Trägerplatine

Dateien: `platine_layout.png` (Übersicht), `kicad/fertigung/platine_1zu1_druck.pdf` (Kupferseite und Vorderseite 1:1 auf A4 quer, mit Bauteilumrissen und 50-mm-Kontrollmaß, erzeugt von `kicad/make_druck_pdf.py`), `platine.py` (Geometrie, Routing, DRC).

**KiCad-Projekt und Fertigungsdaten:** Ordner [`kicad/`](kicad/LIESMICH.md) – `co2_kompakt.kicad_pcb`, Gerber-ZIP zum Hochladen beim Hersteller, Bohr- und Positionsdaten. KiCad-DRC: 0 Verletzungen, 0 offene Verbindungen.

**Eckdaten:** 44 × 56 mm, FR4 1,6 mm, **zweilagig (B.Cu Rückseite + F.Cu Vorderseite)**, 25 Vias (Ø 0,7 / Bohrung 0,35 mm, 24 davon GND-Verbindung der beiden Masseflächen, 1 Signalvia), keine Drahtbrücke. Leiterbahnen 0,4 mm (Signal), 0,5 mm (3V3/5V/VDD), Mindestabstand 0,32 mm erreicht (Regel 0,25 mm, Fertiger können 0,15 mm). Massefläche auf **beiden** Lagen, durch die THT-Lötaugen und die Vias verbunden. Kein Kupfer in der **Antennen-Sperrfläche** (8 × 12 mm am Modulende, beide Lagen). Keine Leiterbahn mehr zwischen zwei Lochreihen-Löchern, kleinste Bahnbreite 0,4 mm.

**DRC-Ergebnis:** keine Abstandsverletzung, kein Kupfer näher als 0,3 mm am Rand/Schlitz, nichts in der Antennen-Sperrfläche, alle 13 Netze über beide Lagen zusammenhängend (eigene Prüfung in `platine.py` und KiCad-DRC stimmen überein).

### Routing-Prinzip
- **Zwei Lagen:** Die Lagen wechseln die Leitungen fast nur über die durchkontaktierten Lötaugen (THT-Bauteile); ein einziges Signalvia (DIN0) ist nötig. Die übrigen Vias verbinden die Masseflächen.
- **Von Hand (B.Cu):** Display-Bus (RST, DC, MOSI, SCK) als Treppe in vier Etagen zwischen oberer Lochreihe und Displayleiste, kreuzungsfrei; SDA und SCL als Treppe unter dem SCD30; Taster (G10) unter dem Modul nach rechts und hoch.
- **Vom Router (`router.py`, Raster 0,1 mm, beide Lagen):** 3V3 (→ Displayleiste und SCD30), DIN (R1 → LED) und VDD (D1 Kathode → LED) auf **F.Cu**, 5V (→ D1 Anode) auf B.Cu, DIN0 (G5 → R1) auf B.Cu mit einem Via nach F.Cu. Das Ergebnis steht in `routing_auto.py`, `platine.py` prüft es.
- **Masse:** GND-Fläche auf beiden Lagen verbindet GND-Pads (SuperMini, Displayleiste CS/GND, Taster, SCD30 GND/SEL, LED) ohne eigene Leiterbahnen; 24 Stitching-Vias im 8-mm-Raster. Pads sind voll an die Fläche angebunden (keine Thermal-Spokes) – mit etwas höherer Löttemperatur arbeiten.
- **SCD30:** SDA (G6), SCL (G7), GND und 3V3 kommen in der Reihenfolge SDA, SCL, GND, VIN an der Pinreihe an. SEL liegt fest auf GND (I²C-Modus), RDY und PWM bleiben offen, die vier unbeschrifteten Lötaugen sind nur mechanisch.
- **LED-Zweig:** 5V → D1 → VDD (die 1N4007 senkt auf ≈ 4,2–4,4 V, damit 3,3-V-Daten sicher als High erkannt werden; Schwelle der SK6812 bei 0,7 × VDD ≈ 3,0 V), DIN über R1 (330 Ω). DOUT der LED bleibt unbenutzt (Pad ohne Netz).
- **Antenne:** In der Sperrfläche am Modulende liegt auf beiden Lagen weder Kupfer noch eine Leiterbahn noch ein Via.

### Stückliste Platine

| Ref. | Bauteil | Gehäuse | Seite |
|---|---|---|---|
| U1 | ESP32-C3 SuperMini (Klon) + 2 × Stiftleiste 1 × 8, 2,54 mm (Kunststoffkörper dranlassen, lange Stiftenden zur Platine) | THT, Reihenabstand 15,24 mm | hinten |
| J1 | Display GC9A01 (Stiftleiste 1 × 7, 2,54 mm, am Modul) | THT | vorn |
| J2 | SCD30 über Standard-Stiftleiste 1 × 11 (Kunststoffkörper 2,5 mm bleibt als Abstandshalter; mindestens Pins 1–7) | THT | hinten |
| SW1 | Tact-Switch 6 × 6 × 7 mm (4,3 … 7,1 mm; 8 mm passt nicht), Stößel Ø 3,5 mm, plus separat gedruckter Druckknopf | THT | vorn |
| LED1 | SK6812 5050 (5,0 × 5,0 mm, PLCC4, 5-V-Typ) | SMD, Pads 1,5 × 1,0 mm, Raster 3,2 mm | vorn |
| D1 | 1N4007 (DO-41, bedrahtet) | THT, **liegend**, Raster 7,62 mm, Körper 5,0 × Ø 2,7 mm | hinten |
| R1 | 330 Ω, 1/4 W (bedrahtet) | THT, **liegend**, Raster 10,16 mm, Körper 6,3 × Ø 2,3 mm | hinten |

### Bauteilpositionen (Ansicht von vorn, Ursprung linke untere Ecke)

| Bezugspunkt | X | Y |
|---|---|---|
| J1 Pin VCC / Pin RST | 14,38 / 29,62 | 49,50 |
| Display-Mitte | 22,00 | 25,50 |
| SW1 Mitte | 6,50 | 48,00 |
| LED1 Mitte (SK6812 5050, Lichtleiter) | 40,00 | 52,00 |
| D1 Anode / Kathode (liegend, Raster 7,62) | 34,90 / 27,28 | 53,00 |
| R1 Pin 1 / Pin 2 (liegend, Raster 10,16) | 24,00 / 13,84 | 53,00 |
| U1 Mitte | 32,74 | 36,88 |
| U1 Pin 1 (5V, obere Reihe) | 41,63 | 44,50 |
| J2 Pin VIN (Raster 2,54 nach rechts, 11 Lötaugen) | 6,50 | 2,50 |
| Schraubenausschnitte R 2,65 | 1,70 / 42,30 | 54,30 / 1,70 |
| Frässchlitz 1,2 mm | X 2,0 … 30,5 | Y 23,5 … 24,7 |

### Vor der Fertigung prüfen
1. **Pinfolge der Displayleiste.** Laut Rückmeldung des Besitzers am Modul: von vorn mit Fahne oben VCC, GND, SCL, SDA, DC, CS, RST (links → rechts); auf der Kupferseite also gespiegelt RST … VCC. Die Fahne ragt laut Besitzer 7,5 mm über den Kreis hinaus (2,5 mm kürzer als zuvor angenommen), die Stiftreihe liegt 2,5 mm vor dem Fahnenende (angenommen, nachprüfen). Beides bitte am Ausdruck gegenprüfen.
2. **Lage der SCD30-Pinreihe:** an der Längsseite, aus dem Foto geschätzt: Mitte VIN-Lötauge 2,0 mm von der kurzen und 2,0 mm von der langen Modulkante. Nachmessen und in `platine.py` (`SCD_VIN_TO_SHORT_EDGE`, `SCD_ROW_TO_LONG_EDGE`) eintragen, dann `kicad/make_kicad.py` und `kicad/fertigung.sh` erneut ausführen.
3. **SK6812-Footprint** gegen das Datenblatt prüfen (Pinbelegung 1 VDD, 2 DOUT, 3 GND, 4 DIN wie WS2812B). Auf der Platine von vorn gesehen (= Draufsicht auf die LED) liegen VDD oben links, DOUT unten links, GND unten rechts, DIN oben rechts, Nummerierung gegen den Uhrzeigersinn wie im KiCad-Footprint `LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm`. Die abgeschrägte Gehäuseecke ist kein verlässliches Pin-1-Zeichen (bei WS2812B-Typen markiert sie GND); immer nach der Draufsicht im Datenblatt des gekauften Teils ausrichten und die Pinbelegung vor dem Löten mit dem Multimeter (Diodentest VDD/GND) gegenprüfen. **Korrektur 28.11.2026:** In der Fassung vom 15.11.2026 waren die LED-Pads links/rechts gespiegelt (VDD ↔ DIN, GND ↔ DOUT vertauscht); für bereits gefertigte Platinen dieser Fassung siehe Abschnitt „Workaround für Platinen mit gespiegeltem LED-Footprint“ unten; Pads 1,5 × 1,0 mm bei ±2,45 / ±1,6 mm. Im 1:1-Ausdruck (Seite 2: Quadrat 5 × 5 mm und Kreis Ø 5 mm für den Lichtleiter) die LED probelegen. Wichtig: den 5-V-Typ SK6812 im 5×5-mm-Gehäuse verwenden (nicht die MINI 3,5 × 3,5 mm).
4. **1:1-Ausdruck** (`platine_1zu1_druck.pdf`, „tatsächliche Größe“, 50-mm-Balken nachmessen) zum Probelegen von SuperMini, Taster und Display nutzen.
5. **Pinfolge und Maße des SuperMini:** Pinfolge laut Angabe des Besitzers (siehe Abschnitt 2); Reihenabstand 15,24 mm und Pin 1 mittig im Raster (2,37 mm von der USB-Kante) sind Annahmen. Nachmessen und in `platine.py` (`SM_ROW`, `SM_PIN1_FROM_USB`) eintragen. Klone weichen teils um Zehntelmillimeter ab.
6. Fertigungsdaten liegen in `kicad/fertigung/` (siehe `kicad/LIESMICH.md`). Stand 28.11.2026: mit KiCad 7.0.11 neu erzeugt (SuperMini, zweilagig, D1/R1 liegend, SK6812 5050 SMD, LED-Pads korrigiert), KiCad-DRC 0 Verletzungen, 0 offene Verbindungen, 67 Bohrungen (42 Bauteil- und 25 Via-Bohrungen).

---

### Workaround für Platinen mit gespiegeltem LED-Footprint (Fassung vom 15.11.2026)

Die LED-Pads dieser Platinen sind links/rechts vertauscht (Pad-Netze von vorn: oben links DIN, oben rechts VDD_LED, unten links GND, unten rechts unbelegt). Die LED wird daher **nicht auf die Pads gelötet**, sondern mit 3 Drähten angeschlossen:

1. Kaptonband (ca. 5 × 5 mm) auf die Padbereiche unter dem LED-Körper kleben; die äußeren Padenden (ca. 0,7 mm pro Pad) bleiben frei.
2. LED in normaler Ausrichtung (Linse nach vorn) mit Kleber auf das Band setzen (gleiche Lage wie vorgesehen, passt zum Lichtleiter).
3. Mit Kupferlackdraht (0,1–0,2 mm) verbinden (Ansicht von vorn, LED-Pins nach Datenblatt-Draufsicht): LED-VDD (oben links) → Pad-Ende oben rechts (VDD_LED); LED-DIN (oben rechts) → Pad-Ende oben links (LED_DIN); LED-GND (unten rechts) → Pad-Ende unten links (GND); DOUT bleibt offen. Die beiden oberen Drähte kreuzen sich (Lackdraht ist isoliert).

Vorher die Pinbelegung der gekauften LED gegen das Datenblatt prüfen und die LED auf dem Steckbrett testen.

---

## 5. Abwägungen

- **Temperatur:** Der SCD30 sitzt näher am Modul und an der Hintergrundbeleuchtung als im Original. Steg + Schlitz + Kaminlüftung mildern das; `temperature_offset` nach dem Einbau ermitteln. CO₂ ist kaum betroffen.
- **CS fest auf GND:** üblich bei Einzelgeräten am SPI-Bus; ein weiteres SPI-Gerät ist damit nicht möglich.
- **Zweilagig** (jetzt umgesetzt) vereinfacht Routing und Masse deutlich und erlaubt weiterhin CS am GPIO, falls später gewünscht. Die Platine bleibt 44 × 56 mm; der Gewinn liegt bei Entwirrung, Masseflächen und flach liegenden D1/R1.
- **Pads voll an Masse:** Die GND-Lötaugen hängen ohne Thermal-Spokes an der Massefläche (sonst blieben zwischen den engen Pads zu wenige Spokes). Beim Löten der GND-Pins etwas mehr Wärme einplanen.

## Dateien

| Datei | Inhalt |
|---|---|
| `ENTWURF.md` | dieses Dokument |
| `layout_kompakt.py` | Gehäusekonzept, Kollisionsprüfung, `kompakt_konzept.png` |
| `build_gehaeuse.py`, `gehaeuse/` | **3D-Gehäuse (Front, Deckel, Druckknopf als STL)**, Kollisionsprüfung mit allen Bauteilen, Vorschaubilder, [Anleitung](gehaeuse/LIESMICH.md) |
| `platine.py` | Platinenlayout, DRC, `platine_layout.png` |
| `bestueckt.py`, `platine_bestueckt.png` | Illustration der bestückten Platine (aus den Layoutdaten, kein Foto) |
| `kicad/` | KiCad-Projekt, Generator, Gerber-ZIP, Bohr- und Positionsdaten, `platine_1zu1_druck.pdf` |
