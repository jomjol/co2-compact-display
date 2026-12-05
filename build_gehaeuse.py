#!/usr/bin/env python3
"""
Gehaeuse der Kompakt-Variante (ESP32-C3 SuperMini + GC9A01 + SCD30 auf Traegerplatine 44 x 56 mm).

Fuenf Druckteile:
  kompakt_front.stl           Frontschale   (Frontseite liegt auf dem Druckbett), dunkles/undurchsichtiges Filament
  kompakt_rueck.stl           Rueckdeckel   (Aussenseite liegt auf dem Druckbett)
  kompakt_knopf.stl           Druckknopf    (ragt 1 mm ueber die Front, Oberseite liegt auf dem Druckbett)
  kompakt_lichtleiter.stl     Lichtleiter   (buendig in der Front, Flansch liegt auf dem Druckbett), transparent/natur
  kompakt_abstandshalter.stl  Display-Abstandshalter (loses Teil, wird zwischen Display und Platine geschoben)

Alle Bauteilmasse und Positionen kommen aus layout_kompakt.py (eine Quelle fuer Konzept und Gehaeuse).
Display (Luecke 2,6 mm), SuperMini und SCD30 (je 2,5 mm) sitzen auf Standard-Stiftleisten.

Koordinaten (Konstruktion): x = rechts, y = oben (Blick von vorn), z = nach hinten, Frontflaeche z = 0,
Ursprung = Mitte der Traegerplatine. Der Export spiegelt/dreht in das Druckkoordinatensystem (rechtshaendig).

Benoetigt: pip install manifold3d trimesh numpy shapely matplotlib
"""
import math
import os
import sys
from functools import reduce

import numpy as np
import trimesh
from manifold3d import Manifold as M, CrossSection as CS, JoinType
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_kompakt as L

# ============================== PARAMETER ==============================
SEG = 64
EPS = 0.01

# --- Schalen-Fuge (Falz): Aussenhaut der Schale bleibt stehen, Lippe des Deckels sitzt in der Innenhaelfte
WALL_OUT = 0.8       # aeussere Wandhaelfte am Falz (Rest = Falz)
LAP_D = 1.2          # Falztiefe
FIT_GAP = 0.15       # Spiel Deckel/Schale
CH_FRONT = 0.6       # Fase Frontkante (druckt ohne Elefantenfuss-Kante)
CH_BACK = 0.6        # Fase Deckelkante

# --- Display-Fenster (Fenster und Ringtasche aus layout_kompakt)
POCKET_D = L.DISP_D + L.DISP_CLEAR
RING_OD = POCKET_D + 2 * L.RING_WALL

# --- Schrauben: 2 x M2 x 18 selbstschneidend (Senkkopf), diagonal
PILOT_D = 1.7
PILOT_Z0 = 3.0       # Vorbohrung endet hier (Frontplatte bleibt geschlossen)
THRU_D = 2.2
CSK_D = 4.4          # Senkung Ø an der Aussenseite
CSK_H = 1.1

# --- LED (SMD 5050 vorn auf der Platine): Lichtkanal mit dicken Waenden + buendiger Lichtleiter (eigenes Teil)
LED_H = 1.6          # Bauhoehe der LED ueber der Platine (SK6812 5050 SMD; Streifenstueck mit Klebefolie: 2,6)
LED_TUBE_OD = 8.0    # Kanalwand 1,9 mm: haelt das Licht im Kanal (bei dunklem Filament)
LED_HOLE_D = 4.2     # Bohrung durch Front und Kanal
PIPE_D = 3.6         # Lichtleiter (0,3 mm Spiel je Seite zur Bohrung Ø 4,2; gedruckte Loecher werden kleiner)
PIPE_FL_D = 6.4      # Flansch: sitzt hinter dem Kanalende, begrenzt die Tiefe und streut das Licht
PIPE_FL_T = 0.8
PIPE_FL_GAP = 0.25   # Luft zwischen Flansch und LED

