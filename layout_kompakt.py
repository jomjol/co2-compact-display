#!/usr/bin/env python3
"""
Kompakt-Variante: ESP32-C3 SuperMini + GC9A01 + SCD30 auf einer gemeinsamen Traegerplatine.
Konzeptgeometrie mit 2D/2.5D-Kollisionspruefung und bemasster Zeichnung.

Koordinaten (zusammengebaut, mm):
  x = rechts, y = oben (Blick von vorn), z = nach hinten, Frontflaeche z = 0.
  Ursprung = Mitte der Traegerplatine.
Alle Bauteilmasse sind Annahmen -> vor der Konstruktion nachmessen.
Benoetigt: pip install shapely matplotlib
"""
import math
from shapely.geometry import box, Point
from shapely.ops import unary_union
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPoly, FancyBboxPatch

# ============================== PARAMETER ==============================
# Gehaeuse
WALL      = 1.6     # Seitenwand
FRONT_T   = 1.2     # Frontplatte
BACK_T    = 1.6     # Rueckdeckel
CLEAR     = 0.3     # Spiel Platine/Wand
R_OUT     = 4.0     # Eckradius aussen

# Traegerplatine (einlagig, 1.6 mm, Kupfer auf der Rueckseite)
PCB_W, PCB_H, PCB_T = 44.0, 56.0, 1.6

# Display GC9A01 (um 180 Grad gedreht: Fahne zeigt nach OBEN, Software: rotation 180)
DISP_D    = 38.0    # gemessen
DISP_CY   = -2.5
DISP_T    = 3.3     # wirksame Dicke im Stapel: gemessen waren 3,8, beim Probeaufbau blieben aber 0,5 mm Spalt zur Front (05.12.2026)
TAB_W     = 23.0    # gemessen
TAB_LEN   = 7.5     # gemessen: Fahne ragt 7,5 mm ueber den Kreis hinaus (Oberkante bei y = 24,0)
HDR_Y     = 21.5    # Stiftleisten-Reihe (7 Pins, 2.54 mm), 2,5 mm vor dem Fahnenende
DISP_GAP  = 2.6     # gemessen: Abstand Display-Rueckseite / Traegerplatine an der Loetfahne (Stiftleiste)
SPACER    = 2.5     # Kunststoffkoerper der Stiftleiste SuperMini/SCD30 = Abstand Modul/Traegerplatine
WIN_D     = 33.0    # sichtbares Fenster (Display sichtbar 33,9 gemessen -> Rand liegt 0,45 mm rundum innen auf)
DISP_CLEAR = 1.6   # Spiel in der Ringtasche (Durchmesser; 0,8 mm je Seite, Fertigungs-/Bestueckungstoleranz)
RING_TAB_CLEAR = 1.0   # Fahnenaussparung im Ring: Breite = TAB_W + dieser Wert (0,5 mm je Seite)
RING_WALL  = 1.2
RING_H    = 3.0     # Fuehrungsring um das Display (Hoehe ab Frontinnenseite)

# Bedienelemente vorn (THT-Taster 6x6, 7 mm hoch, mit separat gedrucktem Druckknopf; SK6812-5050-LED als SMD auf der Vorderseite)
BTN_X, BTN_Y, BTN_S, BTN_H = -15.5, 20.0, 6.0, 7.0
LED_X, LED_Y = 18.0, 24.0                  # LED-Mitte = Lichtleiter (entspricht LED_C der Platine, von vorn gesehen)
LED_STRIP = (5.0, 5.0)                     # SK6812 5050 (SMD auf der Vorderseite), Koerper 5,0 x 5,0 mm
LED_STACK = 1.6                            # Hoehe der LED
LED_YB = LED_Y - 2.5
SKIN = 0.6

