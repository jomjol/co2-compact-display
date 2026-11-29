#!/usr/bin/env python3
"""Illustration der bestueckten Traegerplatine (Rueck- und Vorderseite) aus den Layoutdaten von platine.py -> platine_bestueckt.png (kein Foto)."""
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import platine as G
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Rectangle, Circle, FancyBboxPatch
from shapely.geometry import box, Point

errs, mind, conn, items, pours = G.drc()
MASK, CU, GOLD = '#1c6b3c', '#b7873a', '#d9b25a'

def poly(ax, shp, mirror=False, **kw):
    for g in getattr(shp, 'geoms', [shp]):
        if g.is_empty: continue
        xy = [(-x if mirror else x, y) for x, y in g.exterior.coords]
        ax.add_patch(MP(xy, closed=True, **kw))
        for it in g.interiors:
            xy = [(-x if mirror else x, y) for x, y in it.coords]
            ax.add_patch(MP(xy, closed=True, fc=kw.get('holefc', '#e8e8e8'), ec='none', zorder=kw.get('zorder', 1)))

def R(ax, x0, y0, x1, y1, m=False, **kw):
    if m: x0, x1 = -x1, -x0
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **kw))

def C(ax, x, y, r, m=False, **kw):
    ax.add_patch(Circle((-x if m else x, y), r, **kw))

def T(ax, x, y, s, m=False, **kw):
    ax.text(-x if m else x, y, s, **kw)

def board(ax, mirror):
    b = G.board()
    poly(ax, b, mirror, fc=MASK, ec='#0b2d18', lw=1.2, zorder=1)

def holes(ax, mirror):
    for name, shp, net, lays in G.pads():
        if name.split('.')[0] in ('U1', 'J1', 'J2', 'SW1', 'D1', 'R1'):
            c = shp.centroid
            C(ax, c.x, c.y, 0.45, mirror, fc='#101010', ec='none', zorder=9)
    for net, x, y in G.VIAS:
        C(ax, x, y, G.VIA_DRILL / 2, mirror, fc='#101010', ec='none', zorder=9)

def layer(ax, lay, mirror):
    poly(ax, pours[lay], mirror, fc='#2a8f55', ec='none', alpha=0.55, zorder=2)
    for l, net, shp, tag, kind in items:
        if l != lay:
            continue
        if kind == 'trace':
            poly(ax, shp, mirror, fc=CU, ec='none', zorder=3)
        else:
            poly(ax, shp, mirror, fc=GOLD, ec='#7a5a1a', lw=0.3, zorder=4)