# --- Taster 6x6 THT (Gesamthoehe ab Platine inkl. Stoessel) und buendiger Druckknopf
BTN_H = 7.0          # <-- Tact-Switch-Hoehe ab Plattenoberflaeche bis Stoesselende in mm (4,3 ... 7,1 moeglich; 8 mm geht nicht)
SW_BODY_H = 3.5      # Gehaeuse des Tasters
PLUNGER_D = 3.5      # Stoessel
BOSS_D = 7.2         # Fuehrungsbund hinter der Front (rechts bleibt 0,4 mm Luft zur Displayfahne)
BOSS_T = 0.7         # Dicke des Bundes (Fuehrungslaenge insgesamt Front + Bund = 1,9 mm; Haltebund bleibt 1 mm vor dem Tastergehaeuse)
PROTRUDE = 1.0       # Knopf ragt so weit ueber die Frontseite hinaus (Oberseite bei z = -PROTRUDE)
STEM_D = 5.2         # Knopf
HOLE_D = 5.9         # Loch in Front und Bund (0,35 mm Spiel je Seite; gedruckte Loecher werden ca. 0,1-0,2 mm kleiner)
PLUG_CH = 0.3        # Fase an der Knopfoberseite
FL_D = 6.6           # Haltebund am Knopf (hinter dem Fuehrungsbund)
FL_H = 1.0           # Hoehe Haltebund inkl. 45-Grad-Fase
BORE_D = 4.2         # Bohrung im Knopf ueber den Stoessel (0,35 mm Spiel je Seite)
FREE = 0.5           # Leerweg Knopf -> Stoessel im Ruhezustand (nimmt Hoehentoleranzen auf, Knopf liegt nie unter Vorspannung)
SW_TRAVEL = 0.35     # Schaltweg des Tasters inkl. Reserve
MIN_SOLID = 0.55     # Mindestdicke Knopfmaterial ueber der Bohrung (0,6 = 3 Schichten a 0,2 mm)

# --- Lueftung (SCD30-Zone unten: Boden, Seiten, Deckel; ESP-Zone: Oberseite)
VENT_W = 1.4
VENT_Z0 = L.Z_PCB1 + 2.5                 # unterhalb des Falzes enden (Rest der Wand bleibt stehen)
VENT_Z1 = L.Z_BACK0 - 1.2 - 0.7

# --- Im Deckel: ein starrer Anschlagpfosten hinter dem Taster, drei innenliegende Blattfedern
POST_D = 3.0
STOP_GAP = 0.2       # Luft Anschlagpfosten -> Platine (so weit gibt die Platine beim Tastendruck nach)
STOP_POST = (L.BTN_X, L.BTN_Y)
# Blattfeder = 45 Grad schraeg vom Deckelboden zur Platine (druckt ohne Stuetzen, Rueckseite bleibt geschlossen)
# x, y = Kontaktpunkt an der Platine (ungespannt); Achse und Richtung vom Fuss zur Spitze
SPRINGS = [(19.5, 25.2, 'x', 1), (19.8, -12.0, 'y', 1), (-19.8, -12.0, 'y', 1)]
SPRING_W = 3.5       # Breite
SPRING_T = 0.9       # Dicke senkrecht zur Feder (2 Bahnen)
SPRING_PRE = 0.5     # Vorspannung: Spitze steht im freien Zustand so weit in der Platinenebene
SPRING_E = 2000.0    # E-Modul PETG in MPa (nur fuer die Kraftangabe)

# --- Frontstuetzen (Pfosten von der Frontinnenseite bis kurz vor die Platinenvorderseite)
FPOST_D = 3.0
FPOST_GAP = 0.2      # die Federn druecken das Display an die Front; die Pfosten sind nur Anschlag
FPOSTS = [(-3.0, 26.8), (21.0, 9.0), (-21.0, 10.0), (-21.0, -24.5), (19.0, -19.0)]   # die drei Randpfosten verschmelzen mit der Wand

# --- Display-Abstandshalter (loses Teil zwischen Display-Rueckseite und Platine, Bogen am Rand der unteren Haelfte)
SP_R0, SP_R1 = 16.0, 18.6          # Innen-/Aussenradius des Bogens (um die Displaymitte); Annahme: im Bereich r > 16 keine Bauteile
SP_A0, SP_A1 = 200.0, 340.0        # Winkelbereich (0 Grad = rechts, 270 = unten)
SP_T = L.DISP_GAP - 0.1            # Dicke (0,05 mm Luft je Seite)
SP_TAB_W = 7.0                     # Griffzunge unten
SP_TAB_END = -26.0                 # y-Ende der Griffzunge
# =======================================================================

# ---------------- abgeleitete Masse ----------------
W_IN, H_IN, W_OUT, H_OUT = L.IN_W, L.IN_H, L.OUT_W, L.OUT_H
R_IN = 0.8           # Innenradius der Ecken: klein, damit die Platinenecken (scharfkantig, 0,3 mm Spiel) hineinpassen
Z_BACK0, TOTAL_D = L.Z_BACK0, L.TOTAL_D
FRONT_T = L.FRONT_T
USB_Y = L.X_Y0 + L.X_W / 2
USB_W, USB_H, USB_R = 12.5, 7.0, 1.2     # Ausschnitt fuer Stecker mit Knickschutz, Mitte = L.USB_Z (5,0 mm ueber der Platinenrueckseite)