# ESP32-C3 SuperMini (22.52 x 18 x 4.5), THT auf Stiftleiste, Bauteilseite nach hinten, USB-C nach rechts
X_L, X_W, X_T = 22.52, 18.0, 4.1       # X_T = Modulplatine + USB-C-Buchse; Oberkante 6,6 mm ueber der Platinenrueckseite
X_STAND = 2.5                          # Kunststoffkoerper der Stiftleiste = Abstand Modul/Traegerplatine
X_X0, X_Y0 = 22.0 - X_L, -0.12         # linke untere Ecke (Ansicht von vorn), USB-Ende buendig mit dem Platinenrand
USB_CZ = 5.0                           # gemessen: USB-C-Mitte 5,0 mm ueber der Platinenrueckseite
USB_OVER = 0.7                         # Buchse ragt ueber die Modulkante (Annahme)
X_ROWS_Y = (1.26, 16.5)                # Lochreihen (platine.py: X_BOT_Y, X_TOP_Y)
X_PIN1 = 2.37                          # Abstand Pin 1 zur USB-Kante (Annahme, nachmessen)
# Diode D1 1N4007 (DO-41) LIEGEND auf der Rueckseite: Koerper 5,0 mm lang, Ø 2,7 mm, Raster 7,62 mm (Mitte von vorn: x = +9,09)
D1_X, D1_Y, D1_L, D1_D = 9.09, 25.0, 5.0, 2.7
D1_H = D1_D
# Widerstand R1 330R bedrahtet 1/4 W LIEGEND: Koerper 6,3 mm lang, Ø 2,3 mm, Raster 10,16 mm (Mitte von vorn: x = -3,08)
R1_X, R1_Y, R1_L, R1_D = -3.08, 25.0, 6.3, 2.3
R1_H = R1_D

# SCD30 (35 x 23 x 7), Sensorseite nach hinten, ganz unten (kuehlste Zone)
S_L, S_W, S_T = 35.0, 23.0, 7.0
S_Y0 = -27.5
S_GAP = SPACER              # SCD30 sitzt wie Display und SuperMini auf einer Standard-Stiftleiste (Kunststoffkoerper 2,5 mm = Abstandshalter)
AIR_BACK = 1.0              # Luftspalt hinter dem SCD30 (hoechstes Bauteil, 9,5 mm ueber der Platinenrueckseite)

# Schrauben: 2x M2 diagonal in Eckdomen, Platine mit Eckausschnitten
BOSS_R = 2.25
BOSSES = [(-20.3, 26.3), (20.3, -26.3)]   # mit der Wand verschmolzen
NOTCH_R = BOSS_R + 0.4
# Trennsteg (Rueckdeckel) zwischen Modul und SCD30
RIB_Y, RIB_T = -2.25, 1.2
# =======================================================================

# ---------------- abgeleitete Masse ----------------
IN_W, IN_H = PCB_W + 2 * CLEAR, PCB_H + 2 * CLEAR
OUT_W, OUT_H = IN_W + 2 * WALL, IN_H + 2 * WALL
Z_DISP0 = FRONT_T
Z_DISP1 = Z_DISP0 + DISP_T
Z_PCB0 = Z_DISP1 + DISP_GAP
Z_PCB1 = Z_PCB0 + PCB_T
Z_X0 = Z_PCB1 + X_STAND
Z_X1 = Z_X0 + X_T
Z_S0 = Z_PCB1 + S_GAP
Z_S1 = Z_S0 + S_T
Z_BACK0 = Z_S1 + AIR_BACK
TOTAL_D = Z_BACK0 + BACK_T
USB_Z = Z_PCB1 + USB_CZ   # Mitte USB-C (gemessen 5,0 mm ueber der Platinenrueckseite)


def disp_shape():
    c = Point(0, DISP_CY).buffer(DISP_D / 2, 128)
    tab = box(-TAB_W / 2, DISP_CY + DISP_D / 2 - 6, TAB_W / 2, DISP_CY + DISP_D / 2 + TAB_LEN)
    return c.union(tab)


def pcb_shape():
    p = box(-PCB_W / 2, -PCB_H / 2, PCB_W / 2, PCB_H / 2)
    return p.difference(unary_union([Point(b).buffer(NOTCH_R, 64) for b in BOSSES]))


