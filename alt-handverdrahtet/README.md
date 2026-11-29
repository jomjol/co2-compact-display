# CO₂-Rundanzeige – Erste Version (ESP32-DevKit, von Hand verdrahtet)

> **Hinweis:** Das ist die erste, frei verdrahtete Version mit ESP32-DevKit (Stand 27.10.2026). Die aktuelle Hauptversion mit Trägerplatine, ESP32-C3 SuperMini und kleinerem Gehäuse steht in der [README im Hauptordner](../README.de.md). Die Home-Assistant-Dateien liegen für beide Versionen gemeinsam in [`../homeassistant/`](homeassistant/).

Dokumentation zu einem Selbstbau-CO₂-Monitor mit rundem Display, Taster und Warn-LED.
Er läuft mit ESPHome und ist in Home Assistant eingebunden. Das Gehäuse ist für den 3D-Druck ausgelegt.

Stand: 27.10.2026

---

## 1. Überblick

Ein ESP32 liest einen **SCD30** (CO₂, Temperatur, Luftfeuchte) per I²C aus und zeigt den CO₂-Wert
auf einem **1,28"-Rund-Display (GC9A01, 240×240)** als Rundinstrument an. Die Werte stehen
zusätzlich in Home Assistant zur Verfügung.

| Funktion | Beschreibung |
|---|---|
| Anzeige | Farbbogen 400–2000 ppm mit Zeigerspitze, in der oberen Hälfte der CO₂-Verlauf (Standard 12 h), darunter Zahlenwert, Temperatur und Luftfeuchte |
| Verlauf | Linienzug mit Zeitraster, gestrichelten Schwellenlinien bei Gelb und Rot, Beschriftung „-12h“ und „jetzt“ |
| Farbstufen | Grün unter 1000 ppm, Gelb 1000–1400 ppm, Rot ab 1400 ppm, Grau ohne Messwert |
| Display „aus“ | Beim Start schwarz. Ein Tastendruck schaltet es für 30 s ein, jeder weitere Druck startet den Timer neu |
| Kalibrierung | Taster 5 s halten (oder Button in Home Assistant): manuelle Frischluft-Kalibrierung des SCD30 mit Countdown im Display |
| LED | WS2812 zeigt den Messwert an (Tabelle unten). Grün bis 1000 ppm nur bei eingeschaltetem Display, ab 1000 ppm dauerhaft. Über 2000 ppm blinkt sie rot (Hysterese 50 ppm) |
| Home Assistant | CO₂, Temperatur, Luftfeuchte, Taster und Warn-LED als Entities |
| Gehäuse | 61,6 × 83,6 × 25 mm, zweiteilig, ohne Stützen druckbar |

---

## 2. Stückliste

| Anzahl | Bauteil | Hinweis |
|---|---|---|
| 1 | ESP32-DevKit (ESP32-WROOM-32) | 30 oder 38 Pins, Maße im Gehäuse als 55 × 28,5 mm angenommen |
| 1 | GC9A01-Rund-Display, 1,28", 240×240, SPI | Platine ca. 40 mm Durchmesser, Anschlussfahne unten |
| 1 | SCD30 auf Sensirion-Board 6251021_v5 | 35 × 23 × 7 mm angenommen, I²C-Adresse 0x61 |
| 1 | Tact-Switch 6×6 mm | Höhe ca. 3,6 mm Gehäuse |
| 1 | WS2812 (5050 oder Breakout mit 1 LED) | |
| 1 | Widerstand 330 Ω | in der Datenleitung der WS2812 |
| 1 | Elko 100 µF | empfohlen, zwischen 5 V und GND nahe der WS2812 |
| 4 | Senkkopfschrauben M2 × 10 mm, selbstschneidend | Gehäuse |
| | Litze, Klebepad oder Heißkleber | Display, Taster und LED fixieren |

---

## 3. Schaltplan und Pinbelegung

![Schaltplan](schaltplan.png)

Die Pin-Reihenfolge des Displays ist im Plan nach der Verdrahtung sortiert, nicht nach der
Beschriftung der Platine.

### Pinbelegung

