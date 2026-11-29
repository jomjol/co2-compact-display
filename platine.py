#!/usr/bin/env python3
"""
Traegerplatine der Kompakt-Variante: ZWEILAGIG (F.Cu + B.Cu), 44 x 56 mm, 1,6 mm FR4, Durchkontaktierungen 0,35/0,7 mm.
Erzeugt eine bemasste Platinenzeichnung mit Leiterbahnen, Masseflaechen (beide Lagen) und
Design-Rule-Check (Abstaende, Randabstand, Antennen-Sperrflaeche, Netz-Zusammenhang ueber beide Lagen).

Koordinaten in diesem Skript: Ansicht von HINTEN (Kupferseite B.Cu), Ursprung = Platinenmitte, mm.
Die Bestueckungszeichnung von vorn wird daraus gespiegelt (x -> -x).

Die Leiterbahnen stehen in zwei Teilen:
  HAND_TRACES   von Hand gezeichnet (Display-Bus als Treppe, I2C, Taster)
  routing_auto  vom Router (router.py) erzeugt: LED-Zweig, 3V3, Masseanbindungen, Stitching-Vias

Ausgabe:
  platine_layout.png     Uebersicht (B.Cu, F.Cu + Bestueckung vorn)
Benoetigt: pip install shapely matplotlib
"""
from shapely.geometry import box, Point, LineString, Polygon
from shapely.ops import unary_union
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPoly

# ============================== REGELN ==============================
CLR      = 0.25    # Mindestabstand Kupfer/Kupfer verschiedener Netze (jeder Standardfertiger kann 0,15 ... 0,2)
EDGE_CLR = 0.30    # Mindestabstand Kupfer/Platinenrand, Ausschnitte, Schlitz
POUR_CLR = 0.40    # Abstand der Massefläche zu fremden Netzen
W_SIG, W_PWR = 0.40, 0.50
VIA_D, VIA_DRILL = 0.70, 0.35

PCB_W, PCB_H = 44.0, 56.0
NOTCHES = [(20.3, 26.3), (-20.3, -26.3)]   # Schraubdome (von hinten gesehen)
NOTCH_R = 2.65
SLOT = box(-8.5, -4.5, 20.0, -3.3)        # Fraesschlitz (Waermetrennung)

# ============================== BAUTEILE ==============================
# U1 ESP32-C3 SuperMini (Klon), von hinten gesehen (Bauteilseite sichtbar), USB-C zeigt nach links (Platinenrand).
# 2 x 8 Loecher im 2,54-mm-Raster, Reihenabstand 15,24 mm (0,6"), Modul auf Stiftleiste (Kunststoffkoerper = Abstandshalter),
# Stifte durch die Platine. Platine von hinten: obere Reihe = Versorgungsreihe, untere Reihe = 5..21.
SM_L, SM_W = 22.52, 18.0
SM_PITCH, SM_ROW = 2.54, 15.24
SM_PIN1_FROM_USB = 2.37            # NACHMESSEN: Abstand Mitte Pin 1 zur USB-Kante (angenommen: Raster mittig auf 22,52 mm)
X_USB = -22.0                      # USB-Ende buendig mit dem Platinenrand
XP = [X_USB + SM_PIN1_FROM_USB + SM_PITCH * i for i in range(8)]
X_TOP_Y = 16.5
X_BOT_Y = X_TOP_Y - SM_ROW
U1_PAD_D = 1.6
#            1     2      3      4      5     6     7     8
U1_TOP = ['5V', 'GND', '3V3', 'RST', 'DC', None, 'MOSI', 'SCK']
U1_TOP_LBL = ['5V', 'GND', '3V3', 'G4', 'G3', 'G2', 'G1', 'G0']
U1_BOT = ['DIN0', 'SDA', 'SCL', None, None, 'BTN', None, None]
U1_BOT_LBL = ['G5', 'G6', 'G7', 'G8', 'G9', 'G10', 'G20', 'G21']
MOD_BODY = box(X_USB, X_BOT_Y - (SM_W - SM_ROW) / 2, X_USB + SM_L, X_TOP_Y + (SM_W - SM_ROW) / 2)   # Modulumriss