# Bauteile: Name -> (2D-Form, z0, z1)
def parts():
    P = {}
    P['Display'] = (disp_shape(), Z_DISP0, Z_DISP1)
    P['Stiftleiste Display'] = (box(-9, HDR_Y - 1.25, 9, HDR_Y + 1.25), Z_DISP1, Z_PCB0)
    P['Displaypins hinten'] = (box(-8.2, HDR_Y - 0.6, 8.2, HDR_Y + 0.6), Z_PCB1, Z_PCB1 + 2.0)
    P['Taster'] = (box(BTN_X - BTN_S / 2, BTN_Y - BTN_S / 2, BTN_X + BTN_S / 2, BTN_Y + BTN_S / 2),
                   Z_PCB0 - BTN_H, Z_PCB0)
    P['Tasterbeine hinten'] = (box(BTN_X - 3.6, BTN_Y - 2.6, BTN_X + 3.6, BTN_Y + 2.6), Z_PCB1, Z_PCB1 + 1.5)
    P['Lichtleiter LED'] = (Point(LED_X, LED_Y).buffer(2.5, 64), SKIN, Z_PCB0 - LED_STACK)
    P['LED SK6812 (vorn)'] = (box(LED_X - LED_STRIP[0] / 2, LED_YB, LED_X + LED_STRIP[0] / 2, LED_YB + LED_STRIP[1]),
                                Z_PCB0 - LED_STACK, Z_PCB0)
    P['XIAO ESP32-C3'] = (box(X_X0, X_Y0, X_X0 + X_L + USB_OVER, X_Y0 + X_W), Z_X0, Z_X1)
    for k, yr in enumerate(X_ROWS_Y):
        P['Stiftleiste Modul %d' % (k + 1)] = (box(22.0 - X_PIN1 - 7 * 2.54 - 1.27, yr - 1.27, 22.0 - X_PIN1 + 1.27, yr + 1.27),
                                               Z_PCB1, Z_X0)
    P['Diode D1 1N4007'] = (box(D1_X - D1_L / 2, D1_Y - D1_D / 2, D1_X + D1_L / 2, D1_Y + D1_D / 2), Z_PCB1, Z_PCB1 + D1_H)
    P['Widerstand R1'] = (box(R1_X - R1_L / 2, R1_Y - R1_D / 2, R1_X + R1_L / 2, R1_Y + R1_D / 2), Z_PCB1, Z_PCB1 + R1_H)
    P['SCD30'] = (box(-S_L / 2, S_Y0, S_L / 2, S_Y0 + S_W), Z_S0, Z_S1)
    P['Trennsteg'] = (box(-IN_W / 2, RIB_Y - RIB_T / 2, IN_W / 2, RIB_Y + RIB_T / 2), Z_PCB1 + 0.3, Z_BACK0)
    return P


def housing_fixed():
    """Gehaeuseteile, die Bauteile nicht schneiden duerfen."""
    H = {}
    for i, b in enumerate(BOSSES):
        H['Schraubdom %d' % (i + 1)] = (Point(b).buffer(BOSS_R, 64), FRONT_T, Z_BACK0)
    H['Traegerplatine'] = (pcb_shape(), Z_PCB0, Z_PCB1)
    pocket = DISP_D / 2 + DISP_CLEAR / 2
    ring = Point(0, DISP_CY).buffer(pocket + RING_WALL, 128).difference(Point(0, DISP_CY).buffer(pocket, 128))
    ring = ring.difference(box(-TAB_W / 2 - RING_TAB_CLEAR / 2, DISP_CY, TAB_W / 2 + RING_TAB_CLEAR / 2, 99))  # Luecke fuer die Fahne
    H['Ringtasche Display'] = (ring, FRONT_T, FRONT_T + RING_H)
    return H


def zov(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0) > 1e-6