# Knopf: Ruhelage (Haltebund liegt an der Rueckseite des Fuehrungsbundes an), Oberseite bei z = -PROTRUDE
Z_BOSS = FRONT_T + BOSS_T                           # Rueckseite des Fuehrungsbundes
PLUNGER_TOP = L.Z_PCB0 - BTN_H                      # Stoesselspitze
Z_CONTACT = PLUNGER_TOP - FREE                      # Boden der Knopfbohrung (Ruhelage)
CONE_H = (FL_D - STEM_D) / 2                        # 45-Grad-Fase unter dem Bund
Z_FL0 = Z_BOSS + 0.03 - (HOLE_D - STEM_D) / 2       # Fase beginnt so, dass sie das Loch genau an der Rueckseite beruehrt
Z_FL1 = Z_FL0 + FL_H
BTN_H_MAX = L.Z_PCB0 - FREE - (MIN_SOLID - PROTRUDE)
if Z_CONTACT + PROTRUDE < MIN_SOLID:
    raise ValueError('Taster %.1f mm zu hoch: ueber der Knopfbohrung blieben nur %.1f mm Material (min. %.1f). Maximal %.1f mm.'
                     % (BTN_H, Z_CONTACT + PROTRUDE, MIN_SOLID, BTN_H_MAX))
if Z_FL1 + FREE + SW_TRAVEL > L.Z_PCB0 - SW_BODY_H:
    raise ValueError('Haltebund schlaegt vor dem Schaltpunkt am Tastergehaeuse an')

# LED-Lichtkanal: Kanal endet vor dem Flansch des Lichtleiters, der knapp ueber der LED liegt
LED_TOP = L.Z_PCB0 - LED_H
Z_PIPE_END = LED_TOP - PIPE_FL_GAP                  # Rueckseite des Flansches
Z_TE = Z_PIPE_END - PIPE_FL_T                       # Kanalende = Vorderseite des Flansches


# ---------------- Hilfsfunktionen ----------------
def rr(w, h, r, cx=0.0, cy=0.0):
    cs = CS.square([w, h], center=True)
    if r > 0:
        cs = cs.offset(-r, JoinType.Round, 2.0, SEG).offset(r, JoinType.Round, 2.0, SEG)
    return cs.translate([cx, cy])


def slab(cs, z0, z1):
    return M.extrude(cs, z1 - z0).translate([0, 0, z0])


def box(x0, x1, y0, y1, z0, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(x, y, z0, z1, r, r2=None):
    return M.cylinder(z1 - z0, r, r if r2 is None else r2, SEG).translate([x, y, z0])


def cyl_y(x, z, y0, y1, r):
    """Zylinder mit Achse in y."""
    return M.cylinder(y1 - y0, r, r, SEG).rotate([-90, 0, 0]).translate([x, y0, z])


def cyl_x(y, z, x0, x1, r):
    """Zylinder mit Achse in x."""
    return M.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, y, z])


def union(items):
    return reduce(lambda a, b: a + b, items)


def prism(w, h, r, z0, z1, ch_front=0.0, ch_back=0.0):
    """Rundeckiges Prisma mit optionalen 45-Grad-Fasen vorn (z0) und hinten (z1)."""
    parts = [slab(rr(w, h, r), z0 + ch_front, z1 - ch_back)]
    if ch_front > 0:
        a = slab(rr(w - 2 * ch_front, h - 2 * ch_front, max(r - ch_front, 0.5)), z0, z0 + EPS)
        b = slab(rr(w, h, r), z0 + ch_front, z0 + ch_front + EPS)
        parts.append(M.batch_hull([a, b]))
    if ch_back > 0:
        a = slab(rr(w, h, r), z1 - ch_back - EPS, z1 - ch_back)
        b = slab(rr(w - 2 * ch_back, h - 2 * ch_back, max(r - ch_back, 0.5)), z1 - EPS, z1)
        parts.append(M.batch_hull([a, b]))
    return union(parts)


def slot_y(x, z0, z1, w, ya, yb):
    """Langloch (Stadion) in z-Richtung, durch eine Wand in y-Richtung."""
    r = w / 2
    return M.batch_hull([cyl_y(x, z0 + r, ya, yb, r), cyl_y(x, z1 - r, ya, yb, r)])


def slot_x(y, z0, z1, w, xa, xb):
    r = w / 2
    return M.batch_hull([cyl_x(y, z0 + r, xa, xb, r), cyl_x(y, z1 - r, xa, xb, r)])


def slot_z(x, y0, y1, w, za, zb):
    """Langloch in y-Richtung, durch eine Platte in z-Richtung."""
    r = w / 2
    return M.batch_hull([cyl(x, y0 + r, za, zb, r), cyl(x, y1 - r, za, zb, r)])


def shapely_to_cs(poly):
    polys = getattr(poly, 'geoms', [poly])
    out = None
    for p in polys:
        p = orient(p, 1.0)
        c = CS([list(p.exterior.coords)[:-1]] + [list(h.coords)[:-1] for h in p.interiors])
        out = c if out is None else out + c
    return out