# J1 Display-Stiftleiste. Von VORN (Fahne oben) links -> rechts: VCC GND SCL SDA DC CS RST,
# von HINTEN (Kupferseite, x aufsteigend) also gespiegelt: RST CS DC SDA SCL GND VCC.
# Fahne: 10,5 mm Oberkante-Kreis -> Fahnenende bei y = 24,0 (nur 7,5 mm ueber dem Kreis hinaus), Stiftleiste 2,5 mm vor dem Ende.
DISP_TAB_TOP = 24.0
J1_Y = DISP_TAB_TOP - 2.5
J1 = [('RST', 'RST'), ('CS', 'GND'), ('DC', 'DC'), ('SDA', 'MOSI'), ('SCL', 'SCK'), ('GND', 'GND'), ('VCC', '3V3')]
J1_X = [-7.62 + 2.54 * i for i in range(7)]

# J2 SCD30: 11 Loetaugen an der unteren LAENGSSEITE (von hinten gesehen VIN rechts aussen, wie auf dem Modul)
# Pins 1-7 beschriftet (VIN, GND, TX/SCL, RX/SDA, RDY, PWM, SEL), 8-11 unbeschriftet (nur Mechanik, kein Netz).
# NACHMESSEN: Abstand Mitte VIN-Loetauge zur kurzen und zur langen Modulkante.
SCD_VIN_TO_SHORT_EDGE = 2.0
SCD_ROW_TO_LONG_EDGE = 2.0
J2_ROW_Y = -27.5 + SCD_ROW_TO_LONG_EDGE            # Unterkante SCD30 bei y = -27.5
J2_VIN_X = 17.5 - SCD_VIN_TO_SHORT_EDGE            # rechte Kante SCD30 bei x = +17.5
J2 = [('VIN', '3V3'), ('GND', 'GND'), ('SCL', 'SCL'), ('SDA', 'SDA'), ('RDY', None), ('PWM', None), ('SEL', 'GND'),
      ('NC8', None), ('NC9', None), ('NC10', None), ('NC11', None)]
J2_XY = [(J2_VIN_X - 2.54 * i, J2_ROW_Y) for i in range(len(J2))]
J2_X = dict((lbl, xy[0]) for (lbl, n), xy in zip(J2, J2_XY))
SCD_BODY = box(-17.5, -27.5, 17.5, -4.5)

# SW1 Taster 6x6 THT (Kontakte ueber 6,5 mm intern verbunden)
SW_C = (15.5, 20.0)
SW_PADS = [(SW_C[0] + sx * 3.25, SW_C[1] + sy * 2.25, 'GND' if sy > 0 else 'BTN') for sx in (-1, 1) for sy in (-1, 1)]

# LED: SK6812 5050 (5,0 x 5,0 mm, Hoehe 1,6 mm, PLCC4) als SMD direkt auf die VORDERSEITE (F.Cu) geloetet, strahlt nach vorn in den Lichtleiter.
# Pinbelegung wie WS2812B: 1 VDD, 2 DOUT, 3 GND (VSS), 4 DIN. Draufsicht laut Datenblatt (= Ansicht von vorn auf die auf F.Cu gelötete LED),
# Nummerierung gegen den Uhrzeigersinn: VDD oben links, DOUT unten links, GND unten rechts, DIN oben rechts (wie KiCad-Footprint
# LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm). Die Abschraegung des Gehaeuses markiert NICHT Pin 1 (VDD), sondern bei WS2812B-Typen Pin 3 (GND):
# Beim Bestuecken immer nach der Draufsicht im Datenblatt des gekauften Teils ausrichten.
# Raster 3,2 mm (y), Pads bei +-2,45 mm (x), Pad 1,5 x 1,0 mm. Kein Platinenausschnitt.
# (Fruehere Fassung vom 15.11.2026 hatte die Pads links/rechts gespiegelt; korrigiert 28.11.2026.)
LED_C = (-18.0, 24.0)                       # LED-Mitte (= Lichtleiter im Gehaeuse), von hinten gesehen
LED_BODY = 5.0
LED_PAD_W, LED_PAD_H = 1.5, 1.0
# (dx, dy) in Ansicht von HINTEN (dx = -dx von vorn)
LED_PADS = [(LED_C[0] + dx, LED_C[1] + dy, net, lbl) for dx, dy, net, lbl in
            [(2.45, 1.6, 'VDD', 'VDD'), (2.45, -1.6, None, 'DOUT'), (-2.45, -1.6, 'GND', 'GND'), (-2.45, 1.6, 'DIN', 'DIN')]]
