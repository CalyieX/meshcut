"""F-blind Einzelfall nachbauen (nach dem blinden Lauf, nur Ursache, keine Aenderung am gemessenen Stand)."""
import sys, json, tempfile
from pathlib import Path
code = sys.argv[1]
sys.path[:0] = [code, code + "/bench", code + "/bench/ki"]
import numpy as np
import common, corpus, metrics, real_bench as rb
import kkmeshcut as mc, kkmeshcut_edit as ed
from run_fill import punched_obj
man = corpus.manifest()
names = man["sets"]["F-blind"]
MODEL = sys.argv[3]
fi = int(sys.argv[4]); frac = (0.01, 0.03, 0.06)[fi]; mi = names.index(MODEL)
V0, T0 = corpus.load(man["models"][MODEL], str(common.DEFAULT_CACHE))
n = max(8, int(frac * len(T0)))
patch = rb.grow_patch(T0, np.arange(len(V0)), n, 40000 + mi * 10 + fi)
d = Path(tempfile.mkdtemp())
(d / "in.obj").write_bytes(punched_obj(V0, T0, patch))
log = []
orig = ed._patch_findings
ed._patch_findings = lambda sc, Pr, X, t, o: (lambda r: (log.append((np.asarray(X).copy(), [tuple(x) for x in t], len(Pr), r)), r)[1])(orig(sc, Pr, X, t, o))
r = mc.remove(d / "in.obj", name="patch", out=d / "o.obj", filler=sys.argv[2] if len(sys.argv) > 2 else "command")
print(r["verdict"], r["reason"])
from scipy.spatial import cKDTree
tree = cKDTree(V0[T0].mean(1)); tn = metrics.tri_normals(V0, T0)
for X, tris, m, res in log:
    T = np.array(tris); P = X[T]
    nr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nn = nr / np.linalg.norm(nr, axis=1)[:, None]
    _, near = tree.query(P.mean(1))
    ang = np.degrees(np.arccos(np.clip((nn * tn[near]).sum(1), -1, 1)))
    bad = np.nonzero(ang > 90)[0]
    print("Loch: Rand %d, Dreiecke %d, neue Punkte %d, Befund Werkzeug %s, >90 zur Wahrheit %d" % (m, len(T), len(X) - m, res, len(bad)))
    # Nachbarwinkel je schlechtem Dreieck
    own = {}
    for i, (a, b, c) in enumerate(tris):
        for u, v in ((a, b), (b, c), (c, a)): own[(u, v)] = i
    for i in bad:
        a, b, c = tris[i]
        nb = [own.get((v, u)) for u, v in ((a, b), (b, c), (c, a))]
        nba = [round(float(np.degrees(np.arccos(np.clip(nn[i] @ nn[j], -1, 1)))), 1) if j is not None else None for j in nb]
        onrim = sum(1 for x in (a, b, c) if x < m)
        print("  Dreieck %d: zur Wahrheit %.1f Grad, Randpunkte %d, Winkel zu Nachbarn %s, Flaeche %.3g, naechstes Wahrheitsdreieck-Abstand %.3g" % (
            i, ang[i], onrim, nba, np.linalg.norm(nr[i]) / 2, tree.query(P[i].mean(0))[0]))
    print("  Winkel zur Wahrheit: Median %.1f, 90%% %.1f, max %.1f" % (np.median(ang), np.percentile(ang, 90), ang.max()))
# Winkel zur behaltenen Flaeche ueber die Randkante (k -> k+1), fuer die schlechten Dreiecke
rest = [i for i in range(len(T0)) if i not in set(patch)]
from collections import defaultdict
ekeep = defaultdict(list)
key = lambda p: tuple(np.round(p, 12))
for i in rest:
    t = T0[i]
    for k in range(3):
        ekeep[(key(V0[t[k]]), key(V0[t[(k + 1) % 3]]))].append(i)
for X, tris, m, res in log:
    T = np.array(tris); P = X[T]
    nr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nn = nr / np.linalg.norm(nr, axis=1)[:, None]
    worst = []
    for i, (a, b, c) in enumerate(tris):
        for u, v in ((a, b), (b, c), (c, a)):
            if u < m and v == (u + 1) % m:
                js = ekeep.get((key(X[v]), key(X[u])), [])
                for j in js:
                    worst.append((float(np.degrees(np.arccos(np.clip(nn[i] @ tn[j], -1, 1)))), i))
    worst.sort(reverse=True)
    print("  Randkanten-Winkel Fuellung/Rest (groesste):", [(round(w, 1), i) for w, i in worst[:6]], "von", len(worst))
# Duenne Wand? je umgeklapptem Dreieck: naechstes Wahrheitsdreieck mit gleicher Richtung (<90 Grad) und dessen Abstand
for X, tris, m, res in log:
    T = np.array(tris); P = X[T]
    nr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nn = nr / np.linalg.norm(nr, axis=1)[:, None]
    _, near = tree.query(P.mean(1))
    ang = np.degrees(np.arccos(np.clip((nn * tn[near]).sum(1), -1, 1)))
    for i in np.nonzero(ang > 90)[0]:
        dd, ii = tree.query(P[i].mean(0), k=200)
        same = [(d_, j) for d_, j in zip(dd, ii) if tn[j] @ nn[i] > 0]
        print("  Dreieck %d: naechstes gegenlaeufig %.4g, naechstes gleichlaeufig %s, Diagonale %.4g" % (i, dd[0], ("%.4g (Winkel %.1f)" % (same[0][0], np.degrees(np.arccos(np.clip(tn[same[0][1]] @ nn[i], -1, 1))))) if same else "keins unter 200", np.linalg.norm(V0.max(0) - V0.min(0))))
