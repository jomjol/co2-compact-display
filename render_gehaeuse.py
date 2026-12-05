#!/usr/bin/env python3
"""Vorschaubilder fuer das Kompakt-Gehaeuse: Schnitte (mit Bauteilen) und 3D-Ansichten.
Erzeugt gehaeuse/vorschau_schnitte.png und gehaeuse/vorschau_3d.png. Benoetigt: matplotlib, shapely, trimesh."""
import os
from functools import reduce

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPoly
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from shapely.geometry import Polygon

import build_gehaeuse as B
import layout_kompakt as L

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gehaeuse')
COL = {'Schale': '#b8b8b8', 'Deckel': '#7fb2e5', 'Knopf': '#f08a24', 'Abstandh.': '#e8554e', 'Lichtleiter': '#ffe45c', 'Display': '#5cb85c', 'Display-Stiftleiste': '#333333',
       'Traegerplatine': '#1f7a3a', 'Taster Gehaeuse': '#cc3399', 'Taster Stoessel': '#cc3399', 'Taster Beine': '#888888',
       'LED 5050': '#ffd92f', 'SuperMini': '#3a7fc1', 'USB-C-Buchse': '#aaaaaa', 'SuperMini-Stiftleisten': '#333333',
       'D1': '#444444', 'R1': '#d9a066', 'SCD30': '#fdae6b', 'SCD30-Stiftleiste': '#333333'}


def tm(man):
    return B.to_trimesh(man)


def section_polys(mesh, axis, value):
    """Schnitt eines Netzes mit der Ebene axis = value; liefert shapely-Flaeche in den beiden uebrigen Achsen (u, v)."""
    n = np.zeros(3)
    n[axis] = 1
    o = np.zeros(3)
    o[axis] = value
    path = mesh.section(plane_origin=o, plane_normal=n)
    if path is None:
        return None
    keep = [i for i in range(3) if i != axis]
    loops = []
    for pts in path.discrete:
        p = np.asarray(pts)[:, keep]
        if len(p) >= 4 and np.allclose(p[0], p[-1]):
            pg = Polygon(p)
            if pg.is_valid and pg.area > 1e-6:
                loops.append(pg)
    if not loops:
        return None
    loops.sort(key=lambda g: -g.area)
    return reduce(lambda a, b: a.symmetric_difference(b), loops)


def draw_section(ax, parts, axis, value, hv, title):
    """hv = (Achse waagerecht, Achse senkrecht) in Konstruktionskoordinaten (0=x, 1=y, 2=z)."""
    keep = [i for i in range(3) if i != axis]
    for name, mesh in parts:
        sp = section_polys(mesh, axis, value)
        if sp is None:
            continue
        for g in getattr(sp, 'geoms', [sp]):
            if g.geom_type != 'Polygon':
                continue
            def conv(coords):
                c = np.asarray(coords)
                return np.column_stack([c[:, keep.index(hv[0])], c[:, keep.index(hv[1])]])
            ax.add_patch(MplPoly(conv(g.exterior.coords), closed=True, fc=COL.get(name.split(' #')[0], '#cccccc'), ec='k', lw=0.4))
            for h in g.interiors:
                ax.add_patch(MplPoly(conv(h.coords), closed=True, fc='white', ec='k', lw=0.4))
    ax.set_aspect('equal')
    ax.autoscale_view()
    ax.grid(alpha=0.2)
    ax.set_title(title, fontsize=9)


def sections():
    shell, cover, btn, pipe, spc = B.build_shell(), B.build_cover(installed=True), B.build_button(), B.build_pipe(), B.build_spacer()
    parts = [('Schale', tm(shell)), ('Deckel', tm(cover)), ('Knopf', tm(btn)), ('Lichtleiter', tm(pipe)), ('Abstandh.', tm(spc))]
    parts += [(n, tm(g)) for n, g in B.ghosts().items()]
    fig, axs = plt.subplots(1, 5, figsize=(30, 8))
    draw_section(axs[0], parts, 0, L.BTN_X, (2, 1), 'Schnitt x = %.1f (Druckknopf): z waagerecht, y senkrecht' % L.BTN_X)
    axs[0].set_xlim(-4, 24); axs[0].set_ylim(5, 32)
    draw_section(axs[1], parts, 1, B.USB_Y, (2, 0), 'Schnitt y = %.1f (USB-C): z waagerecht, x senkrecht' % B.USB_Y)
    axs[1].set_xlim(-2, 24); axs[1].set_ylim(-26, 26)
    draw_section(axs[2], parts, 1, -15.0, (2, 0), 'Schnitt y = -15 (SCD30, Lueftung): z waagerecht, x senkrecht')
    axs[2].set_xlim(-2, 24); axs[2].set_ylim(-26, 26)
    draw_section(axs[3], parts, 0, L.LED_X, (2, 1), 'Schnitt x = %.1f (LED, Lichtkanal): z waagerecht, y senkrecht' % L.LED_X)
    axs[3].set_xlim(-2, 24); axs[3].set_ylim(5, 32)
    draw_section(axs[4], parts, 0, -3.0, (2, 1), 'Schnitt x = -3 (Display, Ring, Abstandshalter, Frontpfosten): z waagerecht, y senkrecht')
    axs[4].set_xlim(-2, 24); axs[4].set_ylim(-30, 30)
    fig.suptitle('Kompakt-Gehaeuse %.1f x %.1f x %.1f mm - Front links (z = 0), Deckel rechts' % (B.W_OUT, B.H_OUT, B.TOTAL_D), fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'vorschau_schnitte.png'), dpi=130)
    plt.close(fig)


