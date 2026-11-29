#!/usr/bin/env python3
"""
Einfacher Gitter-Router (A*/Dijkstra, 0,1-mm-Raster, 2 Lagen, Vias) fuer die zweilagige Traegerplatine.
Routet die Netze 5V, VDD, DIN, DIN0, 3V3 und ergaenzt Masse-Stitching-Vias; schreibt routing_auto.py
(wird von platine.py eingelesen). Aufruf:  python3 router.py
Abstaende: CLR/EDGE_CLR/Antennen-Sperrflaeche aus platine.py, Sicherheitszuschlag fuer die Rasterung.
"""
import heapq, math, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union

import platine as G

RES = 0.05                       # Raster fuer die Abstandsberechnung
X0, Y1 = -23.0, 29.0             # linke / obere Kante des Rasters
NXR, NYR = int(46.0 / RES), int(58.0 / RES)
GX0, GY0, GS = -22.0, -28.0, 0.1  # Routing-Gitter
NX, NY = 441, 561
MARGIN = 0.06
VIA_COST = 14.0
NBR = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
       (1, 1, 1.45), (1, -1, 1.45), (-1, 1, 1.45), (-1, -1, 1.45)]


def raster(shapes):
    im = Image.new('L', (NXR, NYR), 0)
    d = ImageDraw.Draw(im)
    for s in shapes:
        for g in getattr(s, 'geoms', [s]):
            if g.is_empty:
                continue
            d.polygon([((x - X0) / RES, (Y1 - y) / RES) for x, y in g.exterior.coords], fill=1)
            for it in g.interiors:
                d.polygon([((x - X0) / RES, (Y1 - y) / RES) for x, y in it.coords], fill=0)
    return np.array(im, dtype=bool)


def edt_mm(mask):
    """Abstand (mm) jedes Pixels zur naechsten gesetzten Zelle."""
    if not mask.any():
        return np.full(mask.shape, 99.0)
    return distance_transform_edt(~mask) * RES


def sample(arr):
    """Rasterarray (RES) auf das Routing-Gitter [NY, NX] abtasten."""
    xs = np.round((GX0 + GS * np.arange(NX) - X0) / RES).astype(int)
    ys = np.round((Y1 - (GY0 + GS * np.arange(NY))) / RES).astype(int)
    return arr[np.ix_(ys, xs)]


class State:
    def __init__(self):
        self.tracks = []   # (net, w, pts, lay)
        self.vias = []     # (net, x, y)

    def items(self):
        return G.copper_items(G.HAND_TRACES + self.tracks, self.vias)


BRD = G.board()
OUTSIDE = raster([G.box(-30, -35, 30, 35).difference(BRD)])
KEEP = raster([G.ANT_KEEPOUT])
D_EDGE = edt_mm(OUTSIDE)
D_KEEP = edt_mm(KEEP)


def masks(net, w, items):
    """Blockiert-Arrays [2,NY,NX] (Leiterbahn der Breite w) und via-Array, plus Kupfer des eigenen Netzes."""
    blk, vblk, own = [], [], []
    for lay in 'FB':
        foreign = [s for l, n, s, t, k in items if l == lay and n != net]
        mine = [s for l, n, s, t, k in items if l == lay and n == net]
        D_F = edt_mm(raster(foreign))
        for width, out in ((w, blk), (G.VIA_D, vblk)):
            b = (D_F < width / 2 + G.CLR + MARGIN) | (D_EDGE < width / 2 + G.EDGE_CLR + MARGIN) | (D_KEEP < width / 2 + MARGIN)
            out.append(sample(b))
        own.append(raster(mine))
    return np.array(blk), np.array(vblk), own


def route(net, w, term_pts, items, state, label=''):
    """Verbindet alle Anschluesse term_pts (Mittelpunkte) des Netzes, Anschluss 0 ist der Anfang des Baums."""
    for t in range(1, len(term_pts)):
        items = state.items()
        blk, vblk, own = masks(net, w, items)
        own_g = np.array([sample(o) for o in own])       # Kupfer des Netzes (Baum) auf dem Gitter
        # nur der Baum zaehlt als Ziel: Pads/Spuren des Netzes, die bereits mit Anschluss 0 verbunden sind
        tree = tree_mask(net, term_pts[:t], items)
        tgt = np.array([sample(x) for x in tree])
        px, py = term_pts[t]
        starts = []
        for lay in range(2):
            for dj in range(-6, 7):
                for di in range(-6, 7):
                    i = int(round((px - GX0) / GS)) + di
                    j = int(round((py - GY0) / GS)) + dj
                    if 0 <= i < NX and 0 <= j < NY and math.hypot(GX0 + i * GS - px, GY0 + j * GS - py) <= 0.5 \
                            and not blk[lay, j, i] and own_g[lay, j, i]:
                        starts.append((lay, j, i))
        if not starts:
            raise RuntimeError('%s: kein Startpunkt an %s' % (net, term_pts[t]))
        path = dijkstra(starts, tgt, blk, vblk, tree_center=term_pts[0] if t == 1 else None)
        if path is None:
            raise RuntimeError('%s: kein Weg zu Anschluss %d %s' % (net, t, term_pts[t]))
        add_path(state, net, w, path, (px, py), blk)
        print('  %-5s Anschluss %d: %d Knoten, %d Vias' % (net, t, len(path), sum(1 for a, b in zip(path, path[1:]) if a[0] != b[0])))