LED_CUT = None

# D1 1N4007 (DO-41, bedrahtet) LIEGEND: Raster 7,62 mm, Koerper 5,0 mm lang, Ø 2,7 mm; Kathode (Ring) zeigt zur LED-Seite (rechts)
# R1 330R 1/4 W (0207, bedrahtet) LIEGEND: Raster 10,16 mm, Koerper 6,3 mm lang, Ø 2,3 mm
# Beide liegen in einer Reihe am oberen Platinenrand, rechts neben der LED.
BAND_Y = 25.0
D1_A = (-12.9, BAND_Y)
D1_K = (D1_A[0] + 7.62, BAND_Y)
D1_MID = ((D1_A[0] + D1_K[0]) / 2, BAND_Y)
D1_BODY_L, D1_BODY_D = 5.0, 2.7
D1_PAD_R = 0.85
R1_A = (-2.0, BAND_Y)
R1_B = (R1_A[0] + 10.16, BAND_Y)
R1_MID = ((R1_A[0] + R1_B[0]) / 2, BAND_Y)
R1_BODY_L, R1_BODY_D = 6.3, 2.3
R1_PAD_R = 0.8

# Antennen-Sperrflaeche (beide Lagen kein Kupfer): Keramikantenne am Modulende, 2,5 mm ueber das Modul hinaus
ANT_KEEPOUT = box(-5.0, 3.0, 3.0, 15.0)





def rect_pad(x, y, w, h):
    return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def pads():
    """Liste (Name, Form, Netz, Lagen). Lagen 'FB' = durchkontaktiert (THT), 'B' = SMD auf der Rueckseite."""
    P = []
    for i, x in enumerate(XP):
        P.append(('U1.' + U1_TOP_LBL[i], Point(x, X_TOP_Y).buffer(U1_PAD_D / 2, 32), U1_TOP[i], 'FB'))
        P.append(('U1.' + U1_BOT_LBL[i], Point(x, X_BOT_Y).buffer(U1_PAD_D / 2, 32), U1_BOT[i], 'FB'))
    for (lbl, net), x in zip(J1, J1_X):
        P.append(('J1.' + lbl, Point(x, J1_Y).buffer(0.85, 32), net, 'FB'))
    for (lbl, net), (x, y) in zip(J2, J2_XY):
        P.append(('J2.' + lbl, Point(x, y).buffer(0.85, 32), net, 'FB'))
    for k, (x, y, net) in enumerate(SW_PADS):
        P.append(('SW1.%d' % (k + 1), Point(x, y).buffer(0.9, 32), net, 'FB'))
    for x, y, net, lbl in LED_PADS:
        P.append(('LED.' + lbl, rect_pad(x, y, LED_PAD_W, LED_PAD_H), net, 'F'))
    P.append(('D1.A', Point(*D1_A).buffer(D1_PAD_R, 32), '5V', 'FB'))
    P.append(('D1.K', Point(*D1_K).buffer(D1_PAD_R, 32), 'VDD', 'FB'))
    P.append(('R1.1', Point(*R1_A).buffer(R1_PAD_R, 32), 'DIN0', 'FB'))
    P.append(('R1.2', Point(*R1_B).buffer(R1_PAD_R, 32), 'DIN', 'FB'))
    return P