def back(ax):
    board(ax, False)
    layer(ax, 'B', False)
    poly(ax, G.SLOT, fc='#e8e8e8', ec='#0b2d18', lw=0.6, zorder=5)
    # SCD30 (Modul liegt auf Stiftreihe unten)
    s = G.SCD_BODY.bounds
    R(ax, s[0], s[1], s[2], s[3], fc='#2f8a4a', ec='#12411f', lw=1, zorder=6)
    R(ax, -8, -23.5, 9, -9.5, fc='#c9ccd1', ec='#6b6f76', lw=0.8, zorder=7)       # Sensorgehaeuse
    R(ax, -5.5, -21.0, 6.5, -12.0, fc='#9fa4ab', ec='#6b6f76', lw=0.6, zorder=7)
    C(ax, 0.5, -16.5, 2.2, fc='#6c7078', ec='#44474d', lw=0.6, zorder=8)
    T(ax, 0.5, -16.5, 'SCD30', ha='center', va='center', fontsize=7, color='w', weight='bold', zorder=9)
    for i in range(11):
        C(ax, G.J2_XY[i][0], G.J2_XY[i][1], 0.7, fc=GOLD, ec='#7a5a1a', lw=0.3, zorder=8)
    # SuperMini
    mb = G.MOD_BODY.bounds
    for yr in (G.X_TOP_Y, G.X_BOT_Y):
        R(ax, G.XP[0] - 1.27, yr - 1.27, G.XP[-1] + 1.27, yr + 1.27, fc='#1a1a1a', ec='k', lw=0.5, zorder=6)
    R(ax, mb[0], mb[1], mb[2], mb[3], fc='#1b2a5c', ec='#0c1330', lw=1, zorder=7)
    R(ax, mb[0] - 0.7, 9.0 - 4.47 + (mb[1]+mb[3])/2 - 9.0, mb[0] + 7.2, 9.0 + 4.47 + (mb[1]+mb[3])/2 - 9.0, fc='#c4c8ce', ec='#5b5f66', lw=0.8, zorder=8)
    R(ax, mb[0] - 0.3, (mb[1]+mb[3])/2 - 3.4, mb[0] + 6.4, (mb[1]+mb[3])/2 + 3.4, fc='#2b2b2b', ec='none', zorder=8)
    R(ax, -15, 5.2, -9, 11.4, fc='#101010', ec='#000', lw=0.4, zorder=8)                    # ESP32-C3 Chip
    T(ax, -12, 8.3, 'C3', ha='center', va='center', fontsize=6, color='#9aa', zorder=9)
    R(ax, -3.3, 5.0, -0.2, 12.8, fc='#d8d2c0', ec='#8a8570', lw=0.4, zorder=8)               # Keramikantenne
    R(ax, -7.2, 14.4, -4.8, 16.6, fc='#cfcfcf', ec='#555', lw=0.4, zorder=8)                 # Tasterchen
    R(ax, -7.2, 1.4, -4.8, 3.6, fc='#cfcfcf', ec='#555', lw=0.4, zorder=8)
    for i, x in enumerate(G.XP):
        for yr in (G.X_TOP_Y, G.X_BOT_Y):
            R(ax, x - 0.32, yr - 0.32, x + 0.32, yr + 0.32, fc=GOLD, ec='none', zorder=9)
    T(ax, -9.0, 14.2, 'ESP32-C3 SuperMini', ha='center', va='center', fontsize=5.5, color='#cfd8ff', zorder=9)
    # D1 1N4007 liegend: schwarzer Koerper 5,0 x Ø 2,7 mit silbernem Kathodenring (Kathode = rechtes Pad K), Drahtenden zu den Pads
    ax.plot([G.D1_A[0], G.D1_K[0]], [G.D1_A[1], G.D1_K[1]], color='#c9c9c9', lw=1.6, solid_capstyle='round', zorder=8)
    R(ax, G.D1_MID[0] - G.D1_BODY_L / 2, G.D1_MID[1] - G.D1_BODY_D / 2, G.D1_MID[0] + G.D1_BODY_L / 2, G.D1_MID[1] + G.D1_BODY_D / 2, fc='#222', ec='#000', lw=0.6, zorder=9)
    R(ax, G.D1_MID[0] + G.D1_BODY_L / 2 - 0.8, G.D1_MID[1] - G.D1_BODY_D / 2, G.D1_MID[0] + G.D1_BODY_L / 2, G.D1_MID[1] + G.D1_BODY_D / 2, fc='#dcdcdc', ec='#000', lw=0.4, zorder=10)
    T(ax, G.D1_MID[0], G.D1_MID[1] - 2.0, 'D1 1N4007', ha='center', va='top', fontsize=4.0, color='w', zorder=10)
    # R1 330R liegend: beiger Koerper 6,3 x Ø 2,3 mit Farbringen orange-orange-braun
    ax.plot([G.R1_A[0], G.R1_B[0]], [G.R1_A[1], G.R1_B[1]], color='#c9c9c9', lw=1.3, solid_capstyle='round', zorder=8)
    R(ax, G.R1_MID[0] - G.R1_BODY_L / 2, G.R1_MID[1] - G.R1_BODY_D / 2, G.R1_MID[0] + G.R1_BODY_L / 2, G.R1_MID[1] + G.R1_BODY_D / 2, fc='#d9a066', ec='#7a5a2a', lw=0.6, zorder=9)
    for k, col in enumerate(['#e8731a', '#e8731a', '#6b3a16']):
        xr = G.R1_MID[0] - G.R1_BODY_L / 2 + 1.0 + 0.7 * k
        R(ax, xr, G.R1_MID[1] - G.R1_BODY_D / 2, xr + 0.35, G.R1_MID[1] + G.R1_BODY_D / 2, fc=col, ec='none', zorder=10)
    T(ax, G.R1_MID[0], G.R1_MID[1] - 2.0, 'R1 330R', ha='center', va='top', fontsize=4.0, color='w', zorder=10)
    holes(ax, False)
    # Display-Stiftleiste hinten, Taster-Beine
    ax.set_title('Rückseite (Ansicht von hinten)', fontsize=11)

