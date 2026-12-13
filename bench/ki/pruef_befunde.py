"""Schritt 3: neue Befunde (umgeklappt, Selbstschnitt) des Urteils gegen die Wahrheit auf den 33 Entwicklungsfaellen (c3d, real_bench)."""
import sys, pathlib, tempfile, json
import numpy as np
sys.path[:0] = [sys.argv[1], sys.argv[1] + '/bench', sys.argv[1] + '/bench/ki']
import kkmeshcut as mc, kkmeshcut_edit as ed, real_bench as rb, metrics
from scipy.spatial import cKDTree
cache = sys.argv[3] if len(sys.argv) > 3 else str(pathlib.Path(sys.argv[2]).parent / 'cache' / 'c3d')   # Aufruf: pruef_befunde.py <code> <aus.json> [cache]
rows = []
log = []
orig = ed._patch_findings
ed._patch_findings = lambda sc, Pr, X, t, o: (lambda r: (log.append((np.asarray(X).copy(), list(t), r)), r)[1])(orig(sc, Pr, X, t, o))
for mi, name in enumerate(rb.MODELS):
    src = rb.fetch(name, cache)
    sc0 = ed.read_scene(src); T0, _ = sc0.triangles()
    tree = cKDTree(sc0.V[T0].mean(1)); tn = metrics.tri_normals(sc0.V, T0)
    for fi, frac in enumerate(rb.FRACTIONS):
        log.clear()
        t = pathlib.Path(tempfile.mkdtemp())
        row = rb.run_case(name, src, frac, t, mi * 10 + fi)
        fl_tool = sum(r[0] for _, _, r in log); sx_tool = sum(r[1] for _, _, r in log)
        fl_truth = 0
        for X, tris, r in log:
            T = np.array(tris); P = X[T]; nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nn = nrm / np.linalg.norm(nrm, axis=1)[:, None]
            _, near = tree.query(P.mean(1)); fl_truth += int(((nn * tn[near]).sum(1) < 0).sum())
        rows.append({"modell": name, "anteil": frac, "verdict": row.get("verdict"), "gut_alt": row.get("gut"), "umgeklappt_werkzeug": fl_tool,
                     "schnitte_werkzeug": sx_tool, "umgeklappt_wahrheit": fl_truth})
        print(rows[-1], flush=True)
json.dump(rows, open(sys.argv[2], 'w'), indent=1)