def tree_mask(net, term_pts, items):
    """Raster des mit term_pts[0] verbundenen Kupfers (einfach: alles Kupfer des Netzes; die Netze haben
    waehrend des Routings genau die bereits verbundenen Teile)."""
    out = []
    for lay in 'FB':
        mine = [s for l, n, s, t, k in items if l == lay and n == net and not is_unrouted_pad(s, term_pts)]
        out.append(raster(mine))
    return out


UNROUTED = []


def is_unrouted_pad(shape, term_pts):
    c = shape.centroid
    for p in UNROUTED:
        if abs(c.x - p[0]) < 0.01 and abs(c.y - p[1]) < 0.01:
            return True
    return False


def dijkstra(starts, tgt, blk, vblk, tree_center=None):
    INF = 1e18
    N = 2 * NY * NX
    dist = np.full(N, INF)
    prev = np.full(N, -1, dtype=np.int64)
    idx = lambda l, j, i: (l * NY + j) * NX + i
    heap = []
    for l, j, i in starts:
        k = idx(l, j, i)
        dist[k] = 0.0
        heap.append((0.0, k))
    heapq.heapify(heap)
    blkf = blk.reshape(-1)
    vblkf = vblk.reshape(-1)
    tgtf = tgt.reshape(-1)
    distl = dist.tolist() if False else None
    while heap:
        d, k = heapq.heappop(heap)
        if d > dist[k]:
            continue
        if tgtf[k] and prev[k] != -1 or (tgtf[k] and d > 0):
            # Ziel erreicht
            path = []
            while k != -1:
                l, r = divmod(k, NY * NX)
                j, i = divmod(r, NX)
                path.append((l, j, i))
                k = prev[k]
            return path[::-1]
        l, r = divmod(k, NY * NX)
        j, i = divmod(r, NX)
        for di, dj, c in NBR:
            ni, nj = i + di, j + dj
            if 0 <= ni < NX and 0 <= nj < NY:
                nk = idx(l, nj, ni)
                if blkf[nk]:
                    continue
                if di and dj and (blkf[idx(l, j, ni)] or blkf[idx(l, nj, i)]):
                    continue
                nd = d + c
                if nd < dist[nk]:
                    dist[nk] = nd
                    prev[nk] = k
                    heapq.heappush(heap, (nd, nk))
        # Via
        if not vblkf[k]:
            ok = idx(1 - l, j, i)
            if not blkf[ok] and not vblkf[ok]:
                nd = d + VIA_COST
                if nd < dist[ok]:
                    dist[ok] = nd
                    prev[ok] = k
                    heapq.heappush(heap, (nd, ok))
    return None