| Baugruppe | Pin am Bauteil | ESP32 | Bemerkung |
|---|---|---|---|
| **Display GC9A01** | VCC | 3V3 | |
| | GND | GND | |
| | SCL | GPIO18 | SPI-Takt |
| | SDA | GPIO23 | SPI-MOSI |
| | CS | GPIO5 | |
| | DC | GPIO16 | |
| | RST | GPIO17 | |
| **SCD30** | VDD | 3V3 | |
| | GND | GND | |
| | SDA (RX/SDA) | GPIO21 | I²C, 50 kHz wegen Clock-Stretching |
| | SCL (TX/SCL) | GPIO22 | I²C |
| | SEL, RDY, PWM | – | offen lassen |
| **Taster** | Kontakt 1 | GPIO4 | Eingang mit internem Pull-up, invertiert |
| | Kontakt 2 | GND | |
| **WS2812** | DIN | GPIO13 | über 330 Ω |
| | VDD | VIN (5 V) | |
| | GND | GND | |

Alle GPIO-Signale arbeiten mit 3,3 V. Die Masse aller Baugruppen ist gemeinsam.
Die Spannungsversorgung erfolgt über den USB-Anschluss des ESP32 (5 V).

---

## 4. Software (ESPHome)

Datei: [`esphome/rundes-display.yaml`](esphome/rundes-display.yaml)

### Einrichtung
1. `esphome/secrets.example.yaml` nach `secrets.yaml` kopieren und die Werte eintragen
   (`api_key`, `ota_password`, `wifi_ssid`, `wifi_password`, `ap_password`).
2. In ESPHome kompilieren und per USB oder OTA flashen. Die Schrift `gfonts://Roboto` wird beim
   Kompilieren aus dem Internet geladen.
3. In Home Assistant unter *Einstellungen → Geräte & Dienste → ESPHome* das Gerät `rundes-display`
   einbinden (API-Key aus der `secrets.yaml`).

### Wichtige Einstellungen (Block `substitutions`)
| Variable | Standard | Bedeutung |
|---|---|---|
| `co2_min` / `co2_max` | 400 / 2000 | Bereich der Gauge in ppm |
| `co2_gelb` | 1000 | Schwelle für Gelb |
| `co2_rot` | 1400 | Schwelle für Rot und Warn-LED |
| `display_timeout` | 30s | Anzeigedauer nach Tastendruck |
| `led_gut` / `led_ok` / `co2_alarm` | 450 / 800 / 2000 | LED-Schwellen in ppm (zusammen mit `co2_gelb` und `co2_rot`) |
| `graph_dauer_h` | 12 | dargestellter Zeitraum des Verlaufs in Stunden (z. B. `1`, `6`, `24`); im Home-Assistant-Skript `graph_dauer_s` entsprechend anpassen |
| `graph_raster_h` | 3 | Abstand der senkrechten Hilfslinien in Stunden, sollte `graph_dauer_h` teilen |
| `graph_schritt` | berechnet | Abtastschritt = Dauer / Breite (12 h / 108 Punkte = 400 s), nicht von Hand ändern |
| `graph_min` / `graph_max` | 400 / 2000 | Achsenbereich des Verlaufs in ppm |
| `graph_y_grid` | 400 | Abstand der waagerechten Hilfslinien in ppm, Achsenränder sind Vielfache davon |
| `graph_x` / `graph_y` / `graph_w` / `graph_h` | 66 / 62 / 108 / 48 | Lage und Größe der Grafik in Pixeln |
| `frc_haltezeit` | 5s | Haltezeit des Tasters zum Start der Kalibrierung |
| `frc_wartezeit_s` | 180 | Stabilisierungszeit in Sekunden vor der Kalibrierung |
| `frc_referenz` | 420 | Anfangswert des Referenzwerts in ppm (danach über Home Assistant änderbar) |

### LED-Verhalten
| Messwert (ppm) | LED | Sichtbar |
|---|---|---|
| < 450 | grün (hellste grüne Stufe), auf 10 % gedimmt | nur bei eingeschaltetem Display |
| 450–800 | grün, auf 10 % gedimmt | nur bei eingeschaltetem Display |
| 800–1000 | grün mit Gelbanteil, auf 10 % gedimmt | nur bei eingeschaltetem Display |
| 1000–1400 | Gelb, auf 10 % gedimmt | dauerhaft |
| 1400–2000 | Rot/Orange, auf 10 % gedimmt | dauerhaft |
| > 2000 | rotes Blinken | dauerhaft |

