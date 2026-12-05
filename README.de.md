# CO₂-Rundanzeige – ESP32-C3 + GC9A01 + SCD30 (Kompakt-Version)

🇩🇪 Deutsch · [🇬🇧 English](README.md)

Selbstbau-CO₂-Monitor mit rundem Display, Taster und Warn-LED auf einer eigenen Trägerplatine in einem kleinen 3D-gedruckten Gehäuse.
Er läuft mit ESPHome und ist in Home Assistant eingebunden.

Stand: 05.12.2026

> **Versionen:** Dies ist die **Hauptversion** (Leiterplatte, ESP32-C3 SuperMini, Gehäuse 47,8 × 59,8 × 20,8 mm).
> Die erste, von Hand verdrahtete Version mit ESP32-DevKit liegt unverändert in [`alt-handverdrahtet/`](alt-handverdrahtet/README.md).

![Konzept](kompakt_konzept.png)

---

## 1. Überblick

Ein ESP32-C3 SuperMini liest einen **SCD30** (CO₂, Temperatur, Luftfeuchte) per I²C aus und zeigt den CO₂-Wert auf einem
**1,28"-Rund-Display (GC9A01, 240×240)** als Rundinstrument mit CO₂-Verlauf an. Die Werte stehen auch in Home Assistant zur Verfügung.
Funktion und Verhalten (Anzeige, Farbstufen, Display „aus“, Frischluft-Kalibrierung, LED-Stufen) entsprechen der ersten Version,
neu ist das [Startverhalten](#startverhalten). Die Parameter stehen in [`alt-handverdrahtet/README.md`](alt-handverdrahtet/README.md#4-software-esphome).

| | Erste Version (alt) | Kompakt (Hauptversion) |
|---|---|---|
| Aufbau | ESP32-DevKit, Litze | Trägerplatine 44 × 56 mm, zweilagig, ohne Drahtbrücke |
| Außenmaß (B × H × T) | 61,6 × 83,6 × 25,0 mm | **47,8 × 59,8 × 20,8 mm** |
| Hüllvolumen | 128,7 cm³ | **59,5 cm³ (−54 %)** |
| LED | WS2812 | SK6812 5050 (SMD auf der Platine) |
| Taster | Haut in der Front | 6 × 6 × 7 mm mit separat gedrucktem Druckknopf |

---

## 2. Stückliste

| Anzahl | Bauteil | Hinweis |
|---|---|---|
| 1 | Trägerplatine „co2_kompakt“ | 44 × 56 mm, zweilagig, Fertigungsdaten in [`kicad/fertigung/`](kicad/fertigung/) |
| 1 | ESP32-C3 SuperMini (Klon) + 2 × Stiftleiste 1 × 8, 2,54 mm | Kunststoffkörper der Leisten bleibt als Abstandshalter |
| 1 | GC9A01-Rund-Display, 1,28", 240×240, SPI | Platine Ø 38 mm, Dicke 3,8 mm, Fahne 23 mm, Stiftleiste 1 × 7 am Modul |
| 1 | SCD30 auf Sensirion-Board + Stiftleiste 1 × 11, 2,54 mm | Kunststoffkörper (2,5 mm) bleibt als Abstandshalter |
| 1 | Tact-Switch 6 × 6 × 7 mm, THT | Stößel Ø 3,5 mm (nachmessen) |
| 1 | SK6812 5050 (5 V, PLCC4) | **nicht** die MINI-Version 3,5 × 3,5 mm |
| 1 | Diode 1N4007 (DO-41) | liegend, versorgt die LED mit ca. 4,2–4,4 V |
| 1 | Widerstand 330 Ω, ¼ W | in der Datenleitung der LED, liegend |
| 2 | Schrauben M2 × 18, selbstschneidend, Senkkopf | Gehäuse, diagonal |
| | Schaumstoffband 0,5 mm | unter das Display |
| 5 | Druckteile (STL) | Front, Deckel, Druckknopf, Lichtleiter, Display-Abstandshalter |

---

## 3. Pinbelegung (ESP32-C3 SuperMini)

| Pin am Modul | GPIO | Funktion |
|---|---|---|
| G0 | 0 | Display SCL (SPI-Takt) |
| G1 | 1 | Display SDA (MOSI) |
| G3 | 3 | Display DC |
| G4 | 4 | Display RST |
| – | – | Display CS fest auf GND |
| G5 | 5 | SK6812 DIN über 330 Ω |
| G6 | 6 | SCD30 SDA |
| G7 | 7 | SCD30 SCL |
| G10 | 10 | Taster gegen GND (interner Pull-up) |
| 3V3 | – | Display VCC, SCD30 VDD |
| 5V | – | LED über D1 |

Frei bleiben G2, G8, G9 (Strapping-Pins) sowie G20/G21 (UART0). Es gibt keinen Schaltplan, die Verbindungen sind direkt im Platinenlayout
definiert (siehe [`kicad/LIESMICH.md`](kicad/LIESMICH.md)).

---

## 4. Software (ESPHome)

Datei: [`esphome/co2-compact.yaml`](esphome/co2-compact.yaml), auf der Hardware getestet.

1. `esphome/secrets.example.yaml` nach `secrets.yaml` kopieren und die Werte eintragen.
2. Kompilieren und flashen. Beim ersten Mal den BOOT-Taster des Moduls halten und per USB-C anstecken (GPIO9 = BOOT), danach per OTA.
   Der BOOT-Taster ist im geschlossenen Gehäuse nicht erreichbar, deshalb das Modul vor dem Einbau flashen.
3. Gerät `co2-compact` in Home Assistant einbinden.

Besonderheiten des SuperMini: nativer USB-Port für das Log (`USB_SERIAL_JTAG`), Display ohne CS-Pin mit `spi_mode: MODE0` und
`invert_colors: true`, I²C mit 50 kHz. Die Details stehen in [`ENTWURF.md`](ENTWURF.md#esphome-änderungen).

### Startverhalten
1. Das Display geht an und zeigt die Bootanzeige.
2. Die LED leuchtet je 1 s rot, grün, blau und weiß; ein Punkt auf dem Display zeigt die Sollfarbe.
3. Die Bootanzeige führt den Status von LED-Test, WLAN und SCD30, bis das WLAN verbunden ist und der SCD30 plausible Werte liefert
   (CO₂ 350–10000 ppm, Temperatur und Luftfeuchte gültig).
4. Das Ergebnis bleibt 3 s stehen, dann folgt die normale Anzeige für 30 s, danach geht das Display aus.

Ein Tastendruck oder eine Frischluft-Kalibrierung beendet die Bootanzeige vorzeitig. Die Parameter `boot_*` stehen unter `substitutions`.
ESPHome startet standardmäßig nach 15 min ohne WLAN oder ohne API-Verbindung neu, dann läuft der Startvorgang erneut ab.

### Home Assistant
Die Dateien in [`homeassistant/`](homeassistant/) sind auf das Gerät `co2-compact` ausgelegt (Entity-IDs `sensor.co2_compact_…`, Aktion
`esphome.co2_compact_graph_laden`):
- [`co2_compact_dashboard.yaml`](homeassistant/co2_compact_dashboard.yaml): Dashboard mit Standardkarten (CO₂-Tacho, Verlauf, LED, Taster, Kalibrierung).
  Einbinden über den Raw-Konfigurationseditor eines neuen Dashboards (Home Assistant ≥ 2024.10).
- [`co2_compact_verlauf.yaml`](homeassistant/co2_compact_verlauf.yaml): Paket, das den CO₂-Verlauf nach jedem Verbinden aus der Historie auf das Display zurückspielt.
  Einrichtung (Package, Zugangstoken `co2_compact_ha_token`) steht im Kopf der Datei.

Die Dateien der ersten Version (Gerät `rundes-display`) liegen unverändert in [`alt-handverdrahtet/homeassistant/`](alt-handverdrahtet/homeassistant/).

---

## 5. Leiterplatte

Ordner: [`kicad/`](kicad/) · Anleitung zur Bestückung: [`kicad/LIESMICH.md`](kicad/LIESMICH.md)

![Platine](platine_layout.png)
![Bestückte Platine](platine_bestueckt.png)

- Zweilagig, 44 × 56 mm, KiCad 7 (öffnet auch in 8/9). KiCad-DRC: 0 Verletzungen, 0 offene Verbindungen.
- Fertigungsdaten (Gerber-ZIP, Bohr- und Positionsdaten, 1:1-Druck als PDF) in `kicad/fertigung/`.
- Die Platine wird aus [`platine.py`](platine.py) erzeugt (`kicad/make_kicad.py`). Es gibt bewusst keinen Schaltplan, die Netze nicht per
  „Platine aus Schaltplan aktualisieren“ abgleichen.
- **Wichtig:** Platinen der Fassung vom 15.11.2026 haben **gespiegelte LED-Pads**. Die aktuelle Fassung (28.11.2026) ist korrigiert.
  Für bereits gefertigte ältere Platinen gibt es einen Drahtbrücken-Workaround in [`ENTWURF.md`](ENTWURF.md#workaround-für-platinen-mit-gespiegeltem-led-footprint-fassung-vom-15112026).
- Die LED beim Bestücken nach der Draufsicht im Datenblatt ausrichten, nicht nach der abgeschrägten Gehäuseecke.

---

## 6. Gehäuse

Ordner: [`gehaeuse/`](gehaeuse/) · Anleitung: [`gehaeuse/LIESMICH.md`](gehaeuse/LIESMICH.md)

![Gehäuse](gehaeuse/vorschau_3d.png)

Fünf Druckteile, ohne Stützen druckbar: `kompakt_front.stl`, `kompakt_rueck.stl`, `kompakt_knopf.stl`, `kompakt_lichtleiter.stl`
(transparent/natur), `kompakt_abstandshalter.stl`. Verschraubt wird mit 2 × M2 × 18, selbstschneidend.

```
pip install manifold3d trimesh numpy shapely matplotlib
python3 layout_kompakt.py    # Maße, Kollisionsprüfung, kompakt_konzept.png
python3 build_gehaeuse.py    # erzeugt die STL-Dateien und prüft alle Bauteile auf Kollisionen
python3 render_gehaeuse.py   # Vorschaubilder
```

---

## 7. Dateien

| Pfad | Inhalt |
|---|---|
| `README.md` | diese Dokumentation |
| `ENTWURF.md` | Konzept, Abwägungen, Pinbelegung im Detail, Workaround für alte Platinen |
| `esphome/` | ESPHome-Konfiguration `co2-compact.yaml`, Vorlage für Zugangsdaten |
| `homeassistant/` | Dashboard und Verlaufs-Paket für das Gerät `co2-compact` |
| `kicad/` | KiCad-Projekt, Generator, Fertigungsdaten |
| `platine.py`, `router.py`, `routing_auto.py`, `bestueckt.py` | Platinenlayout, Routing, Bestückungsbild |
| `layout_kompakt.py`, `build_gehaeuse.py`, `render_gehaeuse.py` | Gehäusekonzept, parametrisches 3D-Modell, Vorschaubilder |
| `gehaeuse/` | druckfertige STL-Dateien und Vorschaubilder |
| `alt-handverdrahtet/` | erste Version (ESP32-DevKit, Litze) mit eigener README, Gehäuse, ESPHome, Home Assistant und Schaltplan |

---

## 8. Stand der Prüfung

- **Getestet:** ESPHome-Konfiguration einschließlich Startverhalten auf dem ESP32-C3 SuperMini.
- **Geprüft (rechnerisch):** Kollisionen aller Bauteile mit Gehäuse, Druckknopf und Lichtleiter (`build_gehaeuse.py`, alle STL wasserdicht);
  KiCad-DRC der Platine.
- **Probeaufbau:** Das gedruckte Gehäuse passt (05.12.2026).
- **Nicht geprüft:** Dauerhaltbarkeit der Federn im Deckel. Die Maße von SCD30, Taster, Stößel und LED sind Datenblatt- bzw. Annahmewerte und
  sollten bei anderen Bauteilen vor dem Druck nachgemessen werden. Das Home-Assistant-Paket lief noch nicht mit dem Kompakt-Gerät.
- **Einschränkungen:** WLAN-Reichweite wegen der reinen Keramikantenne grenzwertig. „Display aus“ bedeutet ein schwarzes Bild mit schwachem
  Restleuchten, weil die Beleuchtung des Moduls fest an VCC hängt.

---

## 9. Lizenz

MIT-Lizenz, siehe [`LICENSE`](LICENSE). Sie gilt für die Software, die Platinen- und Gehäusedaten und die Dokumentation dieses Repositorys.
