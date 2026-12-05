# Gehäuse Kompakt-Variante (3D-Druck)

🇩🇪 Deutsch · [🇬🇧 English](README.md)

Stand: 05.12.2026 · erzeugt mit `../build_gehaeuse.py` (Maße aus `../layout_kompakt.py`). Nach dem ersten Probeaufbau überarbeitet (0,5 mm Spalt Display/Front, Federn), diese Fassung passt im Probeaufbau (05.12.2026).

![Schnitte](vorschau_schnitte.png)
![3D](vorschau_3d.png)

## Teile

| Datei | Teil | Lage auf dem Druckbett | Filament | Stützen |
|---|---|---|---|---|
| `kompakt_front.stl` | Frontschale (Fenster Ø 33, Führungsring 3 mm, 5 Frontstützen, 2 Schraubdome, Führungsbund, Lichtkanal, USB-C-Ausschnitt, Lüftung) | Frontseite unten | **dunkel/undurchsichtig** | nein |
| `kompakt_rueck.stl` | Rückdeckel (Falzlippe, Trennsteg, 1 Anschlagpfosten, 3 schräge Blattfedern, Lüftung, Senkungen) | Außenseite unten | beliebig | nein |
| `kompakt_knopf.stl` | Druckknopf, ragt 1 mm über die Front | Oberseite unten | beliebig | nein (45°-Fase unter dem Haltebund) |
| `kompakt_lichtleiter.stl` | Lichtleiter für die LED, bündig mit der Front | Flansch unten | **transparent/natur** | nein |
| `kompakt_abstandshalter.stl` | Display-Abstandshalter (loses Teil, Bogen mit Griffzunge, 2,5 mm dick) | flach | beliebig | nein |

Außenmaß 47,8 × 59,8 × 20,8 mm. Die STL-Dateien sind bereits in das rechtshändige Druckkoordinatensystem gespiegelt bzw. gedreht (Taster links oben, LED rechts oben, USB-C rechts, jeweils von vorn gesehen).
Empfehlung: 0,2 mm Schichthöhe, PETG oder PLA, 3 Wände.

## Aufbau (z-Stapel von vorn)

```
Front 1,2 | Display 3,3 | Lücke 2,6 | Platine 1,6 | Stiftleiste 2,5 + SuperMini 4,1 / SCD30 7,0 | Luft 1,0 | Deckel 1,6 = 20,8 mm
```

Platine = 5,9 mm hinter der Displayvorderseite (z = 7,1). SuperMini und SCD30 sitzen auf Standard-Stiftleisten (2,5 mm). Die USB-C-Mitte liegt 5,0 mm über der Platinenrückseite (z = 13,7), der Ausschnitt ist darauf zentriert. Das höchste Bauteil ist der SCD30 (Oberkante 9,5 mm über der Platinenrückseite) mit 1,0 mm Luft zum Deckel; über dem SuperMini bleiben 3,9 mm, weil der SCD30 die Tiefe bestimmt.

## Display: Fenster, Ring, Abstandshalter, Frontstützen

- **Fenster Ø 33,0** (sichtbares Display 33,9): der Displayrand liegt 0,45 mm rundum an der Frontinnenseite an.
- **Führungsring** Innen-Ø 39,6 mm (Display Ø 38,0, also 0,8 mm Spiel je Seite) und Aussparung für die Fahne 24,0 mm breit (Fahne 23,0 mm, 0,5 mm je Seite), damit Fertigungs- und Bestückungstoleranzen aufgenommen werden; 3,0 mm hoch (z 1,2 … 4,2), Display-Rückseite liegt bei z = 4,5, der Ring berührt also keine Lötstelle auf der Display-Rückseite.
- **Abstandshalter** (`kompakt_abstandshalter.stl`): Bogen (Radius 16,0 … 18,6, Winkel 200° … 340° = untere Hälfte) mit Griffzunge nach unten, 2,5 mm dick (Lücke 2,6, je 0,05 mm Luft). **Vor dem Einsetzen in die Schale** von unten zwischen Display und Platine schieben, bis der Bogen am unteren Displayrand liegt. Er verhindert, dass das Display bei Druck auf die Scheibe an der Lötfahne nachgibt.
- **Frontstützen** (5 Pfosten Ø 3,0 von der Frontinnenseite bis 0,2 mm vor die Platinenvorderseite; nur Anschlag, im Normalfall drücken die Federn das Display an die Front): oben bei (−3,0 / 26,8), rechts und links an der Wand bei (21,0 / 9,0) und (−21,0 / 10,0), unten links (−21,0 / −24,5, an der Wand) und rechts (19,0 / −19,0). Alle liegen außerhalb von Display, Ring, Taster, Führungsbund, LED, Lichtkanal, Schraubdomen und Abstandshalter (mindestens 0,9 mm Abstand), die vier äußeren verschmelzen mit der Wand.

