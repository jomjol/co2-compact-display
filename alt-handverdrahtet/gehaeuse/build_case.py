#!/usr/bin/env python3
"""
Parametrisches Gehaeuse: ESP32 + GC9A01 1.28" Rund-Display + SCD30 + Taster + WS2812
Erzeugt zwei STL-Dateien (druckfertig orientiert):
  gehaeuse_front.stl   Frontschale, Frontseite liegt auf dem Druckbett
  gehaeuse_rueck.stl   Rueckdeckel, Aussenseite liegt auf dem Druckbett

Koordinaten im zusammengebauten Zustand (mm):
  x = rechts, y = oben, z = nach hinten (Frontflaeche bei z = 0),
  Ursprung = Mittelpunkt des Runddisplays.

Alle Masse stehen im Block PARAMETER. Aendern, Skript starten, fertig.
Benoetigt: pip install manifold3d trimesh numpy
"""
import math
import numpy as np
import manifold3d as m3
import trimesh
from manifold3d import Manifold as M, CrossSection as CS, JoinType

# ============================== PARAMETER ==============================
# --- Gehaeuse allgemein
WALL      = 2.0    # Seitenwand
FRONT_T   = 2.0    # Frontplatte
BACK_T    = 2.0    # Rueckdeckel (Platte)
R_CORNER  = 7.0    # Aussenradius der senkrechten Ecken
CH_FRONT  = 1.2    # 45-Grad-Fase an der Frontkante (druckt ohne Stuetzen)
CH_BACK   = 0.8    # Fase an der Rueckkante des Deckels
WALL_OUT  = 0.9    # aeussere Wandhaelfte am Falz (Rest = Falz fuer den Deckel)
LAP_D     = 1.5    # Falztiefe
FIT_GAP   = 0.15   # Spiel Deckel/Schale

# --- Display GC9A01, 1.28" rund (NACHMESSEN!)
DISP_D        = 40.0   # Platinen-Durchmesser
DISP_CLEAR    = 0.6    # Spiel in der Tasche
DISP_T        = 5.0    # Gesamtdicke Modul (Glas + Platine + Bauteile)
RING_WALL     = 1.2
WIN_D         = 33.2   # sichtbares Fenster (aktive Flaeche 32.4)
TAB_W         = 21.0   # Breite der Anschlussfahne unten
TAB_LEN       = 10.0   # Fahne ragt so weit ueber den Kreis hinaus

# --- ESP32-DevKit (NACHMESSEN!)  Bauteilseite zeigt zum Display
ESP_L         = 55.0   # Laenge
ESP_W         = 28.5   # Breite
ESP_USB_OVER  = 1.5    # USB-Buchse ragt so weit ueber die Platine
ESP_TOP       = 4.0    # hoechstes Bauteil ueber der Platine
ESP_PCB       = 1.6
ESP_UNDER     = 8.5    # Stiftleisten unter der Platine (ohne Leisten: ca. 2.5)
ESP_ROW_DY    = 25.4   # Abstand der Stiftleistenreihen
ESP_HDR_LEN   = 38.1
ESP_HDR_W     = 2.8
ESP_Y         = -4.0   # Mitte der ESP32-Platine in y
USB_CUT_W     = 12.5   # Ausschnitt fuer Stecker (y)
USB_CUT_H     = 8.5    # Ausschnitt fuer Stecker (z)

# --- SCD30 (NACHMESSEN!) Sensorseite zeigt zur Front
SCD_L         = 35.0
SCD_W         = 23.0
SCD_T         = 7.0    # Platine + Sensor
SCD_PAD_H     = 3.0    # Abstand Platinenrueckseite zum Deckel (Loetstellen)
SCD_X0        = -20.0  # linke Kante der Platine

# --- Taster 6x6 mm (Tact-Switch) hinter duenner Haut
SW        = 6.0
SW_H      = 3.6
BTN_SKIN  = 0.8
BTN_POCK  = 7.0
BTN_X     = 23.0

# --- WS2812 5050 hinter duenner Haut
LED_S     = 5.0
LED_SKIN  = 0.6
LED_WIN   = 6.0
LED_X     = 13.0