# ============================== LEITERBAHNEN ==============================
# (Netz, Breite, Punkte, Lage)  Lage 'B' = B.Cu (Rueckseite), 'F' = F.Cu (Vorderseite)
L1, L2, L3, L4 = 20.15, 19.35, 18.55, 17.75         # Etagen der Display-Leitungen (RST, DC, MOSI, SCK)
T, B = X_TOP_Y, X_BOT_Y
HAND_TRACES = [
    # --- Display-Bus oberhalb des Moduls (Treppe, keine Kreuzung)
    ('RST',  W_SIG, [(XP[3], T), (XP[3], L1), (-7.62, L1), (-7.62, J1_Y)], 'B'),
    ('DC',   W_SIG, [(XP[4], T), (XP[4], L2), (-2.54, L2), (-2.54, J1_Y)], 'B'),
    ('MOSI', W_SIG, [(XP[6], T), (XP[6], L3), (0.00, L3), (0.00, J1_Y)], 'B'),
    ('SCK',  W_SIG, [(XP[7], T), (XP[7], L4), (2.54, L4), (2.54, J1_Y)], 'B'),
    # --- I2C zum SCD30 (Treppe ohne Kreuzung, unter dem SCD30)
    ('SDA',  W_SIG, [(XP[1], B), (XP[1], -22.4), (J2_X['SDA'], -22.4), (J2_X['SDA'], J2_ROW_Y)], 'B'),
    ('SCL',  W_SIG, [(XP[2], B), (XP[2], -21.6), (J2_X['SCL'], -21.6), (J2_X['SCL'], J2_ROW_Y)], 'B'),
    # --- Taster
    ('BTN',  W_SIG, [(XP[5], B), (XP[5], -2.6), (12.25, -2.6), (12.25, 17.75)], 'B'),
    ('BTN',  W_SIG, [(12.25, 17.75), (18.75, 17.75)], 'B'),   # beide Kontakte (intern ohnehin verbunden)
]
try:                                                  # vom Router erzeugt (router.py)
    from routing_auto import AUTO_TRACES, AUTO_VIAS
except ImportError:
    AUTO_TRACES, AUTO_VIAS = [], []
TRACES = HAND_TRACES + AUTO_TRACES
VIAS = AUTO_VIAS                                      # (Netz, x, y)


def trace_shapes(traces=None):
    return [(net, LineString(pts).buffer(w / 2, 16, join_style=1), w, lay)
            for net, w, pts, lay in (TRACES if traces is None else traces)]


def board():
    b = box(-PCB_W / 2, -PCB_H / 2, PCB_W / 2, PCB_H / 2)
    holes = unary_union([Point(n).buffer(NOTCH_R, 64) for n in NOTCHES])
    return b.difference(holes).difference(SLOT)


def copper_items(traces=None, vias=None):
    """Alle Kupferobjekte: Liste (Lage, Netz, Form, Tag, Art). Gleicher Tag = elektrisch verbunden ueber die Lagen (THT-Pad, Via)."""
    items = []
    for name, shp, net, lays in pads():
        for l in lays:
            items.append((l, net or 'NC:' + name, shp, 'P:' + name, 'pad'))
    for k, (net, x, y) in enumerate(VIAS if vias is None else vias):
        shp = Point(x, y).buffer(VIA_D / 2, 24)
        for l in 'FB':
            items.append((l, net, shp, 'V:%d' % k, 'via'))
    for net, shp, w, lay in trace_shapes(traces):
        items.append((lay, net, shp, None, 'trace'))
    return items


