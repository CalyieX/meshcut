"""S-eigen: zusammengesetzte Netze mit exakt bekannter Teilezuordnung (Plan 1.5).

Aus 2-5 Einzelteilen der Menge P-dev bzw. P-blind (corpus.py) wird je Startwert ein Netz gebaut, in zwei Fassungen:
  sep: Teile als getrennte Huellen (die Teile durchdringen sich, sind aber nicht verbunden) - Zusammenhangskomponenten loesen das exakt.
  mrg: dieselbe Anordnung, mit manifold3d (Apache-2.0, nur im Pruefstand) zu EINER wasserdichten Huelle vereinigt. Die Zuordnung je Dreieck
       kommt aus manifold3d selbst (run_original_id): jedes Dreieck der Vereinigung stammt aus genau einem Teil. Das ist der Kernfall (3D-Druck).
Teile, die nach der Vereinigung keine Flaeche mehr haben (ganz verschluckt), werden neu gelegt; das Netz muss genau eine Huelle haben.

Aufruf: python bench/ki/compose.py [--set dev|blind|blind2]   -> Cache/composites/<name>_{sep,mrg}.stl + _labels.npy, Liste composites_<set>.json
"""
import argparse
import sys
from pathlib import Path

import common
import corpus
import manifold3d as m3
import numpy as np

import kkmeshcut as mc  # noqa: E402
import kkmeshcut_ai as ai  # noqa: E402

COUNTS = {"dev": 20, "blind": 100, "blind2": 100}
SEED0 = {"dev": 70_000, "blind": 90_000, "blind2": 95_000}                # blind2: Ueberarbeitung S, neue Teile (P-blind2) und neue Startwerte
PREFIX = {"dev": "sd", "blind": "sb", "blind2": "sn"}


def _rot(rng):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _norm_part(V, rng):
    lo, hi = V.min(axis=0), V.max(axis=0)
    V = (V - (lo + hi) / 2) / float(np.linalg.norm(hi - lo))
    return (V @ _rot(rng).T) * rng.uniform(0.6, 1.4)


def build(parts, rng, tries=20):
    """parts: Liste (V, F). Rueckgabe: (V_sep, F_sep, lab_sep, V_mrg, F_mrg, lab_mrg) oder None."""
    for _ in range(tries):
        placed = []
        for j, (V, F) in enumerate(parts):
            Vn = _norm_part(V, rng)
            if placed:
                Vp, Fp = placed[int(rng.integers(len(placed)))]
                t = int(rng.integers(len(Fp)))
                tri = Vp[Fp[t]]
                nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                nrm /= max(float(np.linalg.norm(nrm)), 1e-300)
                r = float(np.linalg.norm(Vn.max(axis=0) - Vn.min(axis=0))) / 2
                Vn = Vn + tri.mean(axis=0) + nrm * r * rng.uniform(0.35, 0.6)
            placed.append((Vn, F))
        mans = []
        for Vn, F in placed:
            mm = m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(Vn, np.float32), tri_verts=np.ascontiguousarray(F, np.uint32)))
            if mm.status() != m3.Error.NoError or mm.is_empty():
                break
            mans.append(mm.as_original())
        if len(mans) != len(placed):
            return None
        ids = [mm.original_id() for mm in mans]
        u = mans[0]
        for mm in mans[1:]:
            u = u + mm
        g = u.to_mesh()
        Vm = np.asarray(g.vert_properties[:, :3], float)
        Fm = np.asarray(g.tri_verts, np.int64)
        lab = np.full(len(Fm), -1, np.int64)
        ri, ro = list(g.run_index), list(g.run_original_id)
        for k, oid in enumerate(ro):
            lab[ri[k] // 3:ri[k + 1] // 3] = ids.index(oid)
        if (lab < 0).any() or len(np.unique(lab)) != len(placed):
            continue
        if int(ai.shell_labels(mc.Mesh(Vm, Fm)).max()) != 0 or not mc.edge_report(Fm, len(Vm))["watertight"]:
            continue
        # getrennte Fassung: dieselben (float32-gerundeten) Teile hintereinander
        Vs, Fs, ls, off = [], [], [], 0
        for j, (Vn, F) in enumerate(placed):
            Vs.append(np.asarray(np.float32(Vn), float)); Fs.append(F + off); ls.append(np.full(len(F), j)); off += len(Vn)
        return np.vstack(Vs), np.vstack(Fs), np.concatenate(ls), Vm, Fm, lab
    return None


def make_set(which, cache):
    man = corpus.manifest()
    pool = man["sets"]["P-" + which]
    loaded = {}
    out_dir = Path(cache) / "composites"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    seed = SEED0[which]
    while len(rows) < COUNTS[which]:
        rng = np.random.default_rng(seed)
        k = int(rng.integers(2, 6))
        names = [pool[int(i)] for i in rng.choice(len(pool), size=k, replace=False)]
        parts = []
        for n in names:
            if n not in loaded:
                loaded[n] = corpus.load(man["models"][n], cache)
            parts.append(loaded[n])
        res = build(parts, rng)
        seed += 1
        if res is None:
            print("Startwert %d: keine gueltige Anordnung, naechster" % (seed - 1))
            continue
        Vs, Fs, ls, Vm, Fm, lm = res
        nm = "%s_%03d" % (PREFIX[which], len(rows))
        files = {}
        for tag, V, F, lab in (("sep", Vs, Fs, ls), ("mrg", Vm, Fm, lm)):
            p = out_dir / ("%s_%s.stl" % (nm, tag))
            p.write_bytes(mc.stl_bytes(V, F))
            np.save(out_dir / ("%s_%s_labels.npy" % (nm, tag)), lab.astype(np.int64))
            files[tag] = {"sha256": common.sha256_file(p), "dreiecke": int(len(F))}
        rows.append({"name": nm, "seed": seed - 1, "teile": names, "dateien": files})
        print(nm, k, files["mrg"]["dreiecke"], flush=True)
    common.write_json(common.HERE / ("composites_%s.json" % which), rows)
    return rows


def load_case(row, tag, cache):
    """(V, F, labels) einer Fassung; STL wird wie bei meshcut verschweisst - die Dreiecksreihenfolge bleibt, die Zuordnung gilt weiter."""
    p = Path(cache) / "composites" / ("%s_%s.stl" % (row["name"], tag))
    if common.sha256_file(p) != row["dateien"][tag]["sha256"]:
        raise SystemExit("Pruefsumme falsch: " + p.name)
    msh = mc.load_mesh(p)
    lab = np.load(Path(cache) / "composites" / ("%s_%s_labels.npy" % (row["name"], tag)))
    return msh, lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=("dev", "blind", "blind2"), default="dev")
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE))
    a = ap.parse_args()
    common.low_priority()
    make_set(a.set, a.cache)
    return 0


if __name__ == "__main__":
    sys.exit(main())