Die Farben stehen im Skript `led_aktualisieren`. Die Helligkeiten stehen in `led_hell_dauer`, `led_hell_gut` und `led_hell_gruen`. Bei den beiden dunkelsten grünen Stufen liegt die Ausgabe nur noch bei 1–2 von 255 Helligkeitsstufen, Farbunterschiede sind dort kaum sichtbar. Die LED wendet Gamma 2.8 an, deshalb ergibt `0.40` etwa 10 % des Lichts der früheren Einstellung `0.90`.

### Entities in Home Assistant
`SCD30 CO2`, `SCD30 Temperatur`, `SCD30 Luftfeuchte`, `Display-Taster`, `Warn-LED`,
`CO2 Frischluft-Kalibrierung` (Button), `CO2 Referenzwert` (Zahl), `CO2 Kalibrierstatus` (Text)

### Dashboard (Lovelace)
Datei: [`homeassistant/rundes_display_dashboard.yaml`](homeassistant/rundes_display_dashboard.yaml)

Fertiges Dashboard nur mit Standardkarten (kein HACS): CO₂-Tacho mit Ampelfarben wie am Display, Statusmeldung mit
Lüftungshinweis, Temperatur/Luftfeuchte, 12-h- und 7-Tage-Verlauf, Warn-LED, Taster und Kalibrierung inkl. Referenzwert.
Einbinden: neues Dashboard anlegen → Raw-Konfigurationseditor → Dateiinhalt einfügen (Home Assistant ≥ 2024.10).

### Frischluft-Kalibrierung (FRC)
1. Gerät ins Freie oder an ein weit geöffnetes Fenster bei Durchzug stellen. Nicht anatmen, keine direkte Sonne.
   5–10 Minuten laufen lassen, bis der Wert stabil ist.
2. Taster **5 s gedrückt halten** oder in Home Assistant den Button `CO2 Frischluft-Kalibrierung` drücken.
3. Das Display bleibt an und zeigt unten `Kalibr. m:ss` als Countdown (Standard 3 min).
4. Danach setzt der ESP den SCD30 per *Forced Recalibration* auf den Referenzwert (Standard 420 ppm).
   Das Display zeigt `Kalibr. 420 OK`, der Status in Home Assistant `Kalibriert auf 420 ppm`.

Der Kalibrierwert bleibt im nichtflüchtigen Speicher des SCD30 erhalten, auch nach Neustart oder Neuflashen.
Die automatische Selbstkalibrierung (ASC) ist abgeschaltet (`automatic_self_calibration: false`), weil sie tägliche
Frischluft voraussetzt und die manuelle Kalibrierung mit der Zeit überschreiben würde.
Ein kurzer Tastendruck schaltet weiterhin nur das Display ein. Wer den Taster vor Ablauf der 5 s loslässt, startet keine Kalibrierung.

### Verlauf nach Neustart (Historie aus Home Assistant)
Datei: [`homeassistant/rundes_display_verlauf.yaml`](homeassistant/rundes_display_verlauf.yaml)

ESPHome kann keine Historie aus Home Assistant lesen, und der Puffer der ESPHome-Komponente `graph` lässt sich von außen
nicht befüllen. Deshalb zeichnet die Display-Lambda den Verlauf selbst aus dem Ringpuffer `graph_buf`, und Home Assistant
schiebt die Historie über die ESPHome-Aktion `graph_laden` hinein:

1. Der ESP verbindet sich, der Sensor `sensor.rundes_display_scd30_co2` wird wieder verfügbar.
2. Eine Automation startet das Skript `rundes_display_verlauf_senden`.
3. Das Skript holt die Historie per REST-API (`/api/history/period`), rechnet sie auf `graph_w` Zeitschritte um
   (Wert am Ende jedes Schritts, Lücken als `-1`) und ruft `esphome.rundes_display_graph_laden` auf.
4. Der ESP übernimmt die Werte rechtsbündig, das letzte ist „jetzt“.

