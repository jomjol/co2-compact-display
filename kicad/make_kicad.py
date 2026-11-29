#!/usr/bin/env python3
"""
Erzeugt die KiCad-Platine (KiCad 7, oeffnet auch in 8/9) aus der Geometrie in ../platine.py.

  python3 make_kicad.py      -> co2_kompakt.kicad_pcb, co2_kompakt.kicad_pro, co2_kompakt.kicad_dru

Konventionen:
  - platine.py rechnet in der Ansicht von HINTEN (Kupferseite), Ursprung Platinenmitte, y nach oben.
  - KiCad zeigt die Oberseite (= Vorderseite mit Display und Taster), y nach unten.
    Umrechnung: X = X0 - x_hinten,  Y = Y0 - y
  - Zweilagig: Leiterbahnen auf B.Cu und F.Cu (Lage je Bahn aus platine.py), Durchkontaktierungen 0,35/0,7 mm,
    GND-Flaeche auf beiden Lagen, Antennen-Sperrflaeche (keine Flaeche/Bahn/Via) auf beiden Lagen.
Benoetigt: KiCad 7 mit Python-Modul pcbnew, shapely.
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import platine as G  # noqa: E402

NAME = 'co2_kompakt'
X0, Y0 = 100.0, 100.0          # Platinenmitte im KiCad-Blatt (mm)

mm = pcbnew.FromMM


def P(xb, yb):
    """Koordinate 'von hinten' (platine.py) -> KiCad-Position (Oberseite, y nach unten)."""
    return pcbnew.VECTOR2I(mm(X0 - xb), mm(Y0 - yb))


def Pf(xf, yf):
    """Koordinate 'von vorn' (Mitte, y nach oben) -> KiCad."""
    return pcbnew.VECTOR2I(mm(X0 + xf), mm(Y0 - yf))


board = pcbnew.BOARD()
ds = board.GetDesignSettings()

# ------------------------------------------------------------------ Regeln
ds.SetCopperLayerCount(2)
ds.m_CopperEdgeClearance = mm(0.3)
ds.m_MinClearance = mm(0.2)
ds.m_TrackMinWidth = mm(0.25)
ds.m_MinThroughDrill = mm(0.3)
ds.m_HoleClearance = mm(0.25)
ds.m_HoleToHoleMin = mm(0.25)
ds.m_SilkClearance = mm(0.0)
# Hilfsursprung = linke untere Platinenecke (von vorn) fuer Bohr-/Gerber-/Positionsdaten
ds.SetAuxOrigin(Pf(-G.PCB_W / 2, -G.PCB_H / 2))
ds.SetGridOrigin(Pf(-G.PCB_W / 2, -G.PCB_H / 2))
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetClearance(mm(G.CLR))
nc.SetTrackWidth(mm(G.W_SIG))

# ------------------------------------------------------------------ Netze
NETNAMES = {'GND': 'GND', '3V3': '+3V3', '5V': '+5V', 'VDD': 'VDD_LED', 'SCK': 'LCD_SCK', 'MOSI': 'LCD_MOSI',
            'DC': 'LCD_DC', 'RST': 'LCD_RST', 'SDA': 'I2C_SDA', 'SCL': 'I2C_SCL', 'BTN': 'BTN',
            'DIN0': 'LED_DIN_MCU', 'DIN': 'LED_DIN'}
NETS = {}
for k, v in NETNAMES.items():
    ni = pcbnew.NETINFO_ITEM(board, v)
    board.Add(ni)
    NETS[k] = ni

# ------------------------------------------------------------------ Kontur (Edge.Cuts)
def seg(layer, a, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(a)
    s.SetEnd(b)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def arc(layer, a, m, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(a, m, b)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


W2, H2, R = G.PCB_W / 2, G.PCB_H / 2, G.NOTCH_R
# Schraubausschnitte (von vorn gesehen: oben links, unten rechts)
cx, cy = -G.NOTCHES[0][0], G.NOTCHES[0][1]            # vorn (-20.3, 26.3)
d = math.sqrt(R ** 2 - (W2 + cx) ** 2)                # Schnitt mit linker Kante
e = math.sqrt(R ** 2 - (H2 - cy) ** 2)                # Schnitt mit oberer Kante
EC = pcbnew.Edge_Cuts
# Kontur von vorn, im Uhrzeigersinn
pA = (cx + e, H2)                     # obere Kante, nach dem Ausschnitt
pB = (W2, H2)
pC = (W2, -(cy - d))                  # rechte Kante bis Ausschnitt unten rechts
pD = (-(cx + e), -H2)
pE = (-W2, -H2)
pF = (-W2, cy - d)
seg(EC, Pf(*pA), Pf(*pB))
seg(EC, Pf(*pB), Pf(*pC))
mid = (-cx - R / math.sqrt(2), -cy + R / math.sqrt(2))  # unten rechts, zur Platinenmitte hin
arc(EC, Pf(*pC), Pf(*mid), Pf(*pD))
seg(EC, Pf(*pD), Pf(*pE))
seg(EC, Pf(*pE), Pf(*pF))
mid = (cx + R / math.sqrt(2), cy - R / math.sqrt(2))
arc(EC, Pf(*pF), Pf(*mid), Pf(*pA))


def rect_cut(shp):
    x0, y0, x1, y1 = shp.bounds          # Koordinaten von hinten
    pts = [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]
    for i in range(4):
        seg(EC, pts[i], pts[(i + 1) % 4])




def slot_cut(shp):
    """Langloch mit Halbkreis-Enden (Fraeser)."""
    x0, y0, x1, y1 = shp.bounds
    r = (y1 - y0) / 2
    yc = (y0 + y1) / 2
    seg(EC, P(x0 + r, y1), P(x1 - r, y1))
    seg(EC, P(x0 + r, y0), P(x1 - r, y0))
    arc(EC, P(x1 - r, y1), P(x1, yc), P(x1 - r, y0))
    arc(EC, P(x0 + r, y0), P(x0, yc), P(x0 + r, y1))


slot_cut(G.SLOT)

# ------------------------------------------------------------------ Footprints
LS = pcbnew.LSET


def layerset(*layers):
    s = LS()
    for l in layers:
        s.AddLayer(l)
    return s


SMD_B = layerset(pcbnew.B_Cu, pcbnew.B_Mask)
SMD_B_PASTE = layerset(pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_Paste)


def new_fp(ref, value, center_back, bottom, descr=''):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetFPIDAsString(NAME + ':' + ref + '_' + value.replace(' ', '_'))
    fp.SetDescription(descr)
    fp.SetPosition(P(*center_back))
    board.Add(fp)
    if bottom:
        fp.Flip(fp.GetPosition(), True)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    return fp


def add_pad(fp, num, pos_back, shape, size, net, drill=None, layers=None, smd_paste=True):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    if drill:
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        p.SetLayerSet(layers or (SMD_B_PASTE if smd_paste else SMD_B))
    p.SetShape(shape)
    p.SetSize(pcbnew.VECTOR2I(mm(size[0]), mm(size[1])))
    fp.Add(p)
    p.SetPosition(P(*pos_back))
    p.SetLocalCoord()
    if net:
        p.SetNet(NETS[net])
    return p


def silk_text(text, pos_back, layer, size=0.8, mirror=None, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(P(*pos_back))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    if mirror is None:
        mirror = layer in (pcbnew.B_SilkS, pcbnew.B_Cu)
    t.SetMirrored(mirror)
    if angle:
        t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    board.Add(t)
    return t


CIRC, RECT, RR = pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_RECT, pcbnew.PAD_SHAPE_ROUNDRECT

# U1 ESP32-C3 SuperMini (THT auf Stiftleiste, Bauteil auf der Unterseite)
u1 = new_fp('U1', 'ESP32-C3_SuperMini', ((G.MOD_BODY.bounds[0] + G.MOD_BODY.bounds[2]) / 2, (G.X_TOP_Y + G.X_BOT_Y) / 2),
            True, 'ESP32-C3 SuperMini, 2x8 Loecher 2,54 mm, Reihenabstand 15,24 mm, USB-C zeigt zum Platinenrand')
for i, x in enumerate(G.XP):
    add_pad(u1, i + 1, (x, G.X_TOP_Y), CIRC, (G.U1_PAD_D, G.U1_PAD_D), G.U1_TOP[i], drill=1.0)
    add_pad(u1, 9 + i, (x, G.X_BOT_Y), CIRC, (G.U1_PAD_D, G.U1_PAD_D), G.U1_BOT[i], drill=1.0)

# J1 Display-Leiste (THT, Oberseite)
j1 = new_fp('J1', 'GC9A01_Display', (0.0, G.J1_Y), False, 'GC9A01 1,28" rund, Stiftleiste 1x7 2,54 mm')
for i, ((lbl, net), x) in enumerate(zip(G.J1, G.J1_X)):
    pin = len(G.J1) - i            # Pad-Nummer = Pin-Nummer am Display (Pin 1 = VCC, von hinten ganz rechts)
    add_pad(j1, pin, (x, G.J1_Y), CIRC, (1.7, 1.7), net, drill=1.0)

# J2 SCD30 (THT, Bauteil auf der Unterseite)
j2 = new_fp('J2', 'SCD30', (0.0, -16.0), True, 'Sensirion SCD30, Pinreihe 1x11 2,54 mm an der Laengsseite')
for i, ((lbl, net), xy) in enumerate(zip(G.J2, G.J2_XY)):
    add_pad(j2, i + 1, xy, CIRC, (1.7, 1.7), net, drill=1.0)

# SW1 Taster 6x6 THT (Oberseite)
sw = new_fp('SW1', 'TACT_6x6x8', G.SW_C, False, 'Tact-Switch 6x6 mm, THT, Hoehe 8 mm')
for k, (x, y, net) in enumerate(G.SW_PADS):
    add_pad(sw, k + 1, (x, y), CIRC, (1.8, 1.8), net, drill=1.0)

# LED1 SK6812 5050 (SMD, VORDERSEITE): 5,0 x 5,0 mm, 1,6 mm hoch, strahlt nach vorn in den Lichtleiter; Pin 1 (VDD) oben links (Draufsicht laut Datenblatt)
led = new_fp('LED1', 'SK6812_5050', G.LED_C, False, 'SK6812 PLCC4 5.0x5.0 mm, Draufsicht: 1 VDD oben links, 2 DOUT unten links, 3 GND unten rechts, 4 DIN oben rechts')
LED_PIN = {'VDD': 1, 'DOUT': 2, 'GND': 3, 'DIN': 4}
SMD_F_PASTE = layerset(pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_Paste)
for x, y, net, lbl in G.LED_PADS:
    add_pad(led, LED_PIN[lbl], (x, y), pcbnew.PAD_SHAPE_RECT, (G.LED_PAD_W, G.LED_PAD_H), net, layers=SMD_F_PASTE)

# D1 1N4007 DO-41 (THT, LIEGEND, Raster 7,62 mm, Koerper 5,0 x Ø 2,7 mm, Kathodenring zur Kathode)
d1 = new_fp('D1', '1N4007', G.D1_MID, True, 'DO-41 liegend, Raster 7,62 mm, Kathode (Pin 1) rechts (von hinten)')
add_pad(d1, 2, G.D1_A, CIRC, (2 * G.D1_PAD_R, 2 * G.D1_PAD_R), '5V', drill=1.0)     # Anode (Pin 2)
add_pad(d1, 1, G.D1_K, CIRC, (2 * G.D1_PAD_R, 2 * G.D1_PAD_R), 'VDD', drill=1.0)    # Kathode (Pin 1)

# R1 330R bedrahtet (THT, LIEGEND, Raster 10,16 mm, Koerper 6,3 x Ø 2,3 mm)
r1 = new_fp('R1', '330R', G.R1_MID, True, 'Widerstand bedrahtet 1/4 W liegend, Raster 10,16 mm')
add_pad(r1, 1, G.R1_A, CIRC, (2 * G.R1_PAD_R, 2 * G.R1_PAD_R), 'DIN0', drill=0.9)
add_pad(r1, 2, G.R1_B, CIRC, (2 * G.R1_PAD_R, 2 * G.R1_PAD_R), 'DIN', drill=0.9)

FPS = {'U1': u1, 'J1': j1, 'J2': j2, 'SW1': sw, 'LED1': led, 'D1': d1, 'R1': r1}

# ------------------------------------------------------------------ Leiterbahnen (B.Cu / F.Cu) und Vias
for net, w, pts, lay in G.TRACES:
    for a, b in zip(pts[:-1], pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu if lay == 'F' else pcbnew.B_Cu)
        t.SetNet(NETS[net])
        board.Add(t)
for net, x, y in G.VIAS:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(mm(G.VIA_D))
    v.SetDrill(mm(G.VIA_DRILL))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(NETS[net])
    board.Add(v)

# ------------------------------------------------------------------ GND-Flaeche + Sperrflaeche unter dem XIAO
def zone_from_pts(pts_back, layer):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts_back:
        ol.Append(P(x, y))
    return z


for lay, lname in ((pcbnew.B_Cu, 'GND_B'), (pcbnew.F_Cu, 'GND_F')):
    gz = zone_from_pts([(-W2, -H2), (W2, -H2), (W2, H2), (-W2, H2)], lay)
    gz.SetNet(NETS['GND'])
    gz.SetLocalClearance(mm(G.POUR_CLR))
    gz.SetMinThickness(mm(0.3))
    gz.SetThermalReliefGap(mm(0.4))
    gz.SetThermalReliefSpokeWidth(mm(0.5))
    gz.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    gz.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    gz.SetZoneName(lname)
    board.Add(gz)

# Antennen-Sperrflaeche (Keramikantenne des SuperMini): auf beiden Lagen kein Kupfer, keine Bahn, kein Via
ab = G.ANT_KEEPOUT.bounds
kz = zone_from_pts([(ab[0], ab[1]), (ab[2], ab[1]), (ab[2], ab[3]), (ab[0], ab[3])], pcbnew.B_Cu)
kz.SetLayerSet(layerset(pcbnew.F_Cu, pcbnew.B_Cu))
kz.SetIsRuleArea(True)
kz.SetDoNotAllowCopperPour(True)
kz.SetDoNotAllowTracks(True)
kz.SetDoNotAllowVias(True)
kz.SetDoNotAllowPads(False)
kz.SetDoNotAllowFootprints(False)
kz.SetZoneName('Antennen_Sperrflaeche')
board.Add(kz)

# ------------------------------------------------------------------ Bestueckungsdruck
FS, BS = pcbnew.F_SilkS, pcbnew.B_SilkS
# vorn: Display-Umriss, Pinnamen, Taster, Titel
for (lbl, net), x in zip(G.J1, G.J1_X):
    silk_text(lbl, (x, G.J1_Y - 2.2), FS, size=0.8, angle=90)
silk_text('DISPLAY (Fahne oben)', (0, 12.5), FS, size=1.0)
silk_text('SW1', (G.SW_C[0], G.SW_C[1] - 4.2), FS, size=0.9)
silk_text('LED SK6812', (G.LED_C[0], G.LED_C[1] - 4.0), FS, size=0.8)
silk_text('CO2-Rundanzeige kompakt v1', (0, -14.0), FS, size=1.0)
silk_text('github.com/jomjol/co2-compact-display', (0, -16.0), FS, size=0.8)
# hinten: Bezeichnungen
silk_text('U1 ESP32-C3 SuperMini', (-8.0, 8.0), BS, size=1.0)
silk_text('USB-C', (-20.0, 10.5), BS, size=0.8, angle=90)
silk_text('J2 SCD30', (3.0, -12.0), BS, size=1.2)
for (lbl, net), (x, y) in zip(G.J2[:7], G.J2_XY[:7]):
    silk_text(lbl, (x, y + 2.3), BS, size=0.8, angle=90)
silk_text('2 Lagen  v5 SuperMini  2026-11', (-6.0, -16.5), BS, size=0.8)


# ------------------------------------------------------------------ Zonen fuellen, speichern
# Projekt-Footprintbibliothek (Footprints in Normallage, Oberseite)
lib = os.path.join(HERE, NAME + '.pretty')
if not os.path.isdir(lib):
    pcbnew.FootprintLibCreate(lib)
for ref, fp in FPS.items():
    cp = pcbnew.FOOTPRINT(fp)
    if cp.IsFlipped():
        cp.Flip(cp.GetPosition(), True)
    cp.SetPosition(pcbnew.VECTOR2I(0, 0))
    cp.SetFPIDAsString(fp.GetFPIDAsString())
    pcbnew.FootprintSave(lib, cp)
with open(os.path.join(HERE, 'fp-lib-table'), 'w') as f:
    f.write('(fp_lib_table\n  (version 7)\n'
            '  (lib (name "%s")(type "KiCad")(uri "${KIPRJMOD}/%s.pretty")(options "")(descr "Footprints der CO2-Kompakt-Platine"))\n)\n'
            % (NAME, NAME))

pcb_path = os.path.join(HERE, NAME + '.kicad_pcb')
pro = os.path.join(HERE, NAME + '.kicad_pro')
if not os.path.exists(pro):
    with open(pro, 'w') as f:
        f.write('{\n  "meta": {"filename": "%s.kicad_pro", "version": 1}\n}\n' % NAME)
pcbnew.SaveBoard(pcb_path, board)
# neu laden (Projekt + Verbindungsdaten vorhanden), dann Flaeche fuellen
board = pcbnew.LoadBoard(pcb_path)
board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(pcb_path, board)

# Projektdatei (minimal), keine Zusatzregeln noetig
with open(os.path.join(HERE, NAME + '.kicad_dru'), 'w') as f:
    f.write('(version 1)\n')
# ------------------------------------------------------------------ Kontrolle: Pad-Positionen
err = 0
b2 = pcbnew.LoadBoard(pcb_path)
exp = {}
for name, shp, net, lays in G.pads():
    exp[name] = (shp.centroid.x, shp.centroid.y)
mapping = {}
for i, l in enumerate(G.U1_TOP_LBL):
    mapping[('U1', str(i + 1))] = 'U1.' + l
for i, l in enumerate(G.U1_BOT_LBL):
    mapping[('U1', str(9 + i))] = 'U1.' + l
for i, (l, n) in enumerate(G.J1):
    mapping[('J1', str(len(G.J1) - i))] = 'J1.' + l
for i, (l, n) in enumerate(G.J2):
    mapping[('J2', str(i + 1))] = 'J2.' + l
for k in range(4):
    mapping[('SW1', str(k + 1))] = 'SW1.%d' % (k + 1)
for k, (x, y, n, l) in enumerate(G.LED_PADS):
    mapping[('LED1', str(LED_PIN[l]))] = 'LED.' + l
mapping[('D1', '2')] = 'D1.A'
mapping[('D1', '1')] = 'D1.K'
mapping[('R1', '1')] = 'R1.1'
mapping[('R1', '2')] = 'R1.2'
for fp in b2.GetFootprints():
    for pad in fp.Pads():
        key = (fp.GetReference(), pad.GetNumber())
        pos = pad.GetPosition()
        xb = X0 - pcbnew.ToMM(pos.x)
        yb = Y0 - pcbnew.ToMM(pos.y)
        ex = exp[mapping[key]]
        if abs(xb - ex[0]) > 0.01 or abs(yb - ex[1]) > 0.01:
            err += 1
            print('Pad-Lage falsch', key, (round(xb, 2), round(yb, 2)), ex)
        want = [ls for n, shp, net, ls in G.pads() if n == mapping[key]][0]
        has = ('F' if pad.IsOnLayer(pcbnew.F_Cu) else '') + ('B' if pad.IsOnLayer(pcbnew.B_Cu) else '')
        if has != want:
            err += 1
            print('Pad-Lagen falsch', key, has, want)
print('Footprints:', len(b2.GetFootprints()), ' Pads:', sum(len(list(f.Pads())) for f in b2.GetFootprints()),
      ' Bahnen+Vias:', len(b2.GetTracks()), ' Pad-Lagen:', 'OK' if err == 0 else '%d Fehler' % err)
print('gespeichert:', pcb_path)