# ---------------- Frontschale ----------------
def build_shell():
    outer = prism(W_OUT, H_OUT, L.R_OUT, 0, Z_BACK0, ch_front=CH_FRONT)
    cavity = slab(rr(W_IN, H_IN, R_IN), FRONT_T, Z_BACK0 + 1)
    rebate = slab(rr(W_OUT - 2 * WALL_OUT, H_OUT - 2 * WALL_OUT, L.R_OUT - WALL_OUT), Z_BACK0 - LAP_D, Z_BACK0 + 1)
    shell = outer - cavity - rebate

    add = []
    # Ringtasche fuer das Display, offen zur Fahne (oben)
    pocket_r = POCKET_D / 2
    ring = cyl(0, L.DISP_CY, FRONT_T - EPS, FRONT_T + L.RING_H, RING_OD / 2) - cyl(0, L.DISP_CY, FRONT_T - 1, FRONT_T + L.RING_H + 1, pocket_r)
    ring = ring - box(-L.TAB_W / 2 - L.RING_TAB_CLEAR / 2, L.TAB_W / 2 + L.RING_TAB_CLEAR / 2, L.DISP_CY, L.DISP_CY + RING_OD, FRONT_T - 1, FRONT_T + L.RING_H + 1)
    add.append(ring)
    # Schraubdome (diagonal), laufen bis zur Trennebene
    for (bx, by) in L.BOSSES:
        add.append(cyl(bx, by, FRONT_T - EPS, Z_BACK0, L.BOSS_R))
    # Lichtkanal vor der LED: dicke Wand, endet knapp ueber der LED
    add.append(cyl(L.LED_X, L.LED_Y, FRONT_T - EPS, Z_TE, LED_TUBE_OD / 2))
    # Fuehrungsbund hinter dem Knopfloch (links/oben/unten frei, rechts 0,4 mm Luft zur Displayfahne)
    add.append(cyl(L.BTN_X, L.BTN_Y, FRONT_T - EPS, Z_BOSS, BOSS_D / 2))
    # Frontstuetzen: tragen die Platine von vorn (0,1 mm Luft)
    for (px, py) in FPOSTS:
        add.append(cyl(px, py, FRONT_T - EPS, L.Z_PCB0 - FPOST_GAP, FPOST_D / 2))
    shell = shell + union(add)

    cuts = []
    # Display-Fenster
    cuts.append(cyl(0, L.DISP_CY, -1, FRONT_T + 1, L.WIN_D / 2))
    # Knopfloch durch Front und Fuehrungsbund
    cuts.append(cyl(L.BTN_X, L.BTN_Y, -1, Z_BOSS + 1, HOLE_D / 2))
    # LED: Bohrung durch Front und Kanal (der Lichtleiter schliesst buendig ab)
    cuts.append(cyl(L.LED_X, L.LED_Y, -1, Z_TE + 1, LED_HOLE_D / 2))
    # Schrauben-Vorbohrung
    for (bx, by) in L.BOSSES:
        cuts.append(cyl(bx, by, PILOT_Z0, Z_BACK0 + 1, PILOT_D / 2))
    # USB-C rechts (Blick von vorn): Rechteck mit gerundeten Ecken
    xa, xb = W_IN / 2 - 1.0, W_OUT / 2 + 1.0
    cuts.append(M.batch_hull([cyl_x(USB_Y + sy * (USB_W / 2 - USB_R), L.USB_Z + sz * (USB_H / 2 - USB_R), xa, xb, USB_R)
                              for sy in (-1, 1) for sz in (-1, 1)]))
    # Oberkante des Ausschnitts bis zum Falz verlaengern (kein 0,3-mm-Steg zwischen Ausschnitt und Falz)
    if Z_BACK0 - LAP_D - (L.USB_Z + USB_H / 2) < 1.0:
        cuts.append(box(xa, xb, USB_Y - (USB_W / 2 - USB_R), USB_Y + (USB_W / 2 - USB_R), L.USB_Z, Z_BACK0 - LAP_D + EPS))
    # Lueftung Boden (Zuluft SCD30)
    for x in np.arange(-12, 12.1, 4):
        cuts.append(slot_y(x, VENT_Z0, VENT_Z1, VENT_W, -H_OUT / 2 - 1, -H_IN / 2 + 1))
    # Lueftung seitlich (SCD30-Zone), beidseitig
    for y in (-21, -17, -13, -9):
        cuts.append(slot_x(y, VENT_Z0, VENT_Z1, VENT_W, -W_OUT / 2 - 1, -W_IN / 2 + 1))
        cuts.append(slot_x(y, VENT_Z0, VENT_Z1, VENT_W, W_IN / 2 - 1, W_OUT / 2 + 1))
    # Lueftung oben (ESP-Zone, Abluft)
    for x in (-8, -4, 0, 4, 8):
        cuts.append(slot_y(x, VENT_Z0, VENT_Z1, VENT_W, H_IN / 2 - 1, H_OUT / 2 + 1))
    return shell - union(cuts)


