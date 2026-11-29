#!/usr/bin/env python3
"""
Erzeugt aus der KiCad-Platine ein PDF zum Ausdrucken im Massstab 1:1 (Probelegen der Bauteile auf Papier).

  python3 make_druck_pdf.py     ->  fertigung/platine_1zu1_druck.pdf   (2 Seiten, A4 quer)

Seite 1: Kupferseite, Ansicht von HINTEN (gespiegelt) mit Umrissen von SuperMini (22,52 x 18), Stiftleisten, SCD30 (35 x 23) und liegendem D1 / R1
Seite 2: Vorderseite, Ansicht von VORN mit Umrissen von Display (Ø38 + Fahne), Taster (6 x 6) und LED SK6812 5050 (5 x 5, Lichtleiter Ø5)
Beide Seiten tragen ein 50-mm-Kontrollmass. Die Massefläche ist weggelassen (spart Toner, Umrisse bleiben sichtbar).
Benoetigt: KiCad 7 (pcbnew, kicad-cli), shapely, pypdf.
"""
import os
import subprocess
import sys
import tempfile

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import platine as G  # noqa: E402

X0, Y0 = 100.0, 100.0
mm = pcbnew.FromMM
SRC = os.path.join(HERE, 'co2_kompakt.kicad_pcb')
OUT = os.path.join(HERE, 'fertigung', 'platine_1zu1_druck.pdf')


def P(xb, yb):
    return pcbnew.VECTOR2I(mm(X0 - xb), mm(Y0 - yb))


board = pcbnew.LoadBoard(SRC)
for z in list(board.Zones()):
    board.Remove(z)          # Massefläche für den Probedruck entfernen

L_BACK, L_FRONT = pcbnew.Dwgs_User, pcbnew.Cmts_User


def line(layer, a, b, w=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(a)
    s.SetEnd(b)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def rect(layer, x0, y0, x1, y1, w=0.15):
    pts = [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]
    for i in range(4):
        line(layer, pts[i], pts[(i + 1) % 4], w)


def circle(layer, c, r, w=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(P(*c))
    s.SetEnd(P(c[0] + r, c[1]))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def text(layer, t, pos, size=1.2, mirrored=False):
    x = pcbnew.PCB_TEXT(board)
    x.SetText(t)
    x.SetPosition(P(*pos))
    x.SetLayer(layer)
    x.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    x.SetTextThickness(mm(size * 0.15))
    x.SetMirrored(mirrored)
    board.Add(x)


def scale_bar(layer, mirrored):
    """50-mm-Kontrollmass unter der Platine (Koordinaten 'von hinten'; x = -25 .. +25)."""
    y = -G.PCB_H / 2 - 7.0
    line(layer, P(-25, y), P(25, y), 0.25)
    for xx in (-25, 25):
        line(layer, P(xx, y - 1.5), P(xx, y + 1.5), 0.25)
    for k in range(1, 5):                      # Teilstriche alle 10 mm
        xx = -25 + 10 * k
        line(layer, P(xx, y - 0.8), P(xx, y + 0.8), 0.15)
    text(layer, '50 mm  -  Ausdruck muss 100 % / tatsaechliche Groesse sein', (0, y - 4.0), 1.2, mirrored)


# ---------------- Seite 1: Rueckseite (Layer Dwgs.User, wird gespiegelt geplottet -> Text vorher spiegeln)
b = G.MOD_BODY.bounds
rect(L_BACK, b[0], b[1], b[2], b[3])
# Stiftleisten-Kunststoffkoerper (2 Reihen)
for yr in (G.X_TOP_Y, G.X_BOT_Y):
    rect(L_BACK, G.XP[0] - 1.27, yr - 1.27, G.XP[-1] + 1.27, yr + 1.27, 0.1)
s = G.SCD_BODY.bounds
rect(L_BACK, s[0], s[1], s[2], s[3])
rect(L_BACK, G.D1_MID[0] - G.D1_BODY_L / 2, G.D1_MID[1] - G.D1_BODY_D / 2, G.D1_MID[0] + G.D1_BODY_L / 2, G.D1_MID[1] + G.D1_BODY_D / 2)
rect(L_BACK, G.R1_MID[0] - G.R1_BODY_L / 2, G.R1_MID[1] - G.R1_BODY_D / 2, G.R1_MID[0] + G.R1_BODY_L / 2, G.R1_MID[1] + G.R1_BODY_D / 2)
scale_bar(L_BACK, True)

# ---------------- Seite 2: Vorderseite (Layer Cmts.User)
circle(L_FRONT, (0, -2.5), 19.0)
rect(L_FRONT, -11.5, 10.5, 11.5, G.DISP_TAB_TOP)
cx, cy = G.SW_C
rect(L_FRONT, cx - 3.0, cy - 3.0, cx + 3.0, cy + 3.0)
rect(L_FRONT, G.LED_C[0] - 2.5, G.LED_C[1] - 2.5, G.LED_C[0] + 2.5, G.LED_C[1] + 2.5)   # SK6812 5050 Koerper 5 x 5
circle(L_FRONT, G.LED_C, 2.5)                                                              # Lichtleiter Ø5
scale_bar(L_FRONT, False)

tmp = tempfile.mkdtemp()
pcb = os.path.join(tmp, 'druck.kicad_pcb')
pcbnew.SaveBoard(pcb, board)

p1, p2 = os.path.join(tmp, 's1.pdf'), os.path.join(tmp, 's2.pdf')
subprocess.run(['kicad-cli', 'pcb', 'export', 'pdf', '--black-and-white', '--mirror', '--exclude-value',
                '--layers', 'B.Cu,B.SilkS,Edge.Cuts,Dwgs.User', '-o', p1, pcb], check=True)
subprocess.run(['kicad-cli', 'pcb', 'export', 'pdf', '--black-and-white', '--exclude-value',
                '--layers', 'F.Cu,F.SilkS,Edge.Cuts,Cmts.User', '-o', p2, pcb], check=True)

from pypdf import PdfReader, PdfWriter  # noqa: E402
w = PdfWriter()
for f in (p1, p2):
    for pg in PdfReader(f).pages:
        w.add_page(pg)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'wb') as fh:
    w.write(fh)
print('geschrieben:', OUT)