Einrichtung: Datei nach `config/packages/` kopieren, Packages in der `configuration.yaml` aktivieren, einen langlebigen
Zugangstoken in der `secrets.yaml` von Home Assistant als `rundes_display_ha_token: "Bearer …"` hinterlegen.
Die Entity-ID und die Konstanten `graph_dauer_s` / `graph_w` im Skript ggf. anpassen. Die Historie reicht so weit zurück,
wie der Recorder Daten aufbewahrt (Standard 10 Tage).

### Hinweise
- Bei Eigenerwärmung zeigt der SCD30 die Temperatur etwas zu hoch an. Dagegen hilft `temperature_offset`
  im Sensorblock (auskommentiert vorhanden).
- Nach dem Start bleibt das Display schwarz, bis der Taster gedrückt wird.
- **Verlauf:** Die Daten liegen in einem eigenen Ringpuffer im RAM des ESP32 (`graph_buf`, `graph_w` Werte).
  Alle `graph_schritt` (bei 12 h und 108 Punkten 400 s, also etwa alle 6,7 Minuten) schiebt ein Intervall den aktuellen
  CO₂-Wert hinein. Nach einem Neustart ist der Puffer zunächst leer und wird von Home Assistant mit der Historie
  gefüllt (siehe „Verlauf nach Neustart“). Ohne Home Assistant beginnt der Verlauf neu.
  Ein längerer Zeitraum glättet stärker, ein kürzerer zeigt mehr Details. Bei einer geänderten Breite
  `graph_w` die Position `graph_x` so anpassen, dass die Grafik innerhalb des Rings bleibt (nutzbarer Radius ca. 84 px).
- Der SCD30 liefert alle 15 s einen Wert. Bis dahin zeigt das Display „---“.
- Die Display-Lambda ist auf `invert_colors: true` ausgelegt. Bei falschen Farben auf `false` setzen.

---

## 5. Gehäuse

Ordner: [`gehaeuse/`](gehaeuse/)

![Ansichten](gehaeuse/vorschau_ansichten.png)
![Querschnitte](gehaeuse/vorschau_schnitt.png)

### Aufbau
- **Frontschale:** Display hinter einem Fenster von 33,2 mm (oben), Lüftungsschlitze für den SCD30 (unten),
  Taster und LED hinter je einer dünnen Haut auf der Front. Eine Trennwand entkoppelt den SCD30 thermisch
  vom ESP32. Vier Schraubdome für den Deckel.
- **Rückdeckel:** Falzverbindung mit 4 Senkkopfschrauben M2 × 10. Auflagen und Führungen für den
  ESP32 (Stiftleisten zeigen zum Deckel) und den SCD30.
- **USB:** Ausschnitt in der rechten Seitenwand.

### Maße und Annahmen (vor dem Druck nachmessen)
| Teil | Annahme |
|---|---|
| Außenmaß | 61,6 × 83,6 × 25,0 mm (B × H × T) |
| Display | Ø 40 mm, 5 mm dick, Fahne 21 × 10 mm |
| ESP32 | 55 × 28,5 mm, Stiftleisten 8,5 mm unter der Platine (ohne Leisten: `ESP_UNDER = 2.5`, ca. 6 mm flacher) |
| SCD30 | 35 × 23 × 7 mm |
| Taster | 6 × 6 mm, 3,6 mm hoch, Haut 0,8 mm |
| LED | 5 × 5 mm, Haut 0,6 mm (bei dunklem Filament ggf. 0,4 mm) |

### Montage
1. Display mit Klebepad oder Heißkleber in die Tasche der Frontschale setzen.
2. Taster und LED in die Halter setzen und mit Heißkleber sichern.
3. ESP32 (Stiftleisten zum Deckel) und SCD30 (Sensorseite zur Front) auf die Auflagen des Deckels legen.
4. Verdrahten nach Abschnitt 3. Kabel durch die Aussparungen der Trennwand führen.
5. Deckel einsetzen und mit 4× M2 × 10 verschrauben.

### Druck
- Frontschale mit der Frontseite auf dem Druckbett, Rückdeckel mit der Außenseite auf dem Bett.
  Die STL-Dateien sind bereits so ausgerichtet.
- 0,2 mm Schichthöhe, PETG oder PLA, keine Stützen.

### Anpassen
`gehaeuse/build_case.py` enthält den Parameterblock. Nach jeder Änderung meldet das Skript Kollisionen
zwischen Bauteilen und Gehäuse (`OK` / `KOLLISION`).