# ---------------- Rueckdeckel ----------------
def spring(x, y, axis, d, installed=False):
    """45-Grad-Blattfeder: Parallelogramm in der (u, z)-Ebene, u = Laufrichtung vom Fuss zur Spitze.
    installed=True: Spitze auf Platinenebene und entsprechend in u gewandert (Naeherung fuer die Kollisionspruefung)."""
    rise = Z_BACK0 - (L.Z_PCB1 - SPRING_PRE)               # 45 Grad: Laufweg = Hoehe (ungespannt)
    z_tip = L.Z_PCB1 if installed else L.Z_PCB1 - SPRING_PRE
    u_tip = SPRING_PRE if installed else 0.0               # relativ zum Kontaktpunkt
    wh = SPRING_T * math.sqrt(2) / 2                       # halbe waagerechte Breite
    pts = [(-rise - wh, Z_BACK0 + EPS), (-rise + wh, Z_BACK0 + EPS), (u_tip + wh, z_tip), (u_tip - wh, z_tip)]
    pts = [(d * u, z) for u, z in pts]
    solid = M.extrude(shapely_to_cs(Polygon(pts)), SPRING_W).translate([0, 0, -SPRING_W / 2])
    # lokal (u, z, quer) -> global
    if axis == 'x':
        solid = solid.rotate([90, 0, 0])                   # (u, z, q) -> (u, -q, z)
    else:
        solid = solid.rotate([90, 0, 0]).rotate([0, 0, 90])
    return solid.translate([x, y, 0])


def spring_force(defl):
    """Federkraft in N ohne Reibung (45-Grad-Kragbalken, Kraft in z)."""
    rise = Z_BACK0 - (L.Z_PCB1 - SPRING_PRE)
    length = rise * math.sqrt(2)
    inertia = SPRING_W * SPRING_T ** 3 / 12
    return 6 * SPRING_E * inertia / length ** 3 * defl


def build_cover(installed=False):
    """installed=True: Federn eingefedert (Platine in Sollage), fuer die Kollisionspruefung."""
    plate = prism(W_OUT, H_OUT, L.R_OUT, Z_BACK0, TOTAL_D, ch_back=CH_BACK)
    lip_o = slab(rr(W_OUT - 2 * (WALL_OUT + FIT_GAP), H_OUT - 2 * (WALL_OUT + FIT_GAP), L.R_OUT - WALL_OUT - FIT_GAP),
                 Z_BACK0 - (LAP_D - 0.2), Z_BACK0 + EPS)
    lip_i = slab(rr(W_IN, H_IN, R_IN), Z_BACK0 - LAP_D, Z_BACK0 + 1)
    lip = lip_o - lip_i
    for (bx, by) in L.BOSSES:      # Aussparung der Schraubdome in der Lippe
        lip = lip - cyl(bx, by, Z_BACK0 - LAP_D - 1, Z_BACK0 + 1, L.BOSS_R + 0.25)
    cover = plate + lip

    # Trennsteg SCD30 / SuperMini (Waermetrennung), 0,3 mm Luft zur Platine
    cover = cover + box(-W_IN / 2 + 0.05, W_IN / 2 - 0.05, L.RIB_Y - L.RIB_T / 2, L.RIB_Y + L.RIB_T / 2,
                        L.Z_PCB1 + 0.3, Z_BACK0 + EPS)
    cuts = []
    # Senkbohrungen M2
    for (bx, by) in L.BOSSES:
        cuts.append(cyl(bx, by, Z_BACK0 - 1, TOTAL_D + 1, THRU_D / 2))
        cuts.append(cyl(bx, by, TOTAL_D - CSK_H, TOTAL_D + EPS, THRU_D / 2, CSK_D / 2))
    # Lueftung hinter dem SCD30
    for x in np.arange(-10.2, 10.3, 3.4):
        cuts.append(slot_z(x, -26.0, -7.0, 1.6, Z_BACK0 - 1, TOTAL_D + 1))
    cover = cover - union(cuts)

    # starrer Anschlag hinter dem Taster, drei schraege Blattfedern
    cover = cover + cyl(STOP_POST[0], STOP_POST[1], L.Z_PCB1 + STOP_GAP, Z_BACK0 + EPS, POST_D / 2)
    for sp in SPRINGS:
        cover = cover + spring(*sp, installed=installed)
    return cover