def front(ax):
    m = True
    board(ax, m)
    layer(ax, 'F', m)
    # Display
    ang = Point(0, -2.5).buffer(19.0, 128)
    poly(ax, ang.union(box(-11.5, 10.5, 11.5, G.DISP_TAB_TOP)), True, fc='#0d0d0d', ec='#000', lw=1, zorder=6)
    C(ax, 0, -2.5, 17.6, True, fc='#1f2a33', ec='#555', lw=0.8, zorder=7)
    for k, col in enumerate(['#3fbf6f'] ):
        pass
    # Rundinstrument andeuten
    import numpy as np
    for a0, a1, col in [(-210, -90, '#2fbf5f'), (-90, -30, '#e6c229'), (-30, 30, '#d9382f')]:
        t = np.radians(np.linspace(a0, a1, 40))
        xs = 0 + 15.0 * np.cos(t); ys = -2.5 + 15.0 * np.sin(t)
        ax.plot(-xs, ys, color=col, lw=3.2, solid_capstyle='butt', zorder=8)
    T(ax, 0, -2.5 - 5.5, '780', ha='center', va='center', fontsize=17, color='w', weight='bold', zorder=9)
    T(ax, 0, -2.5 - 10.5, 'ppm', ha='center', va='center', fontsize=7, color='#cde', zorder=9)
    T(ax, 0, -2.5 + 6.5, '12 h', ha='center', va='center', fontsize=6, color='#8fb', zorder=9)
    ax.plot([-x for x in np.linspace(-10, 10, 30)], [3.5 + 3 * np.sin(i / 3) for i in range(30)], color='#9ef', lw=1.0, zorder=9)
    # Display-Pins/Leiste an der Fahne
    R(ax, -9.0, G.J1_Y - 1.25, 9.0, G.J1_Y + 1.25, fc='#1a1a1a', ec='k', lw=0.4, zorder=8)
    for (lbl, net), x in zip(G.J1, G.J1_X):
        C(ax, x, G.J1_Y, 0.55, True, fc=GOLD, ec='#7a5a1a', lw=0.3, zorder=9)
        T(ax, x, G.J1_Y - 1.7, lbl, True, ha='center', va='top', fontsize=4.6, color='#9aa', rotation=90, zorder=9)
    # Taster
    cx, cy = G.SW_C
    R(ax, cx - 3, cy - 3, cx + 3, cy + 3, True, fc='#bfc3c8', ec='#4a4d52', lw=0.8, zorder=7)
    C(ax, cx, cy, 1.9, True, fc='#2b2b2b', ec='#000', lw=0.6, zorder=8)
    for x, y, net in G.SW_PADS:
        C(ax, x, y, 0.9, True, fc=GOLD, ec='#7a5a1a', lw=0.3, zorder=6)
    # SK6812 5050 (SMD, vorn): weisser Koerper 5 x 5 mit gelber Linse, Pads an den Seiten, Pin 1 (VDD) mit Marke
    for x, y, net, lbl in G.LED_PADS:
        R(ax, x - G.LED_PAD_W / 2, y - G.LED_PAD_H / 2, x + G.LED_PAD_W / 2, y + G.LED_PAD_H / 2, True, fc=GOLD, ec='#7a5a1a', lw=0.3, zorder=6)
    R(ax, G.LED_C[0] - 2.5, G.LED_C[1] - 2.5, G.LED_C[0] + 2.5, G.LED_C[1] + 2.5, True, fc='#f4f4f0', ec='#777', lw=0.6, zorder=7)
    C(ax, G.LED_C[0], G.LED_C[1], 1.9, True, fc='#fff3a0', ec='#b8a020', lw=0.5, zorder=8)
    C(ax, G.LED_C[0] + 2.0, G.LED_C[1] + 2.0, 0.25, True, fc='#444', ec='none', zorder=9)
    T(ax, G.LED_C[0], G.LED_C[1] - 3.0, 'LED1 SK6812', True, ha='center', va='top', fontsize=4.2, color='#fff', zorder=9)
    # Schlitz und Pins der Stiftleisten (Lötseite vorn)
    poly(ax, G.SLOT, True, fc='#e8e8e8', ec='#0b2d18', lw=0.6, zorder=7)
    for name, shp, net, lays in G.pads():
        if name.split('.')[0] in ('U1', 'J2'):
            c = shp.centroid
            C(ax, c.x, c.y, 0.8, True, fc=GOLD, ec='#7a5a1a', lw=0.3, zorder=5)
            C(ax, c.x, c.y, 0.38, True, fc='#c8c8c8', ec='#888', lw=0.3, zorder=5.5)
    ax.set_title('Vorderseite (Ansicht von vorn)', fontsize=11)