## Druckknopf (1 mm erhaben)

Der Knopf (Ø 5,2) ragt in der Ruhelage 1,0 mm über die Front (Parameter `PROTRUDE`). Er läuft in einem Loch (Ø 5,9, 0,35 mm Spiel je Seite) durch die Front und einen **Führungsbund** (Ø 7,2) hinter der Front, zusammen 1,9 mm Führungslänge. Hinter dem Bund sitzt der Haltebund (Ø 6,6). Die Bohrung (Ø 4,2) im Knopf nimmt den Stößel auf; ihr Boden liegt 0,5 mm über der Stößelspitze. Gegenüber der ersten Version ist der Knopf deutlich leichtgängiger: Spiel von 0,2 auf 0,35 mm, Führung kürzer, Leerweg von 0,3 auf 0,5 mm (gedruckte Löcher werden etwa 0,1–0,2 mm kleiner). Bei Bedarf `HOLE_D` weiter vergrößern.

- **Montage:** Knopf von innen in die Frontschale stecken, **bevor** die Platine eingesetzt wird.
- **Leerweg** 0,5 mm, Tasterhub ca. 0,25 mm: Der Knopf versinkt beim Drücken ca. 0,75 mm. Er liegt nie vorgespannt auf dem Taster. Der Haltebund bleibt dabei 1,0 mm vor dem Tastergehäuse und schlägt vor dem Schaltpunkt nicht an.
- **Taster-Höhe:** Die Stößelspitze liegt bei `7,1 − BTN_H` mm hinter der Front. Über der Knopfbohrung bleiben mindestens 0,55 mm Material, daher **maximal 7,0 mm** (Taster ab Platinenoberfläche bis Stößelende gemessen, üblich 4,3 … 7 mm). Ein 8-mm-Taster geht nicht. Bei 7 mm (Modell) bleiben 0,6 mm Material über der Bohrung (3 Schichten), die Stößelspitze liegt bei z = 0,1 und der Bohrungsboden bei z = −0,4. Der Knopf passt sich der Tasterhöhe an: nur `BTN_H` ändern, die Bohrungstiefe folgt. Die Toleranz ist ±0,5 mm nach unten (Leerweg) und 0 nach oben (ein höherer Taster drückt den Knopf aus der Ruhelage). Standard im Modell ist 7 mm (an der Grenze); für andere Höhen `BTN_H` in `build_gehaeuse.py` ändern, das Skript meldet unpassende Werte.
- Der Druck beim Drücken geht über den Taster in die Platine. Ein **starrer Anschlagpfosten im Deckel** steht direkt dahinter (0,2 mm Luft zur Platine); um diesen Weg gibt die Platine beim Drücken nach.

## Innenliegende Federn im Deckel (Toleranzausgleich)

Drei Blattfedern stehen unter 45° schräg vom Deckelboden zur Platine: 3,5 mm breit, 0,9 mm dick, ca. 15,6 mm lang. Die Rückseite bleibt geschlossen, 45° drucken ohne Stützen. Kontaktpunkte: (19,5 / 25,2), (19,8 / −12,0), (−19,8 / −12,0).

- **Vorspannung** 0,5 mm: Die Federn drücken Platine und Display an die Frontinnenseite, rechnerisch ca. 0,34 N je Feder in PETG ohne Reibung. Die Spitze gleitet beim Einfedern ca. 0,5 mm auf der Platine, durch die Reibung ist die Kraft beim Zusammenbau eher höher.
- **Material:** PETG empfohlen. PLA kriecht unter Dauerlast und verliert mit der Zeit Federkraft, besonders bei Wärme.
- Die Federn sind in der STL ungespannt und ragen deshalb 0,5 mm in die Platinenebene. Beim Handhaben des offenen Deckels vorsichtig sein, die Schichten liegen schräg zur Feder.
- Anpassen über `SPRING_PRE`, `SPRING_T`, `SPRING_W` in `build_gehaeuse.py`.

## LED-Lichtkanal

Von der Front führt ein Kanal (Bohrung Ø 4,2, Außen-Ø 8,0, Wand 1,9 mm) bis 4,45 mm hinter die Front, knapp über die LED. Im Kanal sitzt der **Lichtleiter** (Ø 3,6, 0,3 mm Spiel je Seite). Sein Flansch (Ø 6,4, 0,8 mm) liegt hinter dem Kanalende, begrenzt die Tiefe (Spitze bündig mit der Front) und lässt 0,25 mm Luft zur LED. Das Licht läuft nur durch den Lichtleiter an die Oberfläche; die Front bleibt dunkel, solange die Schale aus undurchsichtigem Filament besteht.