# ---------------- Druckknopf (buendig) ----------------
def build_button():
    x, y = L.BTN_X, L.BTN_Y
    z0 = -PROTRUDE
    parts = [M.cylinder(PLUG_CH, STEM_D / 2 - PLUG_CH, STEM_D / 2, SEG).translate([x, y, z0]),
             cyl(x, y, z0 + PLUG_CH - EPS, Z_FL0 + EPS, STEM_D / 2),
             # 45-Grad-Fase unter dem Bund (druckt ohne Stuetzen), dann Bund
             M.cylinder(CONE_H, STEM_D / 2, FL_D / 2, SEG).translate([x, y, Z_FL0]),
             cyl(x, y, Z_FL0 + CONE_H - EPS, Z_FL1, FL_D / 2)]
    # Bohrung von hinten ueber den Stoessel, Boden = Anlageflaeche
    return union(parts) - cyl(x, y, Z_CONTACT, Z_FL1 + 1, BORE_D / 2)


# ---------------- Lichtleiter (buendig) ----------------
def build_pipe():
    x, y = L.LED_X, L.LED_Y
    return cyl(x, y, 0, Z_TE + EPS, PIPE_D / 2) + cyl(x, y, Z_TE, Z_PIPE_END, PIPE_FL_D / 2)


# ---------------- Display-Abstandshalter (lose) ----------------
SP_Z0 = L.Z_DISP1 + 0.05
SP_Z1 = SP_Z0 + SP_T


def spacer_shape():
    """2D-Form: Kreisbogen am Displayrand (untere Haelfte) + Griffzunge nach unten."""
    from shapely.geometry import box as sbox, Polygon
    from shapely.ops import unary_union
    a = np.radians(np.linspace(SP_A0, SP_A1, 80))
    outer = [(SP_R1 * np.cos(t), L.DISP_CY + SP_R1 * np.sin(t)) for t in a]
    inner = [(SP_R0 * np.cos(t), L.DISP_CY + SP_R0 * np.sin(t)) for t in a[::-1]]
    arc = Polygon(outer + inner)
    y_arc = L.DISP_CY - SP_R1
    tab = sbox(-SP_TAB_W / 2, SP_TAB_END, SP_TAB_W / 2, y_arc + 1.5)
    shp = unary_union([arc, tab]).buffer(-0.6).buffer(0.6)          # Ecken verrunden
    return shp


def build_spacer():
    return slab(shapely_to_cs(spacer_shape()), SP_Z0, SP_Z1)


# ---------------- Bauteile als Geister (Kollisionspruefung) ----------------
def ghosts():
    g = {}
    disc = cyl(0, L.DISP_CY, L.Z_DISP0, L.Z_DISP1, L.DISP_D / 2)
    tab = box(-L.TAB_W / 2, L.TAB_W / 2, L.DISP_CY + L.DISP_D / 2 - 6, L.DISP_CY + L.DISP_D / 2 + L.TAB_LEN, L.Z_DISP0, L.Z_DISP1)
    g['Display'] = disc + tab
    g['Display-Stiftleiste'] = box(-9, 9, L.HDR_Y - 1.25, L.HDR_Y + 1.25, L.Z_DISP1, L.Z_PCB0)
    pcb = shapely_to_cs(L.pcb_shape())
    g['Traegerplatine'] = slab(pcb, L.Z_PCB0, L.Z_PCB1)
    bx, by = L.BTN_X, L.BTN_Y
    g['Taster Gehaeuse'] = box(bx - 3, bx + 3, by - 3, by + 3, L.Z_PCB0 - SW_BODY_H, L.Z_PCB0)
    g['Taster Stoessel'] = cyl(bx, by, PLUNGER_TOP, L.Z_PCB0 - SW_BODY_H + EPS, PLUNGER_D / 2)
    g['Taster Beine'] = union([cyl(bx + sx * 3.25, by + sy * 2.25, L.Z_PCB1, L.Z_PCB1 + 1.5, 1.3)
                               for sx in (-1, 1) for sy in (-1, 1)])
    g['LED 5050'] = box(L.LED_X - 2.5, L.LED_X + 2.5, L.LED_Y - 2.5, L.LED_Y + 2.5, L.Z_PCB0 - 1.6, L.Z_PCB0)
    g['SuperMini'] = box(L.X_X0, L.X_X0 + L.X_L, L.X_Y0, L.X_Y0 + L.X_W, L.Z_X0, L.Z_X1)
    # USB-C-Buchse 8,9 x 3,3 mm ragt 0,7 mm ueber die Modulkante in den Wandausschnitt
    g['USB-C-Buchse'] = box(L.X_X0 + L.X_L - 6.0, L.X_X0 + L.X_L + L.USB_OVER, USB_Y - 4.5, USB_Y + 4.5, L.USB_Z - 1.6, L.USB_Z + 1.6)
    hdr = []
    for yr in L.X_ROWS_Y:
        hdr.append(box(22.0 - L.X_PIN1 - 7 * 2.54 - 1.27, 22.0 - L.X_PIN1 + 1.27, yr - 1.27, yr + 1.27, L.Z_PCB1, L.Z_X0))
    g['SuperMini-Stiftleisten'] = union(hdr)
    g['D1'] = box(L.D1_X - L.D1_L / 2, L.D1_X + L.D1_L / 2, L.D1_Y - L.D1_D / 2, L.D1_Y + L.D1_D / 2, L.Z_PCB1, L.Z_PCB1 + L.D1_H)
    g['R1'] = box(L.R1_X - L.R1_L / 2, L.R1_X + L.R1_L / 2, L.R1_Y - L.R1_D / 2, L.R1_Y + L.R1_D / 2, L.Z_PCB1, L.Z_PCB1 + L.R1_H)
    g['SCD30'] = box(-L.S_L / 2, L.S_L / 2, L.S_Y0, L.S_Y0 + L.S_W, L.Z_S0, L.Z_S1)
    g['SCD30-Stiftleiste'] = box(-15.5 - 1.27, 9.9 + 1.27, L.S_Y0 + 2.0 - 1.27, L.S_Y0 + 2.0 + 1.27, L.Z_PCB1, L.Z_S0)
    return g


