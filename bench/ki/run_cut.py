"""Disziplin C1: Robustheit des Ebenenschnitts (Plan 1.4). Je Netz drei Ebenen (fest aus dem Startwert); 30 der blinden Netze bekommen ein
kleines Loch, das NICHT auf einer Ebene liegt (Abstand zu allen drei Ebenen >= 10 % der Diagonale).

Erfolg je Schnitt = Schnitt geliefert (zwei Teile) UND die Teile haben zusammen nicht mehr offene Kanten als die Eingabe (geschlossenes Netz:
beide Teile wasserdicht; Netz mit Loch: nur das alte Loch bleibt offen) UND Volumensumme = Original +- 1e-9 relativ UND (nur meshcut) `join`
bitgleich. Bei meshcut zusaetzlich: bleibt ein Teil offen, muss die Ausgabe das sagen (`gemeldet`).
Verfahren: meshcut (dieser Stand oder --code), trimesh `slice_plane(cap=True)` (MIT), manifold3d `split_by_plane` (Apache-2.0, Mesh64).
Teile werden als OBJ (float64) geschrieben; die Eingabe ist das verschweisste Korpusnetz als OBJ.

Aufruf: python bench/ki/run_cut.py --set C-dev|C-blind --out ERG.json [--code ORDNER] [--holes N]
"""
import argparse
import contextlib
import io
import sys
import tempfile
import time
from pathlib import Path

import common
import corpus
import numpy as np

HOLES = {"C-dev": 6, "C-blind": 30}
VOL_TOL = 1e-9


def planes_for(V, seed):
    rng = np.random.default_rng(seed)
    c = V.mean(axis=0)
    out = []
    while len(out) < 3:
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        s = V @ n
        lo, hi = float(s.min()), float(s.max())
        d = float(c @ n) + rng.uniform(-0.25, 0.25) * (hi - lo)
        if (s > d).sum() >= 3 and (s < d).sum() >= 3:
            out.append((n, d))
    return out


def punch_hole(V, F, planes, seed):
    """Entfernt die Dreiecke um einen Eckpunkt (1-Ring), der von allen Ebenen weit weg ist. Rueckgabe: neue F oder None."""
    rng = np.random.default_rng(seed)
    diag = float(np.linalg.norm(V.max(axis=0) - V.min(axis=0)))
    far = np.ones(len(V), bool)
    for n, d in planes:
        far &= np.abs(V @ n - d) >= 0.1 * diag
    cand = np.nonzero(far)[0]
    for _ in range(50):
        if not len(cand):
            return None
        v = int(cand[int(rng.integers(len(cand)))])
        ring = np.nonzero((F == v).any(axis=1))[0]
        verts = np.unique(F[ring])
        if not far[verts].all():
            continue
        keep = np.ones(len(F), bool)
        keep[ring] = False
        return F[keep]
    return None


def open_edges(F):
    a = np.concatenate([F[:, 0], F[:, 1], F[:, 2]])
    b = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    _, cnt = np.unique(lo * (int(F.max()) + 1) + hi, return_counts=True)
    return int((cnt == 1).sum()) + int((cnt > 2).sum())


def signed_volume(V, F):
    P = V[F]
    return float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6.0)


def weld(V, F):
    import kkmeshcut as mc
    return mc.weld_triangles(np.asarray(V, float)[np.asarray(F, np.int64)])


def cut_meshcut(mc, src, n, d, td):
    out = Path(td) / "parts"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        side = mc.split(src, out, plane=["%.17g,%.17g,%.17g,%.17g" % (n[0], n[1], n[2], d)], format="obj")
    text = " ".join(side.get("warnings") or [])
    parts = [weld(m.V, m.F) for p in sorted(out.glob("part_*.obj")) for m in [mc.load_mesh(p)]]
    j = Path(td) / "joined.obj"
    mc.join([out], j)
    m0, m1 = mc.load_mesh(src), mc.load_mesh(j)
    same = mc.sequence_hash(m0.V, m0.F) == mc.sequence_hash(m1.V, m1.F)
    return parts, {"join_bitgleich": same, "hinweise": text[:300]}