# --- Schrauben (M2 Senkkopf, selbstschneidend)
BOSS_D     = 6.0
PILOT_D    = 1.7
THRU_D     = 2.4
BOSS_STOP  = 2.5   # Dome enden so weit vor der Deckelebene

# --- Lueftung
VENT_N     = 6
VENT_W     = 1.6
VENT_PITCH = 3.2
VENT_LEN   = 14.0

SEG = 64
# =======================================================================

# ---------------- abgeleitete Masse ----------------
POCKET_D = DISP_D + DISP_CLEAR
RING_OD  = POCKET_D + 2 * RING_WALL

Y_TOP_IN  = 22.0
TAB_BOT   = -(DISP_D / 2 + TAB_LEN)
Y_DIV_TOP = TAB_BOT - 1.0
DIV_T     = 1.6
Y_DIV_BOT = Y_DIV_TOP - DIV_T
ZONE_B_H  = SCD_W + 2.0
Y_BOT_IN  = Y_DIV_BOT - ZONE_B_H
Y_TOP_OUT = Y_TOP_IN + WALL
Y_BOT_OUT = Y_BOT_IN - WALL
HO        = Y_TOP_OUT - Y_BOT_OUT
YC        = (Y_TOP_OUT + Y_BOT_OUT) / 2
HI        = Y_TOP_IN - Y_BOT_IN

ESP_X_L   = 0.0   # wird unten gesetzt
WI        = ESP_L + ESP_USB_OVER + 0.8 + 0.3
WO        = WI + 2 * WALL
ESP_X_L   = -WI / 2 + 0.8
ESP_X_R   = ESP_X_L + ESP_L

Z_DISP_BACK = FRONT_T + DISP_T
Z_ESP_COMP  = Z_DISP_BACK + 1.0
Z_ESP_FRONT = Z_ESP_COMP + ESP_TOP
Z_ESP_BACK  = Z_ESP_FRONT + ESP_PCB
Z_ESP_HDR   = Z_ESP_BACK + ESP_UNDER
DR          = Z_ESP_HDR + 0.9          # Ebene der Schalenkante / Deckelinnenseite
TOTAL_D     = DR + BACK_T

YS = (Y_DIV_BOT + Y_BOT_IN) / 2        # Mitte Zone B
EPS = 0.01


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


def cyl(x, y, z0, z1, r):
    return M.cylinder(z1 - z0, r, r, SEG).translate([x, y, z0])


def prism(w, h, r, cx, cy, z0, z1, ch_front=0.0, ch_back=0.0):
    """Rundeckiges Prisma mit optionalen 45-Grad-Fasen vorne (z0) und hinten (z1)."""
    parts = [slab(rr(w, h, r, cx, cy), z0 + ch_front, z1 - ch_back)]
    if ch_front > 0:
        a = slab(rr(w - 2 * ch_front, h - 2 * ch_front, max(r - ch_front, 0.5), cx, cy), z0, z0 + EPS)
        b = slab(rr(w, h, r, cx, cy), z0 + ch_front, z0 + ch_front + EPS)
        parts.append(M.batch_hull([a, b]))
    if ch_back > 0:
        a = slab(rr(w, h, r, cx, cy), z1 - ch_back - EPS, z1 - ch_back)
        b = slab(rr(w - 2 * ch_back, h - 2 * ch_back, max(r - ch_back, 0.5), cx, cy), z1 - EPS, z1)
        parts.append(M.batch_hull([a, b]))
    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


def union(items):
    out = items[0]
    for i in items[1:]:
        out = out + i
    return out


