"""Masse und Statistik des KI-Niveau-Pruefstands (Plan 1.2-1.4).

Segmentierung: klassenagnostisches, flaechengewichtetes mIoU in beide Richtungen (Vorbild: mIoU-Protokoll von PartObjaverse-Tiny, aber OHNE
Orakel-Auswahl), Rand-Index-Fehler nach Chen, Golovinskiy, Funkhouser 2009 (flaechengewichtet), Verhaeltnis der Teilezahl.
Fuellen: Abweichung/Normale/offene Kanten wie bench/real_bench.py, dazu Rest-unveraendert (H1), umgeklappte Dreiecke, Selbstueberschneidung.
Statistik: gepaarter Bootstrap ueber Modelle, McNemar exakt, Wilson.
"""
import math

import numpy as np


# ============================================================================= Segmentierung
def face_areas(V, F):
    V, F = np.asarray(V, float), np.asarray(F, np.int64)
    return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def contingency(ref, pred, w):
    ref, pred = np.asarray(ref, np.int64), np.asarray(pred, np.int64)
    ru, ri = np.unique(ref, return_inverse=True)
    pu, pi = np.unique(pred, return_inverse=True)
    M = np.zeros((len(ru), len(pu)))
    np.add.at(M, (ri, pi), w)
    return M


def seg_scores(ref, pred, area):
    """Rueckgabe: dict miou (Mittel beider Richtungen), miou_ref (je Referenzteil das beste Vorhersageteil), miou_pred, rand_fehler, teile_verh."""
    w = np.asarray(area, float)
    if w.sum() <= 0:
        w = np.ones(len(w))
    M = contingency(ref, pred, w)
    a, b = M.sum(axis=1), M.sum(axis=0)
    union = a[:, None] + b[None, :] - M
    iou = np.where(union > 0, M / np.maximum(union, 1e-300), 0.0)
    A = w.sum()
    m_ref = float((a * iou.max(axis=1)).sum() / A)
    m_pred = float((b * iou.max(axis=0)).sum() / A)
    rand = float(((a ** 2).sum() + (b ** 2).sum() - 2 * (M ** 2).sum()) / A ** 2)
    return {"miou": (m_ref + m_pred) / 2, "miou_ref": m_ref, "miou_pred": m_pred, "rand_fehler": rand, "teile_verh": M.shape[1] / M.shape[0]}


# ============================================================================= Fuellen
def tri_normals(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-300)


def tri_key_list(V, T):
    """Dreiecke als Koordinatentupel (Ecken zyklisch normiert, Umlaufrichtung bleibt) - fuer den Bitvergleich ausserhalb des Lochs."""
    P = np.asarray(V, float)[np.asarray(T, np.int64)].tolist()
    out = []
    for t in P:
        rows = [tuple(r) for r in t]
        k = min(range(3), key=lambda i: rows[i])
        out.append(tuple(rows[k:] + rows[:k]))
    return out


def tri_keys(V, T):
    return set(tri_key_list(V, T))


def outside_unchanged(V0, T0, kept_idx, V1, T1):
    """H1: Jedes behaltene Originaldreieck kommt im Ergebnis mit exakt denselben Koordinaten und derselben Umlaufrichtung vor.
    Rueckgabe: (Anteil unveraendert, Anzahl fehlend/veraendert)."""
    want = tri_keys(V0, np.asarray(T0)[list(kept_idx)])
    got = tri_keys(V1, T1)
    miss = len(want - got)
    return 1.0 - miss / max(1, len(want)), miss


def _tri_tri(p, q):
    """Schnitt zweier Dreiecke (je 3x3), ohne gemeinsame Ecken. Separating-Axis-Test (13 Achsen) - exakt genug fuer die Pruefung."""
    ep = [p[1] - p[0], p[2] - p[1], p[0] - p[2]]
    eq = [q[1] - q[0], q[2] - q[1], q[0] - q[2]]
    axes = [np.cross(ep[0], ep[1]), np.cross(eq[0], eq[1])] + [np.cross(a, b) for a in ep for b in eq]
    scale = max(float(np.abs(p).max()), float(np.abs(q).max()), 1e-300)
    for ax in axes:
        n = float(np.linalg.norm(ax))
        if n <= 1e-12 * scale * scale:
            continue
        ax = ax / n
        a, b = p @ ax, q @ ax
        if a.max() < b.min() - 1e-12 * scale or b.max() < a.min() - 1e-12 * scale:
            return False
    return True