def cut_trimesh(V, F, n, d):
    import trimesh
    m = trimesh.Trimesh(V, F, process=False)
    o = n * d
    a = m.slice_plane(o, n, cap=True)
    b = m.slice_plane(o, -n, cap=True)
    return [weld(x.vertices, x.faces) for x in (a, b)], {}


def cut_manifold(V, F, n, d):
    import manifold3d as m3
    mm = m3.Manifold(m3.Mesh64(vert_properties=np.ascontiguousarray(V, np.float64), tri_verts=np.ascontiguousarray(F, np.uint64)))
    if mm.status() != m3.Error.NoError:
        raise ValueError("manifold lehnt das Netz ab: %s" % mm.status())
    a, b = mm.split_by_plane(tuple(n), d)
    out = []
    for x in (a, b):
        g = x.to_mesh64()
        out.append(weld(np.asarray(g.vert_properties[:, :3], float), np.asarray(g.tri_verts, np.int64)))
    return out, {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE))
    ap.add_argument("--code", default=str(common.ROOT), help="Codestand von meshcut (Ordner mit kkmeshcut.py)")
    ap.add_argument("--methods", default="meshcut,trimesh,manifold")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    common.low_priority()
    sys.path.insert(0, a.code)
    import kkmeshcut as mc
    man = corpus.manifest()
    full = man["sets"][a.set]
    names = full[:a.limit]
    nholes = HOLES.get(a.set, 0)
    seed0 = 60_000 if a.set.endswith("dev") else 80_000
    rows = []
    for mi, nm in enumerate(names):
        V, F = corpus.load(man["models"][nm], a.cache)
        planes = planes_for(V, seed0 + mi)
        holed = False
        if mi >= len(full) - nholes:                                 # die letzten N der Liste (Reihenfolge per Pruefsumme) bekommen ein Loch
            F2 = punch_hole(V, F, planes, seed0 + 500 + mi)
            if F2 is not None:
                V, F = weld(V, F2)
                holed = True
        open0 = open_edges(F)
        v0 = signed_volume(V, F)
        with tempfile.TemporaryDirectory(prefix="mkcut_") as td:
            src = Path(td) / "in.obj"
            src.write_bytes(mc.obj_bytes(V, F, "m"))
            for pi, (n, d) in enumerate(planes):
                for meth in a.methods.split(","):
                    t0 = time.time()
                    row = {"modell": nm, "loch": holed, "ebene": pi, "verfahren": meth, "offen_vorher": open0}
                    try:
                        with tempfile.TemporaryDirectory(dir=td) as tdd:
                            if meth == "meshcut":
                                parts, extra = cut_meshcut(mc, src, n, d, tdd)
                            elif meth == "trimesh":
                                parts, extra = cut_trimesh(V, F, n, d)
                            else:
                                parts, extra = cut_manifold(V, F, n, d)
                        row.update(extra)
                        parts = [p for p in parts if len(p[1])]
                        op = sum(open_edges(p[1]) for p in parts)
                        vs = sum(signed_volume(p[0], p[1]) for p in parts)
                        rel = abs(vs - v0) / max(abs(v0), 1e-300)
                        row.update({"teile": len(parts), "offen_nachher": op, "vol_rel": rel})
                        ok = len(parts) == 2 and op <= open0 and rel <= VOL_TOL
                        if meth == "meshcut":
                            ok = ok and bool(row.get("join_bitgleich"))
                            row["gemeldet"] = (op == 0) or ("offen" in row.get("hinweise", ""))
                            ok = ok and row["gemeldet"]
                        row["erfolg"] = bool(ok)
                    except Exception as e:                              # jede Ablehnung/Ausnahme ist ein Misserfolg dieses Schnitts, wird festgehalten
                        row.update({"erfolg": False, "fehler": ("%s: %s" % (type(e).__name__, e))[:200]})
                    row["sekunden"] = round(time.time() - t0, 2)
                    rows.append(row)
        print("%-14s %s %s" % (nm, "L" if holed else " ", " ".join("%s:%s" % (r["verfahren"][:4], "+" if r["erfolg"] else "-") for r in rows[-3 * len(a.methods.split(",")):])), flush=True)
        common.write_json(a.out, {"set": a.set, "code": a.code, "faelle": rows})
    return 0


if __name__ == "__main__":
    sys.exit(main())