def pour(lay, items):
    """GND-Flaeche einer Lage: Platine minus Randabstand minus Antennen-Sperrflaeche minus fremde Netze."""
    area = board().buffer(-0.5).difference(ANT_KEEPOUT)
    for l, net, shp, tag, kind in items:
        if l == lay and net != 'GND':
            area = area.difference(shp.buffer(POUR_CLR))
    gnd = unary_union([s for l, n, s, t, k in items if l == lay and n == 'GND'])
    parts = getattr(area, 'geoms', [area])
    keep = [p for p in parts if p.intersects(gnd) and p.area > 1.0]
    return unary_union(keep) if keep else Polygon()


def drc(traces=None, vias=None, with_pour=True):
    items = copper_items(traces, vias)
    errs, mind = [], 99
    for lay in 'FB':
        its = [it for it in items if it[0] == lay]
        for i in range(len(its)):
            for j in range(i + 1, len(its)):
                if its[i][1] == its[j][1]:
                    continue
                d = its[i][2].distance(its[j][2])
                mind = min(mind, d)
                if d < CLR - 1e-6:
                    errs.append('Abstand %.2f mm  %s / %s  (%s.Cu)' % (d, its[i][1], its[j][1], lay))
    brd = board()
    edge = brd.boundary
    seen = set()
    for l, n, s, tag, kind in items:
        if (tag, l) in seen:
            continue
        seen.add((tag, l))
        d = s.distance(edge) if s.within(brd) else 0.0
        if d < EDGE_CLR - 1e-6:
            errs.append('Randabstand %.2f mm  %s' % (d, n))
        if kind != 'pad' and s.intersects(ANT_KEEPOUT):
            errs.append('Antennen-Sperrflaeche verletzt: %s (%s)' % (n, kind))
    pours = {l: (pour(l, items) if with_pour else Polygon()) for l in 'FB'}
    # Netz-Zusammenhang ueber beide Lagen (Pads/Vias verbinden die Lagen)
    nodes = [(l, n, s, t, k) for l, n, s, t, k in items if not n.startswith('NC:')]
    nodes += [(l, 'GND', g, None, 'pour') for l in 'FB' for g in getattr(pours[l], 'geoms', [pours[l]]) if not g.is_empty]
    par = list(range(len(nodes)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            li, ni, si, ti, ki = nodes[i]
            lj, nj, sj, tj, kj = nodes[j]
            if ni != nj:
                continue
            if (li == lj and si.intersects(sj)) or (ti is not None and ti == tj and li != lj):
                par[find(i)] = find(j)
    conn = {}
    for n in set(x[1] for x in nodes):
        conn[n] = len(set(find(i) for i in range(len(nodes)) if nodes[i][1] == n))
        if conn[n] != 1:
            errs.append('Netz %s zerfaellt in %d Teile' % (n, conn[n]))
    return errs, mind, conn, items, pours


# ============================== ZEICHNUNG ==============================
NETCOL = {'GND': '#2b8cbe', '3V3': '#e31a1c', '5V': '#ff7f00', 'VDD': '#ff7f00',
          'SCK': '#6a3d9a', 'MOSI': '#6a3d9a', 'DC': '#6a3d9a', 'RST': '#6a3d9a',
          'SDA': '#33a02c', 'SCL': '#33a02c', 'BTN': '#b15928', 'DIN0': '#b8860b', 'DIN': '#b8860b'}


def add_shape(ax, shp, mirror=False, **kw):
    for g in getattr(shp, 'geoms', [shp]):
        if g.is_empty:
            continue
        xy = [(-x if mirror else x, y) for x, y in g.exterior.coords]
        ax.add_patch(MplPoly(xy, closed=True, **kw))
        for it in g.interiors:
            xy = [(-x if mirror else x, y) for x, y in it.coords]
            ax.add_patch(MplPoly(xy, closed=True, fc='white', ec=kw.get('ec', 'none'), lw=kw.get('lw', 0)))


def dim(ax, p0, p1, txt, off=(0, 0), fs=7):
    ax.annotate('', xy=p1, xytext=p0, arrowprops=dict(arrowstyle='<->', lw=0.6, color='k', shrinkA=0, shrinkB=0))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, ha='center', va='center', fontsize=fs,
            bbox=dict(fc='white', ec='none', pad=0.3))


def draw_layer(ax, items, pours, lay, mirror=False, board_fc='#f4f1e1'):
    """Kupfer einer Lage (Pour, Leiterbahnen, Pads, Vias)."""
    add_shape(ax, board(), mirror, fc=board_fc, ec='k', lw=1.0)
    add_shape(ax, pours[lay], mirror, fc='#c6dbef', ec='none', alpha=0.8, hatch='////', lw=0)
    for l, net, shp, tag, kind in items:
        if l != lay or kind != 'trace':
            continue
        add_shape(ax, shp, mirror, fc=NETCOL.get(net, 'k'), ec='none', alpha=0.9)
    for l, net, shp, tag, kind in items:
        if l != lay or kind == 'trace':
            continue
        add_shape(ax, shp, mirror, fc='#d4a017' if not net.startswith('NC:') else '#bdbdbd', ec='k', lw=0.4)
        c = shp.centroid
        if kind == 'via':
            ax.add_patch(plt.Circle((-c.x if mirror else c.x, c.y), VIA_DRILL / 2, fc='white', ec='k', lw=0.2))
        elif isinstance(shp, Polygon) and shp.area > 1.5:
            ax.add_patch(plt.Circle((-c.x if mirror else c.x, c.y), 0.5, fc='white', ec='k', lw=0.3))
    add_shape(ax, ANT_KEEPOUT, mirror, fc='none', ec='#d62728', lw=0.6, ls=':')
    add_shape(ax, SLOT, mirror, fc='white', ec='k', lw=0.6)


def body_rect(cx, cy, l, d):
    return box(cx - l / 2, cy - d / 2, cx + l / 2, cy + d / 2)


def draw_back(ax, items, pours):
    """B.Cu (Ansicht von hinten) mit Bauteilumrissen und Beschriftung."""
    draw_layer(ax, items, pours, 'B')
    add_shape(ax, MOD_BODY, fc='none', ec='#555', lw=0.7, ls='--')
    add_shape(ax, SCD_BODY, fc='none', ec='#555', lw=0.7, ls=':')
    add_shape(ax, body_rect(*D1_MID, D1_BODY_L, D1_BODY_D), fc='#333', ec='k', lw=0.5, alpha=0.35)
    add_shape(ax, box(D1_K[0] - 1.9, D1_MID[1] - D1_BODY_D / 2, D1_K[0] - 1.9 + 0.8, D1_MID[1] + D1_BODY_D / 2), fc='#eee', ec='k', lw=0.3)
    add_shape(ax, body_rect(*R1_MID, R1_BODY_L, R1_BODY_D), fc='#d9a066', ec='k', lw=0.5, alpha=0.5)
    fs = 5.5
    for i, x in enumerate(XP):
        ax.text(x, X_TOP_Y - 1.2, U1_TOP_LBL[i], ha='center', va='top', fontsize=fs, rotation=90)
        ax.text(x, X_BOT_Y + 1.2, U1_BOT_LBL[i], ha='center', va='bottom', fontsize=fs, rotation=90)
    ax.text(-10.0, 8.9, 'U1  ESP32-C3 SuperMini\n(Bauteilseite sichtbar, auf Stiftleiste)', ha='center', va='center', fontsize=7, weight='bold')
    ax.text(-1.0, 9.0, 'Antennen-\nSperrfläche', ha='center', va='center', fontsize=5.5, color='#d62728')
    ax.annotate('USB-C', xy=(-22, 8.9), xytext=(-27.5, 8.9), fontsize=6.5, va='center', ha='right',
                arrowprops=dict(arrowstyle='->', lw=0.6))
    for (lbl, net), x in zip(J1, J1_X):
        ax.text(x, J1_Y - 1.1, lbl, ha='center', va='top', fontsize=fs, rotation=90) if False else None
    for (lbl, net), (x, y) in zip(J2, J2_XY):
        ax.text(x, y + 1.1, lbl, ha='center', va='bottom', fontsize=fs - 0.5, rotation=90)
    ax.text(3.0, -12.0, 'J2  SCD30\n(Modul liegt 1 mm über der Platine)', ha='center', va='center', fontsize=7, weight='bold')
    ax.text(SW_C[0], SW_C[1], 'SW1', ha='center', va='center', fontsize=6.5, weight='bold')
    ax.text(D1_MID[0], D1_MID[1] - 2.1, 'D1 1N4007 (liegend)', ha='center', va='top', fontsize=5)
    ax.text(R1_MID[0], R1_MID[1] - 2.1, 'R1 330R (liegend)', ha='center', va='top', fontsize=5)
    ax.text(5.75, -3.9, 'Frässchlitz 1,2 mm', ha='center', va='center', fontsize=5.5)


def draw_front(ax, items, pours):
    """F.Cu (Ansicht von vorn, gespiegelt) mit Display, Taster, Bemassung."""
    draw_layer(ax, items, pours, 'F', mirror=True, board_fc='#e5f5e0')
    disp = Point(0, -2.5).buffer(19.0, 128).union(box(-11.5, 10.5, 11.5, DISP_TAB_TOP))
    add_shape(ax, disp, fc='none', ec='#238b45', lw=0.8, ls='--')
    ax.add_patch(plt.Circle((0, -2.5), 16.2, fc='none', ec='#238b45', lw=0.5, ls=':'))
    ax.text(0, -12.0, 'Display GC9A01 Ø38\n(Fahne oben, rotation: 180)', ha='center', va='center', fontsize=7, color='#238b45')
    for (lbl, net), x in zip(J1, J1_X):
        ax.text(-x, J1_Y - 1.1, lbl, ha='center', va='top', fontsize=5, rotation=90)
    ax.add_patch(plt.Rectangle((-9.0, J1_Y - 1.25), 18.0, 2.5, fc='none', ec='k', lw=0.5))
    ax.add_patch(plt.Rectangle((-SW_C[0] - 3.0, SW_C[1] - 3.0), 6.0, 6.0, fc='none', ec='k', lw=0.6))
    ax.text(-SW_C[0], SW_C[1] - 3.6, 'SW1 6×6 (Stößel)', ha='center', va='top', fontsize=6)
    ax.add_patch(plt.Circle((-LED_C[0], LED_C[1]), 2.5, fc='none', ec='#b8860b', lw=0.6, ls='--'))
    add_shape(ax, body_rect(*LED_C, LED_BODY, LED_BODY), True, fc='#fff7c0', ec='#b8860b', lw=0.6, alpha=0.6)
    ax.text(-LED_C[0], LED_C[1] - 3.2, 'LED1 SK6812 5050 (SMD, vorn)', ha='center', va='top', fontsize=5.5)
    x0, y0 = -PCB_W / 2, -PCB_H / 2
    dim(ax, (x0, y0 - 3.5), (-x0, y0 - 3.5), '44,0')
    dim(ax, (x0 - 3.5, y0), (x0 - 3.5, -y0), '56,0', off=(-0.3, 0))
    ax.plot([x0], [y0], 'k+', ms=8)
    ax.text(x0 - 0.5, y0 - 0.8, '0/0', ha='right', va='top', fontsize=6)
    for xr, yr in [(0, -2.5), (-SW_C[0], SW_C[1]), (-LED_C[0], LED_C[1])]:
        ax.plot([xr], [yr], 'k+', ms=5, mew=0.6)
    for n in NOTCHES:
        ax.text(-n[0], n[1], 'R2,65', fontsize=5, ha='center', va='center')
    ax.text(-PCB_W / 2 + 1, -PCB_H / 2 + 1.0, 'F.Cu, Ansicht von VORN\n(Display, Taster)', fontsize=6, va='bottom')


def coord_table():
    """Bauteilpositionen, Ansicht von vorn, Ursprung linke untere Platinenecke (KiCad-Oberseite)."""
    f = lambda x, y: (-x + PCB_W / 2, y + PCB_H / 2)
    rows = [
        ('J1 Display-Leiste, Pin VCC', *f(J1_X[6], J1_Y), 'vorn, THT, links'),
        ('J1 Display-Leiste, Pin RST', *f(J1_X[0], J1_Y), 'rechts'),
        ('Display-Mitte', *f(0, -2.5), 'Ø38'),
        ('SW1 Mitte', *f(*SW_C), 'vorn, THT'),
        ('LED1 SK6812 5050 Mitte (Lichtleiter)', *f(*LED_C), 'vorn, SMD'),
        ('U1 SuperMini Mitte', *f((MOD_BODY.bounds[0] + MOD_BODY.bounds[2]) / 2, (X_TOP_Y + X_BOT_Y) / 2), 'hinten, THT'),
        ('U1 Pin 1 (5V, obere Reihe)', *f(XP[0], X_TOP_Y), 'hinten, THT'),
        ('J2 SCD30, Pin VIN', *f(*J2_XY[0]), 'hinten, THT'),
        ('D1 Anode (liegend, Raster 7,62)', *f(*D1_A), 'hinten, THT'),
        ('D1 Kathode', *f(*D1_K), 'hinten, THT'),
        ('R1 Pin 1 (liegend, Raster 10,16)', *f(*R1_A), 'hinten, THT'),
        ('R1 Pin 2', *f(*R1_B), 'hinten, THT'),
        ('Ausschnitt Schraube 1', *f(*NOTCHES[0]), 'R 2,65'),
        ('Ausschnitt Schraube 2', *f(*NOTCHES[1]), 'R 2,65'),
    ]
    return rows


def main():
    errs, mind, conn, items, pours = drc()
    nv = len(VIAS)
    print('DRC: kleinster Abstand verschiedener Netze %.2f mm (Regel %.2f), %d Vias' % (mind, CLR, nv))
    print('Netze:', ', '.join('%s=%d' % (k, v) for k, v in sorted(conn.items())))
    print('\n'.join(errs) if errs else 'DRC OK: keine Verletzungen')

    fig, axs = plt.subplots(1, 2, figsize=(16, 11))
    draw_back(axs[0], items, pours)
    axs[0].set_title('B.Cu (Rückseite), Ansicht von HINTEN', fontsize=11)
    draw_front(axs[1], items, pours)
    axs[1].set_title('F.Cu (Vorderseite), Ansicht von VORN', fontsize=11)
    for a in axs:
        a.set_aspect('equal')
        a.set_xlim(-30, 26)
        a.set_ylim(-33, 32)
        a.grid(alpha=0.15)
        a.tick_params(labelsize=7)
    from matplotlib.lines import Line2D
    leg = [Line2D([0], [0], color=c, lw=4, label=n) for n, c in
           [('GND / Massefläche (beide Lagen)', NETCOL['GND']), ('3V3', NETCOL['3V3']), ('5V / VDD-LED', NETCOL['5V']),
            ('SPI Display + RST', NETCOL['SCK']), ('I²C SCD30', NETCOL['SDA']), ('Taster', NETCOL['BTN']),
            ('LED-Daten', NETCOL['DIN'])]]
    axs[0].legend(handles=leg, loc='lower left', fontsize=7, bbox_to_anchor=(0.0, -0.12), ncol=4, frameon=False)
    fig.suptitle('Trägerplatine CO₂-Rundanzeige kompakt – 44 × 56 mm, 1,6 mm FR4, ZWEILAGIG   '
                 '(DRC: min. %.2f mm, %d Vias, %s)' % (mind, nv, 'OK' if not errs else '%d Fehler' % len(errs)), fontsize=12)
    fig.tight_layout()
    fig.savefig('platine_layout.png', dpi=160)

    for r in coord_table():
        print('  %-34s X %6.2f  Y %6.2f  %s' % r)


if __name__ == '__main__':
    main()