# ---------------- Frontschale ----------------
def build_shell():
    outer = prism(WO, HO, R_CORNER, 0, YC, 0, DR, ch_front=CH_FRONT)
    cavity = slab(rr(WI, HI, R_CORNER - WALL, 0, YC), FRONT_T, DR + 1)
    lap_cut = slab(rr(WO - 2 * WALL_OUT, HO - 2 * WALL_OUT, R_CORNER - WALL_OUT, 0, YC), DR - LAP_D, DR + 1)
    shell = outer - cavity - lap_cut

    add = []
    # Trennwand zwischen Display/ESP32 und SCD30 (thermische Entkopplung)
    add.append(box(-WI / 2 - 0.5, WI / 2 + 0.5, Y_DIV_BOT, Y_DIV_TOP, FRONT_T - EPS, DR - LAP_D - 0.2))
    add.append(box(-WI / 2, WI / 2, Y_DIV_BOT, Y_DIV_TOP, FRONT_T, DR - 0.3))

    # Displaytasche (Ring) mit Luecke fuer die Anschlussfahne
    ring = cyl(0, 0, FRONT_T - EPS, FRONT_T + DISP_T, RING_OD / 2) - cyl(0, 0, FRONT_T - 1, FRONT_T + DISP_T + 1, POCKET_D / 2)
    ring = ring - box(-TAB_W / 2 - 0.5, TAB_W / 2 + 0.5, -RING_OD, -POCKET_D / 2 + 4, 0, FRONT_T + DISP_T + 1)
    add.append(ring)

    # Schraubdome (4 Ecken)
    bx = WI / 2 - 3.4
    boss_pos = [(sx * bx, y) for sx in (-1, 1) for y in (Y_TOP_IN - 3.4, Y_BOT_IN + 3.4)]
    z_bt = DR - BOSS_STOP
    for (x, y) in boss_pos:
        add.append(cyl(x, y, FRONT_T - EPS, z_bt, BOSS_D / 2))

    # Taster-Halter: je zwei Schienen und zwei Anschlaege
    z0, z1 = FRONT_T - EPS, FRONT_T + SW_H
    t = 1.4
    add.append(box(BTN_X - SW / 2, BTN_X + SW / 2, YS + SW / 2 + 0.15, YS + SW / 2 + 0.15 + t, z0, z1))
    add.append(box(BTN_X - SW / 2, BTN_X + SW / 2, YS - SW / 2 - 0.15 - t, YS - SW / 2 - 0.15, z0, z1))
    add.append(box(BTN_X + SW / 2 + 0.15, BTN_X + SW / 2 + 0.15 + 1.2, YS - 0.75, YS + 0.75, z0, z1))
    add.append(box(BTN_X - SW / 2 - 0.15 - 1.2, BTN_X - SW / 2 - 0.15, YS - 0.75, YS + 0.75, z0, z1))

    # LED-Halter: vier Eckpfosten
    zl1 = FRONT_T + 2.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            xa = LED_X + sx * (LED_S / 2 + 0.2)
            ya = YS + sy * (LED_S / 2 + 0.2)
            add.append(box(min(xa, xa + sx * 1.6), max(xa, xa + sx * 1.6),
                           min(ya, ya + sy * 1.6), max(ya, ya + sy * 1.6), z0, zl1))
    shell = shell + union(add)

    cuts = []
    # Display-Fenster
    cuts.append(cyl(0, 0, -1, FRONT_T + 1, WIN_D / 2))
    # Taster: duenne Haut (Vertiefung von innen)
    cuts.append(cyl(BTN_X, YS, BTN_SKIN, FRONT_T + EPS, BTN_POCK / 2))
    # Taster: flache Ringgravur auf der Frontseite als Markierung
    cuts.append(cyl(BTN_X, YS, -1, 0.3, 4.7) - cyl(BTN_X, YS, -2, 1, 4.3))
    # LED: duenne Haut
    cuts.append(cyl(LED_X, YS, LED_SKIN, FRONT_T + EPS, LED_WIN / 2))
    # Schrauben-Vorbohrung
    for (x, y) in boss_pos:
        cuts.append(cyl(x, y, z_bt - 12, z_bt + 0.1, PILOT_D / 2))
    # Lueftungsschlitze vorne (ueber dem SCD30)
    xc = SCD_X0 + SCD_L / 2
    for k in range(VENT_N):
        x = xc + (k - (VENT_N - 1) / 2) * VENT_PITCH
        a = cyl(x, YS - (VENT_LEN - VENT_W) / 2, -1, FRONT_T + 1, VENT_W / 2)
        b = cyl(x, YS + (VENT_LEN - VENT_W) / 2, -1, FRONT_T + 1, VENT_W / 2)
        cuts.append(M.batch_hull([a, b]))
    # Lueftungsschlitze seitlich (Zone B)
    for sx in (-1, 1):
        for z in (9.0, 12.5, 16.0):
            xa, xb = (WI / 2 - 1, WO / 2 + 1)
            if sx < 0:
                xa, xb = -xb, -xa
            cuts.append(box(xa, xb, YS - 5, YS + 5, z - VENT_W / 2, z + VENT_W / 2))
    # USB-Ausschnitt rechts
    z_usb = Z_ESP_FRONT - 1.5
    cuts.append(box(WI / 2 - 1, WO / 2 + 1, ESP_Y - USB_CUT_W / 2, ESP_Y + USB_CUT_W / 2,
                    z_usb - USB_CUT_H / 2, z_usb + USB_CUT_H / 2))
    # Kabeldurchfuehrung in der Trennwand (hinten fuer SCD30-Kabel, vorne fuer LED/Taster)
    cuts.append(box(-6, 6, Y_DIV_BOT - 0.5, Y_DIV_TOP + 0.5, DR - 6, DR + 1))
    cuts.append(box(11, 25, Y_DIV_BOT - 0.5, Y_DIV_TOP + 0.5, FRONT_T - 0.5, FRONT_T + 3.0))

    shell = shell - union(cuts)
    return shell, boss_pos


