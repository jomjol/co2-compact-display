# KiCad-Projekt Trägerplatine (Kompakt-Variante)

🇩🇪 Deutsch · [🇬🇧 English](README.md)

| Datei | Inhalt |
|---|---|
| `co2_kompakt.kicad_pcb` | Platine (KiCad 7, öffnet in 8/9) |
| `co2_kompakt.kicad_pro`, `.kicad_dru` | Projekt, Designregeln (keine Sonderregeln) |
| `co2_kompakt.pretty/`, `fp-lib-table` | Projekt-Footprintbibliothek |
| `make_kicad.py` | erzeugt die Platine aus `../platine.py` (Geometrie und Leiterbahnen) |
| `fertigung.sh` | erzeugt Gerber, Bohrdaten, Positionsdatei, Vorschau, ZIP |
| `fertigung/co2_kompakt_gerber.zip` | **Upload beim Leiterplattenhersteller** |
| `fertigung/platine_1zu1_druck.pdf` | **Probedruck 1:1** (A4 quer, 2 Seiten) zum Probelegen von SuperMini, SCD30, Display, Taster, D1/R1 und LED; erzeugt von `make_druck_pdf.py` |
| `fertigung/bestueckung_positionen.csv` | Bauteilpositionen (Ursprung linke untere Ecke, von vorn) |
| `drc_report.txt` | KiCad-DRC: 0 Verletzungen, 0 offene Verbindungen |

## Eckdaten

- 44,0 × 56,0 mm, FR4 1,6 mm, Kontur mit zwei Radius-Ausschnitten R 2,65 (Schrauben), Frässchlitz 1,2 mm; **kein LED-Ausschnitt** (SK6812 5050 als SMD auf der Vorderseite)
- **Zweilagig:** Leiterbahnen auf B.Cu und F.Cu, GND-Fläche auf beiden Lagen, Antennen-Sperrfläche (kein Kupfer, keine Bahn, kein Via) auf beiden Lagen
- 67 Bohrungen (durchkontaktiert): 40 × Ø 1,0 mm, 2 × Ø 0,9 mm (R1), 25 × Via Ø 0,35 mm (Pad 0,7 mm)
- Leiterbahn 0,4 mm / 0,5 mm; Abstand min. 0,32 mm (Regel 0,25 mm) → jeder Standardfertiger; Ätzen zu Hause ist mit Durchkontaktierungen nicht mehr sinnvoll

## Bestellen (z. B. JLCPCB, PCBWay, Aisler)

ZIP hochladen, Standardoptionen: **2 Lagen**, 1,6 mm, HASL (die Platine ist zweilagig geroutet, einlagig geht nicht).

Hinweis an den Hersteller ggf.: „Internal slot 1.2 mm is intended.“

## Bestückung (von Hand)

| Ref. | Bauteil | Seite |
|---|---|---|
| U1 | ESP32-C3 SuperMini auf 2 × Stiftleiste 1 × 8: Leisten mit Kunststoffkörper in das Modul löten (Pins zeigen von der Bauteilseite weg), Modul von hinten durch die Platine stecken, vorn verlöten und auf ≤ 1 mm kürzen. USB-C zeigt zum Platinenrand | unten |
| D1 | 1N4007 (DO-41) **liegend**, Raster 7,62 mm: Drähte rechtwinklig biegen und von hinten einstecken. Kathodenring (silberner Streifen) zeigt von hinten gesehen **nach rechts**, zum Pad VDD | unten |
| R1 | 330 Ω bedrahtet **liegend**, Raster 10,16 mm, von hinten einstecken, Orientierung egal | unten |
| J2 | SCD30 über Standard-Stiftleiste 1 × 11 an der Längsseite (VIN = rechtes Lötauge von hinten), Kunststoffkörper (2,5 mm) bleibt als Abstandshalter, Stiftenden vorn auf ≤ 1 mm kürzen | unten |
| SW1 | Taster 6 × 6 × 7 mm mit Stößel Ø 3,5 mm (Druckknopf siehe `../gehaeuse/LIESMICH.md`) | oben |
| LED1 | SK6812 5050 mit Lötpaste/Heißluft oder Kolben auf die **Vorderseite** löten; Ausrichtung nach der Draufsicht im Datenblatt (von vorn: VDD oben links, DOUT unten links, GND unten rechts, DIN oben rechts); die abgeschrägte Gehäuseecke markiert bei WS2812B-Typen GND, nicht VDD; Linse nach vorn | oben |
| J1 | Display GC9A01 mit seiner Stiftleiste, **Fahne nach oben** | oben |

Reihenfolge: LED1 (SMD, vorn) → D1, R1 → U1 → J2 → SW1 → J1 zuletzt (das Display ist am empfindlichsten). Alle GND-Pads sind ohne Thermal-Spokes an die Massefläche angebunden – etwas höhere Löttemperatur. Unter dem SuperMini liegen Leiterbahnen und Massefläche unter Lötstopplack; der Kunststoffkörper der Stiftleiste hält das Modul 2,5 mm darüber.

## Wichtig

- **Siebdruck-Text geändert (29.11.2026):** Die URL auf der Vorderseite lautet jetzt `github.com/jomjol/co2-compact-display`. `make_kicad.py` und `co2_kompakt.kicad_pcb` sind angepasst, aber Gerber-ZIP, SVG-Vorschauen und 1:1-PDF zeigen noch den alten Text. Vor der Bestellung mit KiCad 7 oder neuer neu erzeugen (`python3 make_kicad.py && ./fertigung.sh`) und den DRC erneut prüfen.
- **Es gibt keinen Schaltplan.** Platine nicht mit „Platine aus Schaltplan aktualisieren“ (F8) abgleichen – das würde die Netze löschen. Änderungen entweder direkt im PCB-Editor oder in `../platine.py` und neu erzeugen:
  ```
  python3 make_kicad.py && ./fertigung.sh
  ```
- **Vor der Bestellung prüfen:** Pinfolge der Displayleiste (auf der Platine von vorn, Fahne oben: VCC GND SCL SDA DC CS RST, Beschriftung auf der Platine), Fahnenlänge 7,5 mm über den Kreis, Maße des SuperMini (Reihenabstand 15,24 mm, Pin 1 2,37 mm von der USB-Kante), Lage der SCD30-Pinreihe (VIN-Lötauge 2,0 mm von kurzer und langer Kante angenommen – nachmessen), Pinbelegung und Pads der SK6812 5050 (Datenblatt). Siehe `../ENTWURF.md`.
- Die Positionsdatei ist für Handbestückung gedacht. Für eine Bestückung durch den Hersteller müssen Drehwinkel der Unterseite an dessen Konvention angepasst werden.