def check():
    P, H = parts(), housing_fixed()
    inner = box(-IN_W / 2, -IN_H / 2, IN_W / 2, IN_H / 2)
    res, ok = [], True
    allp = list(P.items())
    # Bauteile untereinander (ohne bewusste Kontakte: Stiftleiste/Display, Pins/Platine usw.)
    skip = {frozenset(s) for s in [('Display', 'Stiftleiste Display'), ('Trennsteg', 'Displaypins hinten'),
                                   ('Stiftleiste Modul 1', 'XIAO ESP32-C3'), ('Stiftleiste Modul 2', 'XIAO ESP32-C3')]}
    for i in range(len(allp)):
        for j in range(i + 1, len(allp)):
            (n1, (s1, a0, a1)), (n2, (s2, b0, b1)) = allp[i], allp[j]
            if frozenset((n1, n2)) in skip or not zov(a0, a1, b0, b1):
                continue
            ar = s1.intersection(s2).area
            if ar > 0.01:
                ok = False
                res.append('KOLLISION  %-20s / %-20s  %.2f mm2' % (n1, n2, ar))
    for n1, (s1, a0, a1) in P.items():
        for n2, (s2, b0, b1) in H.items():
            if n2 == 'Traegerplatine':
                continue
            if zov(a0, a1, b0, b1) and s1.intersection(s2).area > 0.01:
                ok = False
                res.append('KOLLISION  %-20s / %-20s' % (n1, n2))
        # innerhalb des Innenraums (USB ragt bewusst in die Wandoeffnung)
        if n1 != 'XIAO ESP32-C3' and not s1.buffer(-0.01).within(inner):
            ok = False
            res.append('KOLLISION  %-20s ragt in die Wand' % n1)
    # Mindestabstaende
    d = {
        'Taster - Schraubdom': P['Taster'][0].distance(H['Schraubdom 1'][0]),
        'Tasterpads - Platinenausschnitt': unary_union([Point(BTN_X + sx * 3.25, BTN_Y + sy * 2.25).buffer(0.9)
                                                        for sx in (-1, 1) for sy in (-1, 1)]).distance(
                                                        Point(BOSSES[0]).buffer(NOTCH_R)),
        'SCD30 - Schraubdom': P['SCD30'][0].distance(H['Schraubdom 2'][0]),
        'Taster - Displayfahne': P['Taster'][0].distance(P['Display'][0]),
        'Taster - Ringtasche': P['Taster'][0].distance(H['Ringtasche Display'][0]),
        'Display - Ringtasche': P['Display'][0].distance(H['Ringtasche Display'][0]),
        'LED - Displayfahne': P['LED SK6812 (vorn)'][0].distance(P['Display'][0]),
        'LED - Ringtasche': P['LED SK6812 (vorn)'][0].distance(H['Ringtasche Display'][0]),
        'Lichtleiter - Ringtasche': P['Lichtleiter LED'][0].distance(H['Ringtasche Display'][0]),
        'Displaypins - SuperMini': P['Displaypins hinten'][0].distance(P['XIAO ESP32-C3'][0]),
        'SuperMini - SCD30 (Luftspalt)': P['XIAO ESP32-C3'][0].distance(P['SCD30'][0]),
        'D1 - SuperMini': P['Diode D1 1N4007'][0].distance(P['XIAO ESP32-C3'][0]),
        'D1 - Innenwand (oben)': IN_H / 2 - (D1_Y + D1_D / 2),
        'Deckel - Modul (z)': Z_BACK0 - Z_X1,
        'Deckel - D1 (z)': Z_BACK0 - (Z_PCB1 + D1_H),
        'R1 - SuperMini': P['Widerstand R1'][0].distance(P['XIAO ESP32-C3'][0]),
        'R1 - D1': P['Widerstand R1'][0].distance(P['Diode D1 1N4007'][0]),
        'R1 - Innenwand (oben)': IN_H / 2 - (R1_Y + R1_D / 2),
        'Deckel - R1 (z)': Z_BACK0 - (Z_PCB1 + R1_H),
    }
    return ok, res, d