# ---------------- Rueckdeckel ----------------
def build_cover(boss_pos):
    plate = prism(WO, HO, R_CORNER, 0, YC, DR, DR + BACK_T, ch_back=CH_BACK)
    lip_out = slab(rr(WO - 2 * (WALL_OUT + FIT_GAP), HO - 2 * (WALL_OUT + FIT_GAP),
                      R_CORNER - WALL_OUT - FIT_GAP, 0, YC), DR - (LAP_D - 0.2), DR + EPS)
    lip_in = slab(rr(WI, HI, R_CORNER - WALL, 0, YC), DR - LAP_D, DR + 1)
    cover = plate + (lip_out - lip_in)

    add = []
    # ESP32-Halterung: vier Fuehrungsstege + vier Eckauflagen unter der Platine
    ye0, ye1 = ESP_Y - ESP_W / 2, ESP_Y + ESP_W / 2
    zl0 = Z_ESP_FRONT - 1.2
    for (xa, xb) in ((ESP_X_L, ESP_X_L + 6.0), (ESP_X_R - 6.0, ESP_X_R)):
        add.append(box(xa, xb, ye1 + 0.3, ye1 + 1.5, zl0, DR + EPS))
        add.append(box(xa, xb, ye0 - 1.5, ye0 - 0.3, zl0, DR + EPS))
    for (xa, xb) in ((ESP_X_L, ESP_X_L + 2.2), (ESP_X_R - 2.2, ESP_X_R)):
        add.append(box(xa, xb, ye1 - 2.2, ye1, Z_ESP_BACK, DR + EPS))
        add.append(box(xa, xb, ye0, ye0 + 2.2, Z_ESP_BACK, DR + EPS))

    # SCD30-Halterung: vier Auflagen + zwei Endanschlaege
    sx0, sx1 = SCD_X0, SCD_X0 + SCD_L
    sy0, sy1 = YS - SCD_W / 2, YS + SCD_W / 2
    for (xa, xb) in ((sx0 + 0.3, sx0 + 3.3), (sx1 - 3.3, sx1 - 0.3)):
        for (ya, yb) in ((sy0 + 0.3, sy0 + 3.3), (sy1 - 3.3, sy1 - 0.3)):
            add.append(box(xa, xb, ya, yb, DR - SCD_PAD_H, DR + EPS))
    add.append(box(sx0 - 1.5, sx0 - 0.3, YS - 7, YS + 7, DR - 6.0, DR + EPS))
    add.append(box(sx1 + 0.3, sx1 + 1.5, YS - 7, YS + 7, DR - 6.0, DR + EPS))
    cover = cover + union(add)

    # Senkbohrungen
    cuts = []
    zb = DR + BACK_T
    for (x, y) in boss_pos:
        cuts.append(cyl(x, y, DR - 1, zb + 1, THRU_D / 2))
        cuts.append(M.cylinder(1.2, THRU_D / 2, THRU_D / 2 + 1.2, SEG).translate([x, y, zb - 1.2 + EPS]))
    cover = cover - union(cuts)
    return cover