- **Montage:** Lichtleiter von innen in den Kanal stecken (leichte Presspassung, bei Bedarf einen Tropfen Kleber), dann die Platine einsetzen.
- Bei einem Streifenstück statt der SMD-LED (Bauhöhe 2,6 statt 1,6 mm) `LED_H` auf 2,6 setzen.
- Mit weißem oder transparentem Filament in der Schale leuchtet die Front trotzdem leicht mit. Dann die Schale in Schwarz oder Dunkelgrau drucken.

## Montage

1. Knopf und Lichtleiter von innen in die Frontschale stecken.
2. Platine komplett bestücken (Display mit Fahne oben, SuperMini und SCD30 jeweils auf ihrer Stiftleiste), **Abstandshalter von unten zwischen Display und Platine schieben** und die Einheit in die Schale legen. Das Display sitzt dabei im Führungsring, die Federn im Deckel drücken die Platine nach vorn, bis das Display an der Front anliegt.
3. Deckel aufsetzen (Falzlippe), mit 2 × M2 × 18 selbstschneidend diagonal verschrauben (Senkkopf).
4. USB-C-Kabel durch den Ausschnitt rechts. Der Ausschnitt ist 12,5 × 7 mm (Mitte z = 13,7) und reicht oben bis zum Falz, so passen auch Stecker mit Knickschutz.

## Lüftung

- **SCD30-Zone (unten):** Schlitze im Boden (7), in beiden Seitenwänden (je 4) und im Deckel hinter dem Sensor (7). Der Trennsteg im Deckel und der Frässchlitz in der Platine trennen sie thermisch vom SuperMini.
- **SuperMini-Zone (oben):** 5 Schlitze in der Oberwand als Abluft.
- Der Trennsteg schließt mit 0,3 mm Spalt an die Platine an, die Zonen sind also praktisch getrennt. Eine Kaminströmung von unten nach oben gibt es deshalb nicht; der Sensor wird über Boden, Seiten und Deckel belüftet.

## Prüfungen

`python3 build_gehaeuse.py` prüft alle Bauteile (Display, Stiftleisten, Platine mit Ausschnitten, Taster mit Stößel und Beinen, LED, SuperMini, USB-C-Buchse, D1, R1, SCD30 mit Leiste) gegen Schale, Deckel, Knopf und Lichtleiter: **keine Kollisionen**, alle STL wasserdicht. Kleinste Abstände: Führungsbund – Displayfahne 0,4 mm, Haltebund – Displayfahne 0,7 mm, Lichtkanal – obere Innenwand 0,3 mm, Frontstützen – Bauteile ≥ 0,9 mm, Display – Ring 0,8 mm (Fahne – Aussparung 0,5 mm).

## Vor dem Druck prüfen (Annahmen)

- **Taster-Höhe und Stößel-Ø** (Standard 7 mm / 3,5 mm), Tastergehäuse 3,5 mm hoch.
- **LED:** SK6812 5050 SMD, Oberkante 1,6 mm über der Platine, Mitte x = 18,0 / y = 24,0 (von vorn gesehen).
- **USB-C:** Mitte 5,0 mm über der Platinenrückseite (gemessen); Buchsenbreite und -höhe (8,9 × 3,2) sind Annahmen.
- **Abstandshalter:** Annahme, dass auf der Display-Rückseite im Bereich r > 16 mm (untere Hälfte) keine Bauteile stehen. Sonst `SP_R0`, `SP_R1`, `SP_A0`, `SP_A1` in `build_gehaeuse.py` anpassen.
- **Display:** Lücke 2,6 mm (gemessen). Wirksame Dicke 3,3 mm: gemessen waren 3,8 mm, beim Probeaufbau blieben aber 0,5 mm Spalt zur Front.
- **Platinenecken:** Die Platine hat scharfe Ecken; die Innenecken der Schale haben daher nur R 0,8 (außen R 4).
- Alle Maße aus `../layout_kompakt.py` (Datenblatt-/Annahmewerte, siehe `../ENTWURF.md`). Der erste Druck sollte als Passformtest dienen.

## Anpassen

```
pip install manifold3d trimesh numpy shapely matplotlib
python3 build_gehaeuse.py     # erzeugt die fünf STL-Dateien und prüft Kollisionen
python3 render_gehaeuse.py    # Vorschaubilder
```

Parameter stehen im Block `PARAMETER` von `build_gehaeuse.py`; Bauteil- und Platinenmaße in `layout_kompakt.py`.
