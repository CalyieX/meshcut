"""M1 kleinster Versuch: Normalenfehler des Fuellers je Abstand vom Lochrand (Ring 0 = am Rand).
Aufruf: py mc_diag.py <worktree> <modell> <anteil> <idx>"""
import sys, tempfile
from pathlib import Path
import numpy as np
W = Path(sys.argv[1]); sys.path.insert(0, str(W)); sys.path.insert(0, str(W / "bench"))
import real_bench as rb, edit_bench as eb, kkmeshcut as mc, kkmeshcut_edit as ed
name, frac, idx = sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
src = Path(r"C:\Users\borro\AppData\Local\Temp\claude\s\933665602394\scratchpad\mc_cache") / (name + ".obj")
work = Path(tempfile.mkdtemp())
row = rb.run_case(name, src, frac, work, idx)
print(W.name, name, frac, {k: row.get(k) for k in ("verdict", "abweichung", "normale_grad", "gestanzt", "grund")})
sc0 = ed.read_scene(src); T0, _ = sc0.triangles()
out = work / ("%s_%g_out.obj" % (name, frac))
if not out.exists():
    sys.exit()
sc1 = ed.read_scene(out)
n_rest = len(T0) - row["gestanzt"]
fill = eb.new_triangles(sc1, n_rest)
cen_t, cen_f = sc0.V[T0].mean(axis=1), sc1.V[fill].mean(axis=1)
near = np.argmin(((cen_f[:, None, :] - cen_t[None, :, :]) ** 2).sum(axis=2), axis=1)
cosang = np.einsum("ij,ij->i", eb.tri_normals(sc1.V, fill), eb.tri_normals(sc0.V, T0)[near])
ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
# Ring je Fuelldreieck: Abstand (in Dreiecksschritten) zu einem Dreieck, das eine Randkante (Kante zu Restflaeche) hat
pid1 = ed.position_ids(sc1)
F = [tuple(int(pid1[x]) for x in t) for t in fill]
rest_edges = set()
T1, _ = sc1.triangles()
fillset = set(map(tuple, fill.tolist())) if hasattr(fill, "tolist") else set()
for t in T1[:n_rest]:
    p = [int(pid1[x]) for x in t]
    for k in range(3):
        a, b = p[k], p[(k + 1) % 3]; rest_edges.add((min(a, b), max(a, b)))
edges = {}
for i, p in enumerate(F):
    for k in range(3):
        a, b = p[k], p[(k + 1) % 3]; edges.setdefault((min(a, b), max(a, b)), []).append(i)
ring = np.full(len(F), -1)
front = [i for i, p in enumerate(F) if any((min(p[k], p[(k + 1) % 3]), max(p[k], p[(k + 1) % 3])) in rest_edges for k in range(3))]
for i in front: ring[i] = 0
r = 0
while front:
    nxt = []
    for i in front:
        p = F[i]
        for k in range(3):
            for j in edges[(min(p[k], p[(k + 1) % 3]), max(p[k], p[(k + 1) % 3]))]:
                if ring[j] < 0: ring[j] = r + 1; nxt.append(j)
    front, r = nxt, r + 1
print("Fuelldreiecke", len(F), "Winkel Mittel %.1f Median %.1f max %.1f" % (ang.mean(), np.median(ang), ang.max()))
for k in range(ring.max() + 1):
    m = ring == k
    if m.any(): print("  Ring %d: n %4d  Mittel %5.1f  Median %5.1f  >60 Grad %d" % (k, m.sum(), ang[m].mean(), np.median(ang[m]), (ang[m] > 60).sum()))
# Kontrolle: ist die Wahrheit selbst so verwinkelt? Spannweite der Originalnormalen im gestanzten Fleck
pn = eb.tri_normals(sc0.V, T0)[near]
print("Originalnormalen unter der Fuellung: Streuung um Mittel %.1f Grad" % np.degrees(np.arccos(np.clip(pn @ (pn.mean(0) / np.linalg.norm(pn.mean(0))), -1, 1))).mean())
