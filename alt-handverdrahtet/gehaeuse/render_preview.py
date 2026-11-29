#!/usr/bin/env python3
"""Vorschaubilder: schattierte Ansichten und Querschnitt durch das Gehaeuse."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon
import build_case as b


def mesh_arrays(man):
    m = man.to_mesh()
    v = np.asarray(m.vert_properties)[:, :3].astype(float)
    f = np.asarray(m.tri_verts)
    return v, f


def rot(yaw, pitch):
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    cp, sp = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return rx @ ry


def shade_polys(objs, yaw, pitch, ax):
    """objs: Liste (verts, faces, basisfarbe, offset). Painter-Algorithmus."""
    R = rot(yaw, pitch)
    L = np.array([-0.35, 0.55, -0.75]); L /= np.linalg.norm(L)
    polys, cols, depth = [], [], []
    for v, f, col, off in objs:
        vv = (v + np.array(off)) @ R.T
        tri = vv[f]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nl = np.linalg.norm(n, axis=1, keepdims=True); nl[nl == 0] = 1
        n = n / nl
        vis = n[:, 2] < 0.0          # Betrachter blickt entlang +z
        lam = np.clip(n @ L, 0, 1)
        shade = 0.30 + 0.70 * lam
        for t, s, d in zip(tri[vis], shade[vis], tri[vis][:, :, 2].mean(axis=1)):
            polys.append(t[:, :2]); cols.append(np.append(np.array(col) * s, 1.0)); depth.append(d)
    order = np.argsort(-np.array(depth))
    pc = PolyCollection([polys[i] for i in order], facecolors=[cols[i] for i in order],
                        edgecolors='none', linewidths=0)
    ax.add_collection(pc)
    ax.autoscale_view(); ax.set_aspect('equal'); ax.axis('off')


def section(parts, ghosts, x_cut, ax, title):
    """Schnitt in der Ebene x = x_cut. Horizontal = z (Tiefe), vertikal = y."""
    def sl(man):
        rotm = man.rotate([0, -90, 0])            # x -> z
        cs = rotm.slice(x_cut)
        return cs.to_polygons()
    for man, col, alpha in parts + ghosts:
        for poly in sl(man):
            p = np.array(poly)
            ax.add_patch(Polygon(np.c_[-p[:, 0], p[:, 1]], closed=True, facecolor=col, edgecolor='k',
                                 linewidth=0.4, alpha=alpha))
    ax.set_aspect('equal'); ax.autoscale_view()
    ax.set_xlabel('z (Tiefe) [mm]'); ax.set_ylabel('y [mm]'); ax.set_title(title, fontsize=10)
    ax.grid(alpha=0.2)


def main():
    shell, boss = b.build_shell()
    cover = b.build_cover(boss)
    gh = b.ghosts()
    sv, sf = mesh_arrays(shell)
    cv, cf = mesh_arrays(cover)

    # 1) Schraeg von vorne, zusammengebaut
    fig, axs = plt.subplots(1, 3, figsize=(16, 7), facecolor='white')
    shade_polys([(sv, sf, (0.80, 0.82, 0.86), (0, 0, 0)), (cv, cf, (0.55, 0.62, 0.78), (0, 0, 0))],
                -28, 18, axs[0])
    axs[0].set_title('Vorderansicht (zusammengebaut)', fontsize=10)
    # 2) Von hinten, Deckel abgehoben
    shade_polys([(sv, sf, (0.80, 0.82, 0.86), (0, 0, 0)), (cv, cf, (0.55, 0.62, 0.78), (0, 0, 34))],
                -155, 35, axs[1])
    axs[1].set_title('Rueckansicht, Deckel abgehoben', fontsize=10)
    # 3) Innenleben der Schale mit Bauteilen (ohne Deckel), von hinten
    cols = {'Display': (0.2, 0.7, 0.3), 'ESP32': (0.1, 0.55, 0.6), 'SCD30': (0.95, 0.55, 0.15),
            'Taster': (0.8, 0.2, 0.2), 'LED': (0.9, 0.9, 0.2), 'USB-Stecker': (0.4, 0.4, 0.4)}
    objs = [(sv, sf, (0.80, 0.82, 0.86), (0, 0, 0))]
    for k, man in gh.items():
        gv, gf = mesh_arrays(man)
        objs.append((gv, gf, cols[k], (0, 0, 0)))
    # Bauteile liegen im Innenraum -> Schale halbtransparent nicht moeglich, daher Schnitt-Ansicht unten
    for ax in axs[:2]:
        pass
    shade_polys(objs[:1], -155, 35, axs[2])
    axs[2].set_title('Innenraum der Frontschale (Deckel entfernt)', fontsize=10)
    fig.tight_layout()
    fig.savefig('vorschau_ansichten.png', dpi=110)

    # 4) Querschnitte
    fig, axs = plt.subplots(1, 2, figsize=(16, 8), facecolor='white')
    gcol = {'Display': '#33b34d', 'ESP32': '#1a8c99', 'SCD30': '#f28c26', 'Taster': '#cc3333',
            'LED': '#e6e633', 'USB-Stecker': '#888888'}
    for ax, xc, ttl in ((axs[0], b.SCD_X0 + b.SCD_L / 2, 'Schnitt x = %.1f (Display, ESP32, Trennwand, SCD30)' % (b.SCD_X0 + b.SCD_L / 2)),
                        (axs[1], b.BTN_X, 'Schnitt x = %.1f (Taster)' % b.BTN_X)):
        section([(shell, '#c9ced6', 1.0), (cover, '#8ea0c8', 1.0)],
                [(g, gcol[k], 0.65) for k, g in gh.items()], xc, axs[0] if ax is axs[0] else axs[1], ttl)
    fig.tight_layout()
    fig.savefig('vorschau_schnitt.png', dpi=110)
    print('ok')


if __name__ == '__main__':
    main()