def self_intersections(V, T, focus, budget_s=120.0, complete=None):
    """Anzahl Paare (Dreieck aus `focus`, beliebiges Dreieck), die sich schneiden, ohne eine Ecke zu teilen (Eckpunkte nach Lage verglichen).
    Zeitbudget: ist es erschoepft, wird abgebrochen und complete[0] = False gesetzt (wenn eine Liste uebergeben wurde)."""
    import time
    t0 = time.time()
    V, T = np.asarray(V, float), np.asarray(T, np.int64)
    _, pid = np.unique(V, axis=0, return_inverse=True)
    pid = pid.reshape(-1)
    P = V[T]
    lo, hi = P.min(axis=1), P.max(axis=1)
    focus = list(focus)
    fset = set(focus)
    hits = 0
    for i in focus:
        if time.time() - t0 > budget_s:
            if complete is not None:
                complete[0] = False
            return hits
        cand = np.nonzero((lo <= hi[i]).all(axis=1) & (hi >= lo[i]).all(axis=1))[0]
        si = set(pid[T[i]].tolist())
        for j in cand.tolist():
            if j == i or (j in fset and j < i):
                continue
            if si & set(pid[T[j]].tolist()):
                continue
            if _tri_tri(P[i], P[j]):
                hits += 1
    return hits


def _tri_tri_batch(P, Q):
    """Dieselbe Rechnung wie _tri_tri, fuer viele Paare (P[i], Q[i]) auf einmal (nur schneller, gleiches Ergebnis)."""
    ep = [P[:, 1] - P[:, 0], P[:, 2] - P[:, 1], P[:, 0] - P[:, 2]]
    eq = [Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 1], Q[:, 0] - Q[:, 2]]
    axes = [np.cross(ep[0], ep[1]), np.cross(eq[0], eq[1])] + [np.cross(a, b) for a in ep for b in eq]
    scale = np.maximum(np.maximum(np.abs(P).max(axis=(1, 2)), np.abs(Q).max(axis=(1, 2))), 1e-300)
    hit = np.ones(len(P), bool)
    for ax in axes:
        n = np.linalg.norm(ax, axis=1)
        use = n > 1e-12 * scale * scale
        u = ax / np.where(use, n, 1.0)[:, None]
        a = np.einsum("kij,kj->ki", P, u)
        b = np.einsum("kij,kj->ki", Q, u)
        sep = (a.max(axis=1) < b.min(axis=1) - 1e-12 * scale) | (b.max(axis=1) < a.min(axis=1) - 1e-12 * scale)
        hit &= ~(use & sep)
    return hit