```
pip install manifold3d trimesh numpy matplotlib
python3 build_case.py        # erzeugt gehaeuse_front.stl und gehaeuse_rueck.stl
python3 render_preview.py    # optional: Vorschaubilder
```

---

## 6. Dateien

| Pfad | Inhalt |
|---|---|
| `README.md` | diese Dokumentation |
| `schaltplan.png` | Verdrahtungsplan mit Pinbelegung |
| `esphome/rundes-display.yaml` | ESPHome-Konfiguration |
| `esphome/secrets.example.yaml` | Vorlage für Zugangsdaten |
| `homeassistant/rundes_display_verlauf.yaml` | HA-Paket: Historie nach dem Verbinden auf das Display zurückspielen |
| `gehaeuse/gehaeuse_front.stl` | Frontschale, druckfertig |
| `gehaeuse/gehaeuse_rueck.stl` | Rückdeckel, druckfertig |
| `gehaeuse/build_case.py` | parametrisches Modell mit Kollisionsprüfung |
| `gehaeuse/render_preview.py` | Vorschaubilder und Querschnitte |
| `gehaeuse/vorschau_*.png` | erzeugte Vorschaubilder |
| `tools/draw_schematic.py` | erzeugt `schaltplan.png` |

---

## 7. Stand der Prüfung und bekannte Einschränkungen

**Geprüft**
- ESPHome-Konfiguration inklusive Verlaufsgrafik: `esphome config` (Version 2026.10.0) meldet „Configuration is valid“.
  Dabei wurde die Schrift lokal ersetzt, weil der Download von Google Fonts in der Prüfumgebung gesperrt war.
- Gehäuse: Kollisionsprüfung aller Bauteile (Display, ESP32 mit Stiftleisten, SCD30, Taster, LED, USB-Stecker)
  ist in Ordnung, beide STL-Dateien sind wasserdicht.

- Home-Assistant-Paket: Die Jinja-Umrechnung der Historie wurde offline mit simulierten Daten getestet
  (Anfangswert vor dem Fenster, mehrere Punkte pro Schritt, Lücke, leere Historie). Das Paket selbst lief noch nicht in Home Assistant.

**Nicht geprüft**
- Die YAML wurde nicht kompiliert und nicht auf der Hardware getestet (Kompilieren war in der Prüfumgebung nicht möglich).
  Im Betrieb wurde bisher eine frühere Version mit Home-Assistant-Wert getestet.
- Das Gehäuse wurde nicht gedruckt. Die Maße von Display, ESP32 und SCD30 sind Annahmen.

**Einschränkungen**
- **Display „aus“:** Der ESPHome-Treiber `mipi_spi` bietet keine Sleep-Funktion, und die Hintergrundbeleuchtung des
  Moduls hängt fest an VCC. „Aus“ bedeutet deshalb ein schwarzes Bild, ein schwaches Restleuchten bleibt sichtbar.
  Echtes Abschalten erfordert einen Eingriff in die Beleuchtungsversorgung auf dem Modul.
- **WLAN:** Im Test lag das Signal bei ca. −72 dB, das ist grenzwertig.
- **Standfestigkeit:** Das Gehäuse hat keinen Standfuß und steht auf der Unterkante. Ein Fuß oder eine
  Wandhalterung ist nicht enthalten.

---

## 8. Entwicklungsverlauf

1. Arduino-Beispiel für das GC9A01-Display (Rundinstrument mit Nadel).
2. Umstellung auf ESPHome und Home Assistant. Fehlersuche „no state“: Der Wert kam nicht von Home Assistant an.
3. Wechsel auf den lokal angeschlossenen SCD30, damit die Anzeige ohne Home Assistant funktioniert.
4. Display per Taster einschalten und WS2812-Warn-LED im roten Bereich.
5. Konstruktion des 3D-gedruckten Gehäuses.
6. Verlaufsgrafik (parametrierbarer Zeitraum) in der oberen Displayhälfte, die Nadel wurde durch eine Zeigerspitze am Ring ersetzt.
7. Verlauf in eigenem Ringpuffer statt ESPHome-Komponente `graph`, Home Assistant füllt ihn nach jedem Verbinden mit der Historie.