# ---------------- Geister-Bauteile fuer die Kollisionspruefung ----------------
def ghosts():
    g = {}
    g['Display'] = cyl(0, 0, FRONT_T, FRONT_T + DISP_T, DISP_D / 2) + box(-TAB_W / 2, TAB_W / 2, TAB_BOT, -5, FRONT_T, FRONT_T + DISP_T)
    ye0, ye1 = ESP_Y - ESP_W / 2, ESP_Y + ESP_W / 2
    esp = box(ESP_X_L, ESP_X_R, ye0, ye1, Z_ESP_COMP, Z_ESP_BACK)
    esp = esp + box(ESP_X_R - 6, ESP_X_R + ESP_USB_OVER, ESP_Y - 4, ESP_Y + 4, Z_ESP_FRONT - 3.0, Z_ESP_FRONT)
    xm = (ESP_X_L + ESP_X_R) / 2
    for sy in (-1, 1):
        yy = ESP_Y + sy * ESP_ROW_DY / 2
        esp = esp + box(xm - ESP_HDR_LEN / 2, xm + ESP_HDR_LEN / 2, yy - ESP_HDR_W / 2, yy + ESP_HDR_W / 2,
                        Z_ESP_BACK, Z_ESP_HDR)
    g['ESP32'] = esp
    g['SCD30'] = box(SCD_X0, SCD_X0 + SCD_L, YS - SCD_W / 2, YS + SCD_W / 2, DR - SCD_PAD_H - SCD_T, DR - SCD_PAD_H)
    g['Taster'] = box(BTN_X - SW / 2, BTN_X + SW / 2, YS - SW / 2, YS + SW / 2, FRONT_T, FRONT_T + SW_H)
    g['LED'] = box(LED_X - LED_S / 2, LED_X + LED_S / 2, YS - LED_S / 2, YS + LED_S / 2, FRONT_T, FRONT_T + 1.6)
    z_usb = Z_ESP_FRONT - 1.5
    g['USB-Stecker'] = box(ESP_X_R - 2, WO / 2 + 12, ESP_Y - 5.5, ESP_Y + 5.5, z_usb - 4, z_usb + 4)
    return g


def to_trimesh(man):
    mesh = man.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=True)


def main(outdir='.'):
    shell, boss_pos = build_shell()
    cover = build_cover(boss_pos)

    # --- Kollisionspruefung
    print('Aussenmasse: %.1f x %.1f x %.1f mm  (B x H x T)' % (WO, HO, TOTAL_D))
    ok = True
    for name, gh in ghosts().items():
        vs = (shell ^ gh).volume()
        vc = (cover ^ gh).volume()
        flag = 'OK ' if vs < 0.05 and vc < 0.05 else 'KOLLISION'
        if flag != 'OK ':
            ok = False
        print('  %-12s Schale %.3f mm3  Deckel %.3f mm3  %s' % (name, vs, vc, flag))
    vsc = (shell ^ cover).volume()
    print('  Schale/Deckel Ueberschneidung: %.3f mm3 %s' % (vsc, 'OK' if vsc < 0.05 else 'KOLLISION'))

    # --- Export (druckfertig orientiert)
    shell_t = to_trimesh(shell)
    # Deckel um die x-Achse drehen, Aussenseite nach unten
    cover_flipped = cover.rotate([180, 0, 0]).translate([0, 0, DR + BACK_T])
    cover_t = to_trimesh(cover_flipped)
    for nm, tm in (('gehaeuse_front.stl', shell_t), ('gehaeuse_rueck.stl', cover_t)):
        tm.export('%s/%s' % (outdir, nm))
        print('  %s: watertight=%s, Volumen=%.1f cm3, Bounds=%s' % (
            nm, tm.is_watertight, tm.volume / 1000, np.round(tm.bounds[1] - tm.bounds[0], 1)))
    return shell, cover, ok


if __name__ == '__main__':
    main('.')