def shade_collection(mesh, color, offset=(0, 0, 0)):
    """Netz in Konstruktionskoordinaten -> Plot-Koordinaten (u, v, w) = (x, z, y), rechtshaendig, w = oben."""
    v = mesh.vertices[:, [0, 2, 1]] + np.array(offset)
    tri = v[mesh.faces]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
    # Normalen zeigen wegen der Handedness teils nach innen: Richtung per Schwerpunkt korrigieren
    cen = tri.mean(axis=1)
    sign = np.sign(np.einsum('ij,ij->i', nrm, cen - v.mean(axis=0)))
    light = np.array([-0.4, -0.7, 0.6])
    light /= np.linalg.norm(light)
    lam = np.clip(np.abs(nrm @ light), 0, 1)
    base = np.array(matplotlib.colors.to_rgb(color))
    cols = np.clip(base[None, :] * (0.35 + 0.65 * lam[:, None]), 0, 1)
    pc = Poly3DCollection(tri, facecolors=cols, edgecolors='none', linewidths=0)
    return pc


def views():
    shell, cover, btn, pipe, spc = B.build_shell(), B.build_cover(), B.build_button(), B.build_pipe(), B.build_spacer()
    ms, mc, mb, mp, msp = tm(shell), tm(cover), tm(btn), tm(pipe), tm(spc)
    fig = plt.figure(figsize=(18, 8))
    # Ansicht 1: von vorn (Front, Knopf, Fenster)
    ax = fig.add_subplot(1, 2, 1, projection='3d', computed_zorder=False)
    ax.add_collection3d(shade_collection(ms, COL['Schale']))
    # Knopf und Lichtleiter schliessen buendig ab: nur ihre Oberseiten als Scheiben zeichnen
    for (cx, cy, r, c) in ((L.LED_X, L.LED_Y, B.PIPE_D / 2, COL['Lichtleiter']),):
        t = np.linspace(0, 2 * np.pi, 48)
        disc = np.column_stack([cx + r * np.cos(t), np.full_like(t, -0.05), cy + r * np.sin(t)])
        ax.add_collection3d(Poly3DCollection([disc], facecolors=c, edgecolors='k', linewidths=0.4))
    ax.add_collection3d(shade_collection(mb, COL['Knopf']))
    ax.view_init(elev=24, azim=-62)
    ax.set_title('Front: Knopf (orange) 1 mm erhaben, Lichtleiter (gelb) bündig', fontsize=10)
    # Ansicht 2: Explosion von hinten
    ax2 = fig.add_subplot(1, 2, 2, projection='3d', computed_zorder=False)
    ax2.add_collection3d(shade_collection(mc, COL['Deckel'], offset=(0, 30, 0)))
    ax2.add_collection3d(shade_collection(ms, COL['Schale']))
    ax2.add_collection3d(shade_collection(mb, COL['Knopf'], offset=(0, -12, 0)))
    ax2.add_collection3d(shade_collection(mp, COL['Lichtleiter'], offset=(0, -12, 0)))
    ax2.add_collection3d(shade_collection(msp, COL['Abstandh.'], offset=(0, -12, 0)))
    ax2.view_init(elev=24, azim=-120)
    ax2.set_title('Explosion: Knopf, Lichtleiter, Abstandshalter vor der Schale, Deckel dahinter', fontsize=10)
    for a, zr in ((ax, (-1, B.TOTAL_D)), (ax2, (-14, B.TOTAL_D + 30))):
        a.set_xlim(-26, 26); a.set_ylim(*zr); a.set_zlim(-30, 30)
        a.set_box_aspect((52, zr[1] - zr[0], 60))
        a.set_axis_off()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'vorschau_3d.png'), dpi=120)
    plt.close(fig)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    sections()
    views()
    print('Vorschaubilder in', OUT)