# ---------------- Zeichnung ----------------
def rrect(ax, w, h, r, cx=0, cy=0, **kw):
    ax.add_patch(FancyBboxPatch((cx - w / 2 + r, cy - h / 2 + r), w - 2 * r, h - 2 * r,
                                boxstyle='round,pad=%g' % r, **kw))


def poly(ax, shp, mirror=False, **kw):
    geoms = getattr(shp, 'geoms', [shp])
    for g in geoms:
        xy = [(-x if mirror else x, y) for x, y in g.exterior.coords]
        ax.add_patch(MplPoly(xy, closed=True, **kw))


def dim(ax, p0, p1, txt, off=(0, 0), **kw):
    ax.annotate('', xy=p1, xytext=p0, arrowprops=dict(arrowstyle='<->', lw=0.8, color='k'))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, ha='center', va='center',
            fontsize=8, bbox=dict(fc='white', ec='none', pad=0.5), **kw)


def draw(path):
    P = parts()
    fig, axs = plt.subplots(1, 3, figsize=(17, 8.2), gridspec_kw=dict(width_ratios=[1, 1, 0.75]))
    C = dict(disp='#7fc97f', x='#6baed6', s='#fdae6b', btn='#e377c2', led='#ffd92f', pcb='#c7e9c0',
             wall='#bbbbbb')

    # ---- 1) Ansicht von vorn
    ax = axs[0]
    rrect(ax, OUT_W, OUT_H, R_OUT, fc='#eeeeee', ec='k', lw=1.2)
    poly(ax, P['Display'][0], fc='none', ec='#2ca02c', ls='--', lw=0.9)
    ax.add_patch(plt.Circle((0, DISP_CY), WIN_D / 2, fc='#222222', ec='k'))
    ax.add_patch(plt.Circle((BTN_X, BTN_Y), 4.5, fc='none', ec='k', lw=0.8))
    ax.add_patch(plt.Circle((BTN_X, BTN_Y), 3.0, fc='#dddddd', ec='k', lw=0.6))
    ax.add_patch(plt.Circle((LED_X, LED_Y), 2.5, fc=C['led'], ec='k', lw=0.6))
    for b in BOSSES:
        ax.add_patch(plt.Circle(b, BOSS_R, fc='none', ec='#888', ls=':', lw=0.8))
    ax.text(BTN_X, BTN_Y - 6, 'Taster\n(buendig)', ha='center', va='top', fontsize=7)
    ax.text(LED_X, LED_Y - 6, 'LED\n(Lichtleiter)', ha='center', va='top', fontsize=7)
    ax.text(0, DISP_CY, 'Fenster Ø%.1f' % WIN_D, color='w', ha='center', va='center', fontsize=9)
    dim(ax, (-OUT_W / 2, -OUT_H / 2 - 4), (OUT_W / 2, -OUT_H / 2 - 4), '%.1f' % OUT_W)
    dim(ax, (-OUT_W / 2 - 4, -OUT_H / 2), (-OUT_W / 2 - 4, OUT_H / 2), '%.1f' % OUT_H, off=(-0.5, 0))
    for k in range(5):  # Lueftung unten (Bodenwand) angedeutet
        x = -8 + 4 * k
        ax.plot([x, x], [-OUT_H / 2, -OUT_H / 2 + 0.01], lw=0)
    ax.set_title('Ansicht von vorn (Display-Fahne oben, rotation: 180)', fontsize=10)

    # ---- 2) Traegerplatine, Ansicht von HINTEN (Kupferseite, gespiegelt)
    ax = axs[1]
    rrect(ax, IN_W, IN_H, max(R_OUT - WALL, 0.5), fc='none', ec='#999', lw=0.8, ls='--')
    poly(ax, pcb_shape(), mirror=True, fc=C['pcb'], ec='k', lw=1)
    poly(ax, P['SCD30'][0], mirror=True, fc=C['s'], ec='k', alpha=0.9)
    poly(ax, P['XIAO ESP32-C3'][0], mirror=True, fc=C['x'], ec='k', alpha=0.9)
    poly(ax, P['Trennsteg'][0], mirror=True, fc='#999', ec='k', alpha=0.6)
    for b in BOSSES:
        ax.add_patch(plt.Circle((-b[0], b[1]), BOSS_R, fc='#aaa', ec='k'))
    # Displaypins (Reihenfolge von hinten gesehen; von vorn: VCC GND SCL SDA DC CS RST)
    dn = ['RST', 'CS', 'DC', 'SDA', 'SCL', 'GND', 'VCC']
    for i, n in enumerate(dn):
        x = -7.62 + 2.54 * i
        ax.add_patch(plt.Circle((x, HDR_Y), 0.6, fc='k'))
        ax.text(x, HDR_Y + 1.3, n, ha='center', va='bottom', fontsize=6, rotation=90)
    # Tasterbeine
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax.add_patch(plt.Circle((-(BTN_X + sx * 3.25), BTN_Y + sy * 2.25), 0.5, fc='k'))
    ax.text(-BTN_X, BTN_Y, 'Taster', ha='center', va='center', fontsize=7)
    ax.text(-LED_X, LED_Y - 3.2, 'LED1 SK6812\n(SMD, vorn)', ha='center', va='top', fontsize=5.5)
    # XIAO-Pads (von hinten gesehen; USB links)
    xc = -(X_X0 + X_L / 2)
    top = ['5V', 'GND', '3V3', 'G4', 'G3', 'G2', 'G1', 'G0']
    bot = ['G5', 'G6', 'G7', 'G8', 'G9', 'G10', 'G20', 'G21']
    for i in range(8):
        x = -22.0 + X_PIN1 + 2.54 * i
        ax.add_patch(plt.Circle((x, X_ROWS_Y[1]), 0.5, fc='k'))
        ax.add_patch(plt.Circle((x, X_ROWS_Y[0]), 0.5, fc='k'))
        ax.text(x, X_ROWS_Y[1] - 1.0, top[i], ha='center', va='top', fontsize=5.5, rotation=90)
        ax.text(x, X_ROWS_Y[0] + 1.0, bot[i], ha='center', va='bottom', fontsize=5.5, rotation=90)
    poly(ax, P['Diode D1 1N4007'][0], mirror=True, fc='#555555', ec='k')
    ax.text(-D1_X, D1_Y, 'D1', ha='center', va='center', fontsize=5.5)
    poly(ax, P['Widerstand R1'][0], mirror=True, fc='#d9a066', ec='k')
    ax.text(-R1_X, R1_Y, 'R1', ha='center', va='center', fontsize=5.5)
    ax.text(xc, X_Y0 + X_W / 2, 'ESP32-C3\nSuperMini', ha='center', va='center', fontsize=8, weight='bold')
    ax.annotate('USB-C', xy=(-(X_X0 + X_L + USB_OVER), X_Y0 + X_W / 2), xytext=(-PCB_W / 2 - 6, X_Y0 + X_W / 2),
                fontsize=7, ha='right', va='center', arrowprops=dict(arrowstyle='->', lw=0.7))
    # SCD30-Pins (Annahme: Reihe am Ende unter dem Modul)
    sn = ['VDD', 'GND', 'SCL', 'SDA', 'RDY', 'PWM', 'SEL']
    for i, n in enumerate(sn):
        y = -7.0 - 2.54 * i
        ax.add_patch(plt.Circle((-15.6, y), 0.55, fc='k'))
        ax.text(-14.4, y, n, ha='left', va='center', fontsize=5.5)
    ax.text(3, S_Y0 + S_W / 2, 'SCD30\n(Sensorseite nach hinten)', ha='center', va='center', fontsize=8, weight='bold')
    ax.text(0, RIB_Y, 'Trennsteg + Frässchlitz', ha='center', va='center', fontsize=6.5)
    dim(ax, (-PCB_W / 2, -PCB_H / 2 - 3), (PCB_W / 2, -PCB_H / 2 - 3), 'Platine %.0f' % PCB_W)
    dim(ax, (PCB_W / 2 + 3, -PCB_H / 2), (PCB_W / 2 + 3, PCB_H / 2), '%.0f' % PCB_H, off=(0.5, 0))
    ax.set_title('Trägerplatine, Ansicht von HINTEN (Kupferseite, gespiegelt)', fontsize=10)

    # ---- 3) Schnitt (Seitenansicht y-z) bei x = +10
    ax = axs[2]
    zf = lambda z: z
    ax.add_patch(FancyBboxPatch((0, -OUT_H / 2), TOTAL_D, OUT_H, boxstyle='round,pad=0', fc='none', ec='k', lw=1.2))
    ax.add_patch(plt.Rectangle((0, -IN_H / 2), FRONT_T, IN_H, fc=C['wall'], ec='k', lw=0.5))
    ax.add_patch(plt.Rectangle((Z_BACK0, -OUT_H / 2), BACK_T, OUT_H, fc='#9ecae1', ec='k', lw=0.5))
    ax.add_patch(plt.Rectangle((0, IN_H / 2), Z_BACK0, WALL, fc=C['wall'], ec='k', lw=0.5))
    ax.add_patch(plt.Rectangle((0, -OUT_H / 2), Z_BACK0, WALL, fc=C['wall'], ec='k', lw=0.5))
    yd0, yd1 = DISP_CY - DISP_D / 2, DISP_CY + DISP_D / 2 + TAB_LEN
    ax.add_patch(plt.Rectangle((Z_DISP0, yd0), DISP_T, yd1 - yd0, fc=C['disp'], ec='k'))
    ax.add_patch(plt.Rectangle((Z_DISP1, HDR_Y - 1.25), DISP_GAP, 2.5, fc='#444', ec='k'))
    ax.add_patch(plt.Rectangle((Z_PCB0, -PCB_H / 2), PCB_T, PCB_H, fc='#31a354', ec='k'))
    ax.add_patch(plt.Rectangle((Z_PCB1, X_Y0), X_STAND, X_W, fc='#444', ec='k', alpha=0.6))
    ax.add_patch(plt.Rectangle((Z_X0, X_Y0), X_T, X_W, fc=C['x'], ec='k'))
    # D1 1N4007 liegend (Schnitt durch den Koerper): Querschnitt Ø 2,7 mm
    ax.add_patch(plt.Rectangle((Z_PCB1, D1_Y - D1_D / 2), D1_H, D1_D, fc='#2b2b2b', ec='k'))
    ax.add_patch(plt.Rectangle((Z_S0, S_Y0), S_T, S_W, fc=C['s'], ec='k'))
    ax.add_patch(plt.Rectangle((Z_PCB1 + 0.3, RIB_Y - RIB_T / 2), Z_BACK0 - Z_PCB1 - 0.3, RIB_T, fc='#9ecae1', ec='k'))
    ax.add_patch(plt.Rectangle((SKIN, LED_Y - 2.5), Z_PCB0 - LED_STACK - SKIN, 5, fc='#fff7bc', ec='k', ls='--'))
    ax.add_patch(plt.Rectangle((Z_PCB0 - LED_STACK, LED_YB), LED_STACK, LED_STRIP[1], fc=C['led'], ec='k', lw=0.6))   # LED (x = 15,5..20,5, hinter dem Schnitt)
    for z, lab in [(FRONT_T, 'Front %.1f' % FRONT_T), (Z_DISP1, 'Display %.1f' % DISP_T),
                   (Z_PCB0, 'Leiste %.1f' % DISP_GAP), (Z_PCB1, 'Platine %.1f' % PCB_T), (Z_X0, 'Leiste %.1f' % X_STAND),
                   (Z_S1, 'SCD30 %.0f+%.0f' % (S_GAP, S_T)), (TOTAL_D, 'Deckel %.1f' % BACK_T)]:
        ax.plot([z, z], [OUT_H / 2 + 1, OUT_H / 2 + 3], color='k', lw=0.5)
    dim(ax, (0, OUT_H / 2 + 4), (TOTAL_D, OUT_H / 2 + 4), 'Tiefe %.1f' % TOTAL_D)
    ax.text(Z_X1 + 0.5, X_Y0 + X_W / 2, 'SuperMini', fontsize=7, va='center')
    # R1 330R liegend (liegt bei x = -6,2 ... 0,1, hinter dem Schnitt): Querschnitt Ø 2,3 mm
    ax.add_patch(plt.Rectangle((Z_PCB1, R1_Y - R1_D / 2), R1_H, R1_D, fc='#d9a066', ec='k', alpha=0.5, ls='--'))
    ax.text(Z_PCB1 + 3.4, R1_Y + 0.6, 'R1 330R liegend Ø2,3', fontsize=5.5, va='center')
    ax.text(Z_PCB1 + 3.4, D1_Y - 1.0, 'D1 1N4007 liegend Ø2,7', fontsize=5.5, va='center')
    ax.text(Z_PCB0 - LED_STACK / 2, LED_YB - 0.4, 'LED SK6812', fontsize=5.5, va='top', ha='center')
    ax.text((Z_S0 + Z_S1) / 2, S_Y0 + S_W / 2, 'SCD30', fontsize=7, rotation=90, ha='center', va='center')
    ax.text((Z_DISP0 + Z_DISP1) / 2, DISP_CY, 'Display', fontsize=7, rotation=90, ha='center', va='center')
    ax.text(SKIN + 0.3, LED_Y, 'Licht-\nleiter', fontsize=5.5, va='center')
    ax.annotate('Lüftung Deckel\n+ Bodenwand', xy=(TOTAL_D, S_Y0 + 8), xytext=(TOTAL_D + 2, S_Y0 + 3), fontsize=7,
                arrowprops=dict(arrowstyle='->', lw=0.7))
    ax.annotate('Lüftung oben\n(Kamin)', xy=(TOTAL_D - 6, OUT_H / 2), xytext=(TOTAL_D + 2, OUT_H / 2 - 6), fontsize=7,
                arrowprops=dict(arrowstyle='->', lw=0.7))
    ax.set_title('Schnitt seitlich (z nach hinten)', fontsize=10)

    for a in axs:
        a.set_aspect('equal')
        a.autoscale_view()
        a.grid(alpha=0.2)
    axs[0].set_xlim(-34, 30); axs[0].set_ylim(-38, 34)
    axs[1].set_xlim(-34, 30); axs[1].set_ylim(-38, 34)
    axs[2].set_xlim(-3, 35); axs[2].set_ylim(-38, 40)
    fig.suptitle('CO₂-Rundanzeige kompakt – %.1f × %.1f × %.1f mm (Original 61,6 × 83,6 × 25,0 mm)'
                 % (OUT_W, OUT_H, TOTAL_D), fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


if __name__ == '__main__':
    ok, res, d = check()
    print('Aussenmasse: %.1f x %.1f x %.1f mm (B x H x T)' % (OUT_W, OUT_H, TOTAL_D))
    vol = OUT_W * OUT_H * TOTAL_D / 1000
    print('Huellvolumen: %.1f cm3 (Original %.1f cm3, %.0f %%)' % (vol, 61.6 * 83.6 * 25 / 1000,
                                                                  100 * vol / (61.6 * 83.6 * 25 / 1000)))
    print('z-Stapel: Front %.1f | Display %.1f-%.1f | Platine %.1f-%.1f | Modul %.1f-%.1f | SCD30 %.1f-%.1f | Deckel %.1f-%.1f'
          % (FRONT_T, Z_DISP0, Z_DISP1, Z_PCB0, Z_PCB1, Z_X0, Z_X1, Z_S0, Z_S1, Z_BACK0, TOTAL_D))
    print('USB-C-Mitte z = %.1f mm' % USB_Z)
    for k, v in d.items():
        print('  Abstand %-26s %.2f mm' % (k, v))
    print('\n'.join(res) if res else '  keine Kollisionen')
    print('ERGEBNIS:', 'OK' if ok else 'KOLLISION')
    draw('kompakt_konzept.png')