def self_intersections_fast(V, T, focus):
    """Wie self_intersections (gleiche Paare, gleicher Test), vektorisiert und ohne Zeitbudget."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64)
    _, pid = np.unique(V, axis=0, return_inverse=True)
    pid = pid.reshape(-1)
    PT = pid[T]
    P = V[T]
    lo, hi = P.min(axis=1), P.max(axis=1)
    focus = np.asarray(list(focus), np.int64)
    isf = np.zeros(len(T), bool)
    isf[focus] = True
    hits = 0
    for i in focus.tolist():
        cand = np.nonzero((lo <= hi[i]).all(axis=1) & (hi >= lo[i]).all(axis=1))[0]
        cand = cand[(cand != i) & ~(isf[cand] & (cand < i))]
        if not len(cand):
            continue
        share = (PT[cand][:, :, None] == PT[i][None, None, :]).any(axis=(1, 2))
        cand = cand[~share]
        if len(cand):
            hits += int(_tri_tri_batch(np.repeat(P[i][None], len(cand), axis=0), P[cand]).sum())
    return hits


def dist_to_mesh_near(points, V, F):
    """Wie kkmeshcut.dist_to_mesh, aber nur gegen Dreiecke im Huellquader der Punkte, erweitert um den groessten Abstand zum naechsten
    Eckpunkt (eine obere Schranke des wahren Abstands): dasselbe Ergebnis, weniger Rechnung."""
    import kkmeshcut as mc
    from scipy.spatial import cKDTree
    pts = np.asarray(points, float).reshape(-1, 3)
    V, F = np.asarray(V, float), np.asarray(F, np.int64)
    used = np.unique(F)
    ub, _ = cKDTree(V[used]).query(pts)
    r = float(ub.max()) * (1 + 1e-9) + 1e-300
    lo, hi = pts.min(axis=0) - r, pts.max(axis=0) + r
    PT = V[F]
    sel = (PT.max(axis=1) >= lo).all(axis=1) & (PT.min(axis=1) <= hi).all(axis=1)
    return mc.dist_to_mesh(pts, V, F[sel])


DETAIL_GRENZE = 10.0    # Grad; eingefroren 13.12.2026 vor dem ersten Fuell-Lauf (BLIND_FUELLER.md): Band-Restwinkel darueber = Umgebung "Detail"


def band_triangles(T, patch, layers=3):
    """Dreiecke ausserhalb des Flecks in `layers` Ringen um den Lochrand (Rand + zwei Ringe)."""
    T = np.asarray(T, np.int64)
    inpatch = np.zeros(len(T), bool)
    inpatch[list(patch)] = True
    rest = ~inpatch
    verts = set(T[inpatch].reshape(-1).tolist()) & set(T[rest].reshape(-1).tolist())        # Randpunkte
    band = np.zeros(len(T), bool)
    for _ in range(layers):
        vm = np.zeros(int(T.max()) + 1, bool)
        vm[list(verts)] = True
        layer = rest & vm[T].any(axis=1)
        band |= layer
        verts = set(T[band].reshape(-1).tolist())
    return np.nonzero(band)[0]


def detail_angle(V, T, tris):
    """Oberflaechendetail im Band: flaechengewichteter mittlerer Winkel (Grad) zwischen den Dreiecksnormalen und der Normale einer
    quadratischen Hoehenflaeche, die durch die Bandpunkte gelegt wird. Glatte (auch gekruemmte) Umgebung -> klein; Falten/Relief -> gross."""
    V, T = np.asarray(V, float), np.asarray(T, np.int64)[np.asarray(tris, np.int64)]
    if len(T) < 6:
        return 90.0
    P = V[T]
    cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(cr, axis=1) / 2
    n = cr.sum(axis=0)
    if float(np.linalg.norm(n)) <= 1e-300 or area.sum() <= 0:
        return 90.0
    n = n / np.linalg.norm(n)
    a = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    vid = np.unique(T)
    c = V[vid].mean(axis=0)
    s = float(np.linalg.norm(V[vid].max(axis=0) - V[vid].min(axis=0))) or 1.0
    Q = (V[vid] - c) / s
    u, v, w = Q @ a, Q @ b, Q @ n
    A = np.stack([u * u, u * v, v * v, u, v, np.ones_like(u)], axis=1)
    coef = np.linalg.lstsq(A, w, rcond=None)[0]
    C = (P.mean(axis=1) - c) / s
    cu, cv = C @ a, C @ b
    du = 2 * coef[0] * cu + coef[1] * cv + coef[3]
    dv = coef[1] * cu + 2 * coef[2] * cv + coef[4]
    fn = -du[:, None] * a[None, :] - dv[:, None] * b[None, :] + n[None, :]
    fn /= np.linalg.norm(fn, axis=1, keepdims=True)
    tn = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-300)
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", tn, fn), -1, 1)))
    return float((ang * area).sum() / area.sum())


# ============================================================================= Statistik
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def mcnemar_exact(b, c):
    """Zweiseitiger exakter McNemar-Test: b = nur A gut, c = nur B gut."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def paired_bootstrap(groups, n_boot=10000, seed=12345):
    """groups: Liste je Modell von Differenzen (ein oder mehrere Faelle je Modell). Resampling ueber Modelle, Statistik = Mittel aller Faelle.
    Rueckgabe: (Mittel, untere, obere Grenze des 95-%-Intervalls)."""
    groups = [np.asarray(g, float) for g in groups if len(g)]
    if not groups:
        return (float("nan"),) * 3
    rng = np.random.default_rng(seed)
    sums = np.array([g.sum() for g in groups])
    cnts = np.array([len(g) for g in groups])
    idx = rng.integers(0, len(groups), size=(n_boot, len(groups)))
    stats = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    return float(sums.sum() / cnts.sum()), float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))
