"""Disziplin F: Loch fuellen nach `remove` (Plan 1.3). Protokoll wie bench/real_bench.py: Fleck von 1/3/6 % der Dreiecke aus einem bekannten,
geschlossenen Netz schneiden, das Original ist die Wahrheit.

Je Fall und Verfahren gemessen: Abweichung der Fuellung (Anteil der Diagonale, Hoechstwert), mittlerer Normalenwinkel, offene Kanten mehr als
das Original, umgeklappte Fuelldreiecke (> 90 Grad zur Wahrheit), Selbstueberschneidungen der Fuellung, Rest unveraendert (H1), Urteil (nur meshcut).
gut       = Abweichung <= 2 % UND Normale <= 30 Grad UND keine offenen Kanten mehr UND keine Selbstueberschneidung UND nichts umgeklappt
gut_streng= gut UND Rest bitgleich
Umgebung  = eben (Fleck exakt eben) | detail (Band-Restwinkel > metrics.DETAIL_GRENZE) | glatt (sonst)

Verfahren: meshcut_031 (Stand 0.3.1), meshcut_pmp (Zweig fueller-pmp), meshcut_neu (dieser Stand; Optionen per --neu-opts),
           trimesh, open3d, pymeshlab, pymeshfix, cgal (getrennter Prozess in --venv, gegner_fill.py).
Aufruf: python bench/ki/run_fill.py --set F-dev|F-blind --out ERG.json [--methods ...] [--workers 3]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import common
import corpus
import metrics
import numpy as np

import kkmeshcut as mc  # noqa: E402
import kkmeshcut_edit as ed  # noqa: E402
import real_bench as rb  # noqa: E402

RUNS = Path.home() / "meshcut-ki-niveau-runs"
CODE = {"meshcut_031": str(RUNS / "wt-031"), "meshcut_pmp": str(RUNS / "wt-pmp"), "meshcut_neu": str(common.ROOT)}
OPPONENTS = ("trimesh", "open3d", "pymeshlab", "pymeshfix", "cgal")
FRACTIONS = (0.01, 0.03, 0.06)
TH_DEV, TH_NORMAL = 0.02, 30.0
TIMEOUT = 900


def _off(p, V, F):
    used, inv = np.unique(F, return_inverse=True)
    with open(p, "w", encoding="ascii") as f:
        f.write("OFF\n%d %d 0\n" % (len(used), len(F)))
        for v in V[used]:
            f.write("%.17g %.17g %.17g\n" % tuple(v))
        for t in inv.reshape(-1, 3):
            f.write("3 %d %d %d\n" % tuple(t))


def _read_off(p):
    t = open(p, encoding="ascii").read().split()
    nv, nf = int(t[1]), int(t[2])
    V = np.array(t[4:4 + 3 * nv], float).reshape(nv, 3)
    k, F = 4 + 3 * nv, []
    for _ in range(nf):
        n = int(t[k])
        f = [int(x) for x in t[k + 1:k + 1 + n]]
        F += [[f[0], f[i], f[i + 1]] for i in range(1, n - 1)]
        k += 1 + n
    return V, np.array(F, np.int64).reshape(-1, 3)


def punched_obj(V, T, patch):
    """Wie real_bench.punched_obj, aber mit voller Genauigkeit (%.17g): sonst waere schon die Eingabe gegen die Wahrheit gerundet."""
    ps = set(patch)
    rest = [i for i in range(len(T)) if i not in ps]
    lines = ["v %.17g %.17g %.17g" % tuple(p) for p in V]
    lines.append("o rest")
    lines += ["f %d %d %d" % tuple(int(x) + 1 for x in T[i]) for i in rest]
    lines.append("o patch")
    lines += ["f %d %d %d" % tuple(int(x) + 1 for x in T[i]) for i in sorted(patch)]
    return ("\n".join(lines) + "\n").encode()


def measure(V0, T0, patch, V1, T1, diag):
    from scipy.spatial import cKDTree
    ps = set(patch)
    rest = [i for i in range(len(T0)) if i not in ps]
    frac_same, miss = metrics.outside_unchanged(V0, T0, rest, V1, T1)
    kept_keys = metrics.tri_keys(V0, T0[rest])
    fill = np.array([i for i, k in enumerate(metrics.tri_key_list(V1, T1)) if k not in kept_keys], np.int64)
    # offene Kanten nach Lage
    _, pid = np.unique(V1, axis=0, return_inverse=True)
    pid = pid.reshape(-1)
    E = {}
    for t in T1:
        for k in range(3):
            a, b = int(pid[t[k]]), int(pid[t[(k + 1) % 3]])
            if a != b:
                E[(min(a, b), max(a, b))] = E.get((min(a, b), max(a, b)), 0) + 1
    open1 = sum(1 for v in E.values() if v == 1)
    r = {"rest_gleich": frac_same, "rest_fehlend": miss, "fuell_dreiecke": int(len(fill)), "offene_kanten_mehr": open1}
    if len(fill):
        F1 = T1[fill]
        samp = np.vstack([V1[F1].reshape(-1, 3), V1[F1].mean(axis=1)])
        dev = float(metrics.dist_to_mesh_near(samp, V0, T0).max()) / diag            # gleiches Ergebnis wie mc.dist_to_mesh, nur schneller
        tree = cKDTree(V0[T0].mean(axis=1))
        _, near = tree.query(V1[F1].mean(axis=1))
        cosang = np.einsum("ij,ij->i", metrics.tri_normals(V1, F1), metrics.tri_normals(V0, T0)[near])
        angs = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
        ang, flipped = float(angs.mean()), int((angs > 90).sum())
        lo, hi = V1[F1].min(axis=(0, 1)), V1[F1].max(axis=(0, 1))
        P = V1[T1]
        near_t = np.nonzero((P.min(axis=1) <= hi).all(axis=1) & (P.max(axis=1) >= lo).all(axis=1))[0]
        sub = T1[near_t]
        loc = {int(g): k for k, g in enumerate(near_t)}
        selfint = metrics.self_intersections_fast(V1, sub, [loc[int(i)] for i in fill])   # gleiche Paare und Rechnung wie self_intersections, ohne Zeitbudget
        r["selbstschnitt_vollstaendig"] = True
    else:
        dev, ang, flipped, selfint = (0.0, 0.0, 0, 0) if open1 == 0 else (float("nan"), float("nan"), 0, 0)
    r.update({"abweichung": dev, "normale_grad": ang, "umgeklappt": flipped, "selbstschnitt": selfint})
    good = bool(dev <= TH_DEV and ang <= TH_NORMAL and open1 <= 0 and flipped == 0 and selfint == 0)
    r["gut"] = good
    r["gut_streng"] = good and miss == 0
    return r


def run_method(meth, case_dir, venv, neu_opts):
    inp_obj, inp_off = case_dir / "in.obj", case_dir / "in.off"
    t0 = time.time()
    try:
        if meth.startswith("meshcut"):
            out = case_dir / (meth + ".obj")
            cmd = [sys.executable, str(common.HERE / "mc_remove.py"), CODE[meth], str(inp_obj), str(out)] + ([json.dumps(neu_opts)] if meth == "meshcut_neu" and neu_opts else [])
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, creationflags=common.NO_WINDOW)
            js = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"verdict": "absturz", "reason": p.stderr[-300:]}
            if js["verdict"] == "abgelehnt" or not out.exists():
                return None, js, time.time() - t0
            sc = ed.read_scene(out)
            T, _ = sc.triangles()
            return (np.asarray(sc.V, float), np.asarray(T, np.int64)), js, time.time() - t0
        out = case_dir / (meth + ".off")
        p = subprocess.run([venv, str(common.HERE / "gegner_fill.py"), meth, str(inp_off), str(out)], capture_output=True, text=True, timeout=TIMEOUT,
                           creationflags=common.NO_WINDOW)
        if p.returncode != 0 or not out.exists():
            return None, {"verdict": "absturz", "reason": (p.stderr or "")[-300:]}, time.time() - t0
        return _read_off(out), {"verdict": None}, time.time() - t0
    except subprocess.TimeoutExpired:
        return None, {"verdict": "zeit", "reason": "ueber %d s" % TIMEOUT}, time.time() - t0


def run_case(args):
    name, entry, fi, frac, seed, methods, cache, venv, neu_opts = args
    common.low_priority()
    msh = corpus.load(entry, cache)
    V0, T0 = msh
    pid = np.arange(len(V0))
    n = max(8, int(frac * len(T0)))
    patch = rb.grow_patch(T0, pid, n, seed)
    base = {"modell": name, "anteil": frac, "dreiecke": int(len(T0)), "lizenz": entry["license"]}
    if patch is None:
        return [dict(base, verfahren=m, verdict="kein Fleck") for m in methods]
    pn = metrics.tri_normals(V0, T0[sorted(patch)])
    mean_n = pn.mean(axis=0)
    mean_n /= max(float(np.linalg.norm(mean_n)), 1e-12)
    planar = bool(np.degrees(np.arccos(np.clip(pn @ mean_n, -1, 1))).max() < 1.0)
    det = metrics.detail_angle(V0, T0, metrics.band_triangles(T0, patch))
    umg = "eben" if planar else ("detail" if det > metrics.DETAIL_GRENZE else "glatt")
    base.update({"gestanzt": n, "umgebung": umg, "band_restwinkel": round(det, 2)})
    diag = float(np.linalg.norm(V0.max(axis=0) - V0.min(axis=0)))
    rows = []
    with tempfile.TemporaryDirectory(prefix="mkfill_") as td:
        d = Path(td)
        data = punched_obj(V0, T0, patch)
        (d / "in.obj").write_bytes(data)
        rest = np.array([i for i in range(len(T0)) if i not in patch])
        _off(d / "in.off", V0, T0[rest])
        for m in methods:
            res, js, sec = run_method(m, d, venv, neu_opts)
            row = dict(base, verfahren=m, verdict=js.get("verdict"), grund=js.get("reason"), sekunden=round(sec, 2))
            if res is None:
                row.update({"gut": False, "gut_streng": False, "geliefert": False})
            else:
                row.update(measure(V0, T0, patch, res[0], res[1], diag))
                row["geliefert"] = True
            row["verschwiegen"] = bool(m.startswith("meshcut") and row.get("verdict") == "ok" and not row.get("gut"))
            rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE))
    ap.add_argument("--venv", default=str(RUNS / "venv-gegner" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")))
    ap.add_argument("--methods", default="meshcut_031,meshcut_pmp,meshcut_neu," + ",".join(OPPONENTS))
    ap.add_argument("--neu-opts", default="{}", help="JSON-Optionen fuer meshcut_neu, z. B. {\"filler\": \"pmp\"}")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    common.low_priority()
    man = corpus.manifest()
    names = man["sets"][a.set][:a.limit]
    seed0 = 20_000 if a.set.endswith("dev") else 40_000
    jobs = [(nm, man["models"][nm], fi, frac, seed0 + mi * 10 + fi, a.methods.split(","), a.cache, a.venv, json.loads(a.neu_opts))
            for mi, nm in enumerate(names) for fi, frac in enumerate(FRACTIONS)]
    rows = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for res in ex.map(run_case, jobs):
            rows += res
            r0 = res[0]
            print("%-14s %3.0f%% %-6s " % (r0["modell"], 100 * r0["anteil"], r0.get("umgebung", "-")) +
                  " ".join("%s:%s%s" % (r["verfahren"].replace("meshcut_", "mc_"), "G" if r.get("gut") else "-", "!" if r.get("verschwiegen") else "") for r in res), flush=True)
            common.write_json(a.out, {"set": a.set, "neu_opts": a.neu_opts, "faelle": rows})
    common.write_json(a.out, {"set": a.set, "neu_opts": a.neu_opts, "faelle": rows})
    return 0


if __name__ == "__main__":
    sys.exit(main())