fig, axs = plt.subplots(1, 2, figsize=(13, 9.8))
back(axs[0]); front(axs[1])
for a in axs:
    a.set_aspect('equal'); a.set_xlim(-30, 24); a.set_ylim(-32, 31); a.axis('off')
fig.suptitle('CO₂-Rundanzeige kompakt – bestückte Trägerplatine 44 × 56 mm (ESP32-C3 SuperMini, 1N4007, SK6812-LED)\nIllustration aus den Layoutdaten, kein Foto', fontsize=12)
fig.tight_layout()
fig.subplots_adjust(bottom=0.21, top=0.88)
# Seitenansicht D1 / R1 liegend (Detail, nicht maßstäblich zur Platine, Maße in mm)
ia = fig.add_axes([0.20, 0.03, 0.60, 0.14])
ia.set_aspect('equal'); ia.axis('off'); ia.set_xlim(-1.5, 24); ia.set_ylim(-2.2, 5.2)
ia.add_patch(Rectangle((-1.4, -1.6), 25.2, 1.6, fc=MASK, ec='#0b2d18'))                 # Platine
# D1: Raster 7,62, Koerper 5,0 x Ø 2,7, Kathodenring rechts
ia.add_patch(Rectangle((1.31, 0), 5.0, 2.7, fc='#222', ec='k'))
ia.add_patch(Rectangle((5.51, 0), 0.8, 2.7, fc='#dcdcdc', ec='k', lw=0.4))
ia.plot([0.0, 0.0, 1.31], [-1.6, 1.35, 1.35], color='#aaa', lw=1.4)
ia.plot([6.31, 7.62, 7.62], [1.35, 1.35, -1.6], color='#aaa', lw=1.4)
ia.text(3.8, 3.2, 'D1 1N4007 liegend\nRaster 7,62 · Körper 5,0 × Ø2,7', fontsize=6, ha='center', va='bottom')
# R1: Raster 10,16, Koerper 6,3 x Ø 2,3
x0 = 11.0
ia.add_patch(Rectangle((x0 + 1.93, 0), 6.3, 2.3, fc='#d9a066', ec='k'))
ia.plot([x0, x0, x0 + 1.93], [-1.6, 1.15, 1.15], color='#aaa', lw=1.2)
ia.plot([x0 + 8.23, x0 + 10.16, x0 + 10.16], [1.15, 1.15, -1.6], color='#aaa', lw=1.2)
ia.text(x0 + 5.1, 2.8, 'R1 330R liegend\nRaster 10,16 · Körper 6,3 × Ø2,3', fontsize=6, ha='center', va='bottom')
ia.text(0.0, -2.1, 'A', fontsize=6, ha='center'); ia.text(7.62, -2.1, 'K', fontsize=6, ha='center')
ia.text(x0, -2.1, '1', fontsize=6, ha='center'); ia.text(x0 + 10.16, -2.1, '2', fontsize=6, ha='center')
fig.savefig(os.path.join(HERE, 'platine_bestueckt.png'), dpi=150, facecolor='white')