def simplify(path, blk):
    """Streckenzug in Gerade/45-Grad-Stuecke zusammenfassen (nur wenn frei), je Lage."""
    segs, cur = [], [path[0]]
    for p in path[1:]:
        if p[0] != cur[-1][0]:
            segs.append(cur)
            cur = [p]
        else:
            cur.append(p)
    segs.append(cur)
    out = []
    for sg in segs:
        lay = sg[0][0]
        pts = [(p[2], p[1]) for p in sg]
        res = [pts[0]]
        i = 0
        while i < len(pts) - 1:
            best = i + 1
            for j in range(len(pts) - 1, i, -1):
                dx, dy = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
                if not (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
                    continue
                n = max(abs(dx), abs(dy))
                sx, sy = dx / n, dy / n
                if all(not blk[lay, int(round(pts[i][1] + sy * s)), int(round(pts[i][0] + sx * s))] for s in range(n + 1)):
                    best = j
                    break
            res.append(pts[best])
            i = best
        out.append((lay, res))
    return out


def add_path(state, net, w, path, start_pt, blk):
    simp = simplify(path, blk)
    for k, (lay, pts) in enumerate(simp):
        xy = [(float(GX0 + i * GS), float(GY0 + j * GS)) for i, j in pts]
        if k == 0:
            xy = [start_pt] + xy
        if len(xy) >= 2:
            state.tracks.append((net, w, xy, 'FB'[lay]))
        if k + 1 < len(simp):
            state.vias.append((net, round(float(xy[-1][0]), 3), round(float(xy[-1][1]), 3)))


def pad_xy(name):
    for n, shp, net, lays in G.pads():
        if n == name:
            return (shp.centroid.x, shp.centroid.y)
    raise KeyError(name)


def main():
    st = State()
    W = G.W_PWR
    nets = [
        ('5V',   W,        ['U1.5V', 'D1.A']),
        ('DIN',  G.W_SIG,  ['LED.DIN', 'R1.2']),
        ('VDD',  W,        ['D1.K', 'LED.VDD']),
        ('DIN0', G.W_SIG,  ['U1.G5', 'R1.1']),
        ('3V3',  W,        ['U1.3V3', 'J1.VCC', 'J2.VIN']),
    ]
    for net, w, names in nets:
        pts = [pad_xy(n) for n in names]
        UNROUTED[:] = pts[1:]
        print('Netz', net)
        # nacheinander verbinden; nicht verbundene Pads zaehlen noch nicht als Baum
        for t in range(1, len(pts)):
            UNROUTED[:] = pts[t:]
            route_one(net, w, pts[:t], pts[t], st)
    stitch(st)
    write(st)


def route_gnd(st, padname):
    """Masse-Anschluss eines isolierten Pads (LED): Stichleitung (ggf. mit Via) bis in die grosse GND-Flaeche."""
    items = st.items()
    pours = {l: G.pour(l, items) for l in 'FB'}
    big = {}
    for l in 'FB':
        parts = sorted(getattr(pours[l], 'geoms', [pours[l]]), key=lambda g: -g.area)
        big[l] = parts[0].buffer(-0.45)
    blk, vblk, own = masks('GND', G.W_SIG, items)
    tgt = np.array([sample(raster([big[l]])) for l in 'FB'])
    own_g = np.array([sample(o) for o in own])
    px, py = pad_xy(padname)
    starts = [(lay, int(round((GY0 and (py - GY0) / GS))) + dj, int(round((px - GX0) / GS)) + di)
              for lay in range(2) for dj in range(-6, 7) for di in range(-6, 7)]
    starts = [(l, j, i) for l, j, i in starts if 0 <= i < NX and 0 <= j < NY
              and math.hypot(GX0 + i * GS - px, GY0 + j * GS - py) <= 0.5 and not blk[l, j, i] and own_g[l, j, i]]
    path = dijkstra(starts, tgt, blk, vblk)
    if path is None:
        raise RuntimeError('GND: kein Weg fuer ' + padname)
    add_path(st, 'GND', G.W_SIG, path, (px, py), blk)
    # Ende der Bahn liegt in der Flaeche: Bahn bis ins Innere gilt als verbunden
    print('  GND   -> %s: %d Knoten, %d Vias' % (padname, len(path), sum(1 for a, b in zip(path, path[1:]) if a[0] != b[0])))


def stitch(st):
    """Masse-Stitching-Vias (verbinden die GND-Flaechen beider Lagen) im Raster, wo beide Flaechen frei sind."""
    items = G.copper_items(G.HAND_TRACES + st.tracks, st.vias)
    pours = {l: G.pour(l, items) for l in 'FB'}
    both = pours['F'].intersection(pours['B']).buffer(-(G.VIA_D / 2 + 0.3))
    n = 0
    y = -24.0
    while y <= 26.0:
        x = -20.0
        while x <= 20.0:
            p = Point(x, y)
            if both.contains(p) and G.ANT_KEEPOUT.buffer(1.0).distance(p) > 0 and not G.ANT_KEEPOUT.buffer(1.0).contains(p):
                st.vias.append(('GND', x, y))
                n += 1
            x += 8.0
        y += 8.0
    print('Stitching-Vias:', n)


def route_one(net, w, tree_pts, new_pt, st):
    items = st.items()
    blk, vblk, own = masks(net, w, items)
    tree = tree_mask(net, tree_pts, items)
    tgt = np.array([sample(x) for x in tree])
    own_g = np.array([sample(o) for o in own])
    px, py = new_pt
    starts = []
    for lay in range(2):
        for dj in range(-6, 7):
            for di in range(-6, 7):
                i = int(round((px - GX0) / GS)) + di
                j = int(round((py - GY0) / GS)) + dj
                if 0 <= i < NX and 0 <= j < NY and math.hypot(GX0 + i * GS - px, GY0 + j * GS - py) <= 0.5 \
                        and not blk[lay, j, i] and own_g[lay, j, i]:
                    starts.append((lay, j, i))
    if not starts:
        raise RuntimeError('%s: kein Startpunkt an %s' % (net, new_pt))
    path = dijkstra(starts, tgt, blk, vblk)
    if path is None:
        raise RuntimeError('%s: kein Weg zu %s' % (net, new_pt))
    add_path(st, net, w, path, new_pt, blk)
    nv = sum(1 for a, b in zip(path, path[1:]) if a[0] != b[0])
    print('  %-5s -> (%.2f, %.2f): %d Knoten, %d Vias' % (net, px, py, len(path), nv))


def write(st):
    with open('routing_auto.py', 'w') as f:
        f.write('# Vom Router (router.py) erzeugt - nicht von Hand aendern.\n')
        f.write('AUTO_TRACES = [\n')
        for net, w, pts, lay in st.tracks:
            f.write('    (%r, %r, [%s], %r),\n' % (net, w, ', '.join('(%.3f, %.3f)' % p for p in pts), lay))
        f.write(']\nAUTO_VIAS = [\n')
        for net, x, y in st.vias:
            f.write('    (%r, %r, %r),\n' % (net, x, y))
        f.write(']\n')
    print('routing_auto.py geschrieben: %d Bahnen, %d Vias' % (len(st.tracks), len(st.vias)))


if __name__ == '__main__':
    main()
