"""Disziplin S: Teile-Segmentierung (Plan 1.2). Ein Lauf misst alle Verfahren auf denselben Netzen; JSON je Netz und Verfahren.

Verfahren (je genau EINE Einstellung, keine Orakel-Auswahl, Teilezahl wird NICHT vorgegeben):
  Kontrollen: alles_ein_teil, jedes_dreieck, komponenten, referenz, boese_vertauscht (Referenz-Etiketten ueber die Dreiecke gemischt)
  Basislinie: kmeans (eingebaut, Vorgabe k=2 wie `meshcut segment` 0.3.1)
  meshcut:    S-A = `meshcut segment` mit seiner Vorgabe (ohne Modell), dazu je Netz segment -> split -> join bitgleich (H1)
  Modelle:    GeoSAM2, Find3D, SAMPart3D, CGAL-SDF: nicht lauffaehig bzw. nicht gemessen (Gruende in VERSUCHE.md)
Gueltigkeit: 'alles_ein_teil' und 'referenz' muessen klar verschiedene Werte liefern, 'boese_vertauscht' muss schlecht sein, sonst ungueltig.

Aufruf: python bench/ki/run_seg.py --set dev|blind|blind2 --out ERGEBNIS.json [--limit N]
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import common
import compose
import metrics
import numpy as np

import kkmeshcut as mc  # noqa: E402
import kkmeshcut_ai as ai  # noqa: E402

CONTROLS = ("alles_ein_teil", "jedes_dreieck", "komponenten", "referenz", "boese_vertauscht")


def labels_for(method, mesh, ref, seed):
    if method == "alles_ein_teil":
        return np.zeros(len(mesh.F), np.int64)
    if method == "jedes_dreieck":
        return np.arange(len(mesh.F), dtype=np.int64)
    if method == "komponenten":
        return ai.shell_labels(mesh)
    if method == "referenz":
        return ref
    if method == "boese_vertauscht":
        return np.random.default_rng(seed).permutation(ref)
    if method == "kmeans":
        return ai.KMeansSegmenter().labels(mesh, None)
    if method == "meshcut":
        lab, _ = ai.segment_mesh(mesh)                           # Vorgabe des Werkzeugs, wie ein Nutzer es aufruft
        return lab
    raise ValueError(method)


def roundtrip(mesh, td):
    """segment -> split -> join (ueber Dateien, wie ein Nutzer): Ergebnis bitgleich zum Original (Dreiecksfolge, float64)?"""
    src = Path(td) / "in.obj"
    src.write_bytes(mc.obj_bytes(mesh.V, mesh.F, "m"))
    m0 = mc.load_mesh(src)
    out = Path(td) / "parts"
    mc.segment(src, out, format="obj")
    j = Path(td) / "joined.obj"
    mc.join([out], j)
    m1 = mc.load_mesh(j)
    return mc.sequence_hash(m0.V, m0.F) == mc.sequence_hash(m1.V, m1.F)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=("dev", "blind", "blind2"), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--methods", default=",".join(CONTROLS + ("kmeans", "meshcut")))
    a = ap.parse_args()
    common.low_priority()
    rows = common.read_json(common.HERE / ("composites_%s.json" % a.set))[:a.limit]
    methods = a.methods.split(",")
    res = []
    for i, row in enumerate(rows):
        for tag in ("sep", "mrg"):
            mesh, ref = compose.load_case(row, tag, a.cache)
            area = metrics.face_areas(mesh.V, mesh.F)
            rec = {"netz": row["name"], "fassung": tag, "dreiecke": int(len(mesh.F)), "teile_ref": int(len(np.unique(ref))), "werte": {}}
            for m in methods:
                t0 = time.time()
                try:
                    lab = labels_for(m, mesh, ref, 1000 + i)
                    sc = metrics.seg_scores(ref, lab, area)
                    sc["teile"] = int(len(np.unique(lab)))
                except mc.MeshcutError as e:
                    sc = {"fehler": str(e)[:160], "miou": 0.0}                 # ein abgelehntes Netz zaehlt als 0 (nichts geliefert)
                sc["sekunden"] = round(time.time() - t0, 3)
                rec["werte"][m] = sc
            if "meshcut" in methods:
                with tempfile.TemporaryDirectory() as td:
                    try:
                        rec["rundlauf_bitgleich"] = roundtrip(mesh, td)
                    except mc.MeshcutError as e:
                        rec["rundlauf_bitgleich"] = None
                        rec["rundlauf_fehler"] = str(e)[:160]
            res.append(rec)
            print("%s %s n=%d ref=%d  %s" % (row["name"], tag, rec["dreiecke"], rec["teile_ref"],
                                            "  ".join("%s=%.3f" % (m, rec["werte"][m]["miou"]) for m in methods)), flush=True)
    common.write_json(a.out, {"set": a.set, "methods": methods, "faelle": res})
    return 0


if __name__ == "__main__":
    sys.exit(main())