# ---------------- Export ----------------
def to_trimesh(man):
    mesh = man.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=True)


def print_frame(shell, cover, btn, pipe, spc):
    """Konstruktions- -> Druckkoordinaten (rechtshaendig, Druckflaeche unten bei z = 0)."""
    s = shell.mirror([1, 0, 0])                                          # Front auf das Bett: Drehung 180 Grad um y
    c = cover.mirror([0, 0, 1]).translate([0, 0, TOTAL_D])               # Rueckseite auf das Bett
    # Knopf: Achse auf x = y = 0, Oberseite (z = -PROTRUDE) auf das Bett (Drehung 180 Grad um y wie die Schale)
    k = btn.translate([-L.BTN_X, -L.BTN_Y, PROTRUDE]).mirror([1, 0, 0])
    # Lichtleiter (rotationssymmetrisch): Flansch auf das Bett, Spitze oben
    p = pipe.translate([-L.LED_X, -L.LED_Y, 0]).mirror([0, 0, 1]).translate([0, 0, Z_PIPE_END])
    sp = spc.mirror([1, 0, 0]).translate([0, 0, -SP_Z0])               # flach auf das Bett
    return s, c, k, p, sp


def main(outdir):
    shell, cover, btn, pipe, spc = build_shell(), build_cover(), build_button(), build_pipe(), build_spacer()
    prt = {'Schale': shell, 'Deckel': build_cover(installed=True), 'Knopf': btn, 'Lichtleiter': pipe, 'Abstandh.': spc}

    print('Aussenmasse: %.1f x %.1f x %.1f mm (B x H x T), Schale %.1f mm tief, Deckel %.1f mm'
          % (W_OUT, H_OUT, TOTAL_D, Z_BACK0, TOTAL_D - Z_BACK0))
    print('Taster %.1f mm hoch: Stoesselspitze z = %.2f, Boden der Knopfbohrung z = %.2f, Knopf ragt %.1f mm ueber die Front'
          % (BTN_H, PLUNGER_TOP, Z_CONTACT, PROTRUDE))
    print('  Taster-Hoehe moeglich: %.1f ... %.1f mm (ab Platinenoberflaeche bis Stoesselende)' % (SW_BODY_H + 0.8, BTN_H_MAX))
    print('Lichtkanal: Kanalende z = %.2f, Lichtleiter-Flansch %.2f ... %.2f, LED-Oberkante z = %.2f'
          % (Z_TE, Z_TE, Z_PIPE_END, LED_TOP))
    ok = True
    print('Kollisionen (Volumen mm3):')
    for name, gh in ghosts().items():
        vols = [(n, (p ^ gh).volume()) for n, p in prt.items()]
        bad = max(v for _, v in vols) > 0.05
        ok &= not bad
        print('  %-24s %s  %s' % (name, ' '.join('%s %.3f' % (n, v) for n, v in vols), 'KOLLISION' if bad else 'OK'))
    names = list(prt)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = (prt[names[i]] ^ prt[names[j]]).volume()
            ok &= v < 0.05
            print('  %-24s %.3f  %s' % ('%s/%s' % (names[i], names[j]), v, 'OK' if v < 0.05 else 'KOLLISION'))

    # Abstaende (2D, Bereiche mit z-Ueberlapp)
    disp = L.disp_shape()
    print('Abstaende:')
    print('  Haltebund - Displayfahne   %.2f mm' % Point(L.BTN_X, L.BTN_Y).buffer(FL_D / 2, 64).distance(disp))
    print('  Fuehrungsbund - Displayfahne %.2f mm' % Point(L.BTN_X, L.BTN_Y).buffer(BOSS_D / 2, 64).distance(disp))
    print('  Haltebund - Tastergehaeuse (z) %.2f mm' % (L.Z_PCB0 - SW_BODY_H - Z_FL1))
    print('  Lichtkanal - Innenwand oben %.2f mm, rechts %.2f mm' % (H_IN / 2 - (L.LED_Y + LED_TUBE_OD / 2), W_IN / 2 - (L.LED_X + LED_TUBE_OD / 2)))
    print('  Lichtleiter-Flansch - LED  %.2f mm' % (LED_TOP - Z_PIPE_END))
    print('  Stoessel - Knopfbohrung    %.2f mm Leerweg (Hub bis Taster-Anschlag ca. %.2f mm)' % (FREE, FREE + 0.25))
    print('  Anschlagpfosten (%.1f, %.1f) - Platine %.2f mm' % (STOP_POST + (STOP_GAP,)))
    for (px, py, _, _) in SPRINGS:
        print('  Feder (%.1f, %.1f): Vorspannung %.2f mm = %.2f N (PETG, ohne Reibung), mit Tastendruck bis %.2f N'
              % (px, py, SPRING_PRE, spring_force(SPRING_PRE), spring_force(SPRING_PRE + STOP_GAP)))
    # Frontstuetzen: Abstaende in der Ebene (2D) zu allen Bauteilen/Wanden im z-Bereich der Stuetze
    from shapely.geometry import box as sbox
    keep = {
        'Displayscheibe+Fahne': L.disp_shape(),
        'Ringtasche aussen': Point(0, L.DISP_CY).buffer(RING_OD / 2, 128),
        'Displayleiste': sbox(-9, L.HDR_Y - 1.25, 9, L.HDR_Y + 1.25),
        'Taster (Gehaeuse)': sbox(L.BTN_X - 3, L.BTN_Y - 3, L.BTN_X + 3, L.BTN_Y + 3),
        'Fuehrungsbund Knopf': Point(L.BTN_X, L.BTN_Y).buffer(BOSS_D / 2, 64),
        'LED SK6812': sbox(L.LED_X - 5, L.LED_YB, L.LED_X + 5, L.LED_YB + L.LED_STRIP[1]),
        'Lichtkanal': Point(L.LED_X, L.LED_Y).buffer(LED_TUBE_OD / 2, 64),
        'Schraubdom+Ausschnitt': unary_union([Point(b).buffer(L.NOTCH_R, 64) for b in L.BOSSES]),
        'Abstandshalter': spacer_shape(),
        'SCD30-Leiste (Loecher)': sbox(-15.5 - 1.27, L.S_Y0 + 2.0 - 1.27, 9.9 + 1.27, L.S_Y0 + 2.0 + 1.27),
    }
    inner = sbox(-W_IN / 2, -H_IN / 2, W_IN / 2, H_IN / 2)
    for (px, py) in FPOSTS:
        c = Point(px, py).buffer(FPOST_D / 2, 64)
        dmin = min((c.distance(g), n) for n, g in keep.items())
        wall = -c.difference(inner).area + (inner.exterior.distance(c) if inner.contains(c) else 0)
        okp = dmin[0] >= 0.8 and inner.buffer(0.6).contains(c)
        ok &= okp
        print('  Frontpfosten (%.1f, %.1f): kleinster Abstand %.2f mm (%s), Wand %.2f mm  %s'
              % (px, py, dmin[0], dmin[1], inner.exterior.distance(c), 'OK' if okp else 'ZU NAH'))
    print('  Abstandshalter: z %.2f ... %.2f (Luecke %.1f), r %.1f ... %.1f, Zunge bis y = %.1f'
          % (SP_Z0, SP_Z1, L.DISP_GAP, SP_R0, SP_R1, SP_TAB_END))
    print('  Ringhoehe %.1f mm (z %.1f ... %.1f), Display-Rueckseite z = %.1f' % (L.RING_H, FRONT_T, FRONT_T + L.RING_H, L.Z_DISP1))
    print('  Fenster Ø%.1f, Displayrand sichtbar 33,9 -> Auflage %.2f mm rundum' % (L.WIN_D, (33.9 - L.WIN_D) / 2))

    # Export
    s, c, k, p, sp = print_frame(shell, cover, btn, pipe, spc)
    os.makedirs(outdir, exist_ok=True)
    for nm, man in (('kompakt_front.stl', s), ('kompakt_rueck.stl', c), ('kompakt_knopf.stl', k), ('kompakt_lichtleiter.stl', p), ('kompakt_abstandshalter.stl', sp)):
        tm = to_trimesh(man)
        tm.export(os.path.join(outdir, nm))
        print('  %-24s watertight=%s Volumen=%.2f cm3 Bounds=%s' % (nm, tm.is_watertight, tm.volume / 1000, np.round(tm.bounds[1] - tm.bounds[0], 1)))
    return shell, cover, btn, pipe, spc, ok


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gehaeuse')
    *_, ok = main(out)
    print('ERGEBNIS:', 'OK' if ok else 'KOLLISION')
