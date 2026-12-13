"""Schritt 1: Grenze fuer 'Detail unter dem Loch' an der Entwicklungsmenge festlegen (Plan: Grenze an der Entwicklungsmenge, Nachtrag mit Datum).

Liest die vorhandenen Ergebnisse von bench/real_bench.py (Entwicklung 0.3.1: real_results.json; verbrauchte blinde Menge mit 0.3.1 und pmp:
real_results_held_031.json, real_results_held_pmp.json) und eines run_fill-Laufs auf F-dev, berechnet je Fall den Band-Restwinkel mit der
Paketfunktion (kkmeshcut_edit._band_detail auf der gestanzten Eingabe) und listet, welche Grenze die verschwiegenen Fehler trennt.
Aufruf: python bench/ki/kalibrier_detail.py [--fill RUN.json]
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import common
import numpy as np

import kkmeshcut_edit as ed  # noqa: E402
import real_bench as rb  # noqa: E402


def detail_of(src_obj):
    sc = ed.read_scene(src_obj)
    pid = ed.position_ids(sc)
    removed = [i for i, f in enumerate(sc.faces) if f.obj == "patch"]
    loops = ed._hole_loops(sc, pid, removed)
    rs = set(removed)
    vals = [ed._band_detail(sc, pid, rs, {x[0] for x in lp}) for lp in loops]
    vals = [v for v in vals if v is not None]
    return max(vals) if vals else None


def c3d_rows(cache):
    out = []
    bench = common.ROOT / "bench"
    for fname, names, seed0, tag in (("real_results.json", rb.MODELS, 0, "c3d-dev 0.3.1"), ("real_results_held_031.json", rb.HELD, 5000, "c3d-held 0.3.1"),
                                     ("real_results_held_pmp.json", rb.HELD, 5000, "c3d-held pmp")):
        rows = json.loads((bench / fname).read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            for mi, name in enumerate(names):
                src = rb.fetch(name, cache)
                sc0 = ed.read_scene(src)
                T0, _ = sc0.triangles()
                pid0 = ed.position_ids(sc0)
                for fi, frac in enumerate(rb.FRACTIONS):
                    r = next((x for x in rows if x["modell"] == name and x["anteil"] == frac), None)
                    if r is None or r.get("gut") is None:
                        continue
                    patch = rb.grow_patch(T0, pid0, max(8, int(frac * len(T0))), 1000 + seed0 + mi * 10 + fi)   # wie real_bench.run_case (1000 + idx)
                    if patch is None:
                        continue
                    data, _ = rb.punched_obj(sc0.V, T0, patch)
                    p = Path(td) / "c.obj"
                    p.write_bytes(data)
                    out.append({"quelle": tag, "fall": "%s %g" % (name, frac), "detail": detail_of(p), "verdict": r["verdict"], "gut": r["gut"], "eben": r.get("eben")})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE / "c3d"))
    ap.add_argument("--fill")
    ap.add_argument("--out", default=str(Path.home() / "meshcut-ki-niveau-runs" / "kalibrier_detail.json"))
    a = ap.parse_args()
    common.low_priority()
    rows = c3d_rows(a.cache)
    if a.fill:
        for r in common.read_json(a.fill)["faelle"]:
            if r["verfahren"] in ("meshcut_031", "meshcut_pmp") and r.get("geliefert"):
                rows.append({"quelle": "F-dev " + r["verfahren"], "fall": "%s %g" % (r["modell"], r["anteil"]), "detail": r["band_restwinkel"],
                             "verdict": r["verdict"], "gut": r["gut"], "eben": r["umgebung"] == "eben"})
    common.write_json(a.out, rows)
    for r in sorted(rows, key=lambda r: (r["detail"] is None, r["detail"] or 0)):
        flag = "VERSCHWIEGEN" if r["verdict"] == "ok" and not r["gut"] else ""
        print("%-18s %-24s detail %6s  %-9s gut=%s %s" % (r["quelle"], r["fall"], "-" if r["detail"] is None else "%.1f" % r["detail"], r["verdict"], r["gut"], flag))
    for g in (8, 10, 12, 15, 20, 25):
        hid = sum(1 for r in rows if r["verdict"] == "ok" and not r["gut"] and not (r["detail"] or 0) > g)
        lost = sum(1 for r in rows if r["verdict"] == "ok" and r["gut"] and (r["detail"] or 0) > g)
        print("Grenze %4.1f: verschwiegen bleiben %d, 'ok und gut' werden unsicher %d" % (g, hid, lost))
    return 0


if __name__ == "__main__":
    sys.exit(main())
