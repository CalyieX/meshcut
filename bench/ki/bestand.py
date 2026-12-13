"""Bestandsschutz (H3): Pruefsummen aller Dateien, die die alten Pruefstaende und ein fester Satz Schnitte erzeugen.

Erfasst werden die Ausgabedateien von `remove`/`swap` aus bench/edit_bench.py (35 Faelle) und bench/real_bench.py (Entwicklungsmenge, 33 Faelle)
sowie `split` (Teile + meshcut.json) und `join` fuer feste Formen und Ebenen. Geometrie (Dateibytes) muss bitgleich bleiben; das Urteil wird getrennt
festgehalten, weil Schritt 1 es mit Ansage aendern darf.
Seit der Ueberarbeitung S auch `segment` (Formen + die 20 Netze von S-dev in beiden Fassungen): Bezug ist die Vorgabe von 0.3.1 (kmeans).
Geprueft wird (a) `--backend kmeans` schreibt dieselben Dateien wie 0.3.1 und (b) die Vorgabe liefert ueberall Teile, wo 0.3.1 welche lieferte.
Das von der Vorgabe gewaehlte Verfahren wird nur aufgelistet (Schritt 4 hat die Vorgabe mit Ansage geaendert).

Aufruf:
  python bench/ki/bestand.py --write bench/ki/bestand_031.json     # Bezug am Stand 0.3.1 (vor jeder Aenderung)
  python bench/ki/bestand.py --check bench/ki/bestand_031.json     # Exit 1 bei abweichender Datei; Urteilsaenderungen werden gelistet
"""
import argparse
import sys
import tempfile
from pathlib import Path

import common
import numpy as np

if "--code" in sys.argv:                                          # Bezug mit einem anderen Stand rechnen (z. B. Arbeitsbaum von 0.3.1)
    sys.path.insert(0, sys.argv[sys.argv.index("--code") + 1])
import kkmeshcut as mc  # noqa: E402,I100  (zuerst: die Pruefstaende unten fuegen den Arbeitsbaum vorn in sys.path ein)
import kkmeshcut_edit  # noqa: E402,F401
import kkmeshcut_ai as ai  # noqa: E402  (hier, nicht spaeter: edit_bench/real_bench setzen den Arbeitsbaum vorn in sys.path)

import edit_bench as eb  # noqa: E402
import real_bench as rb  # noqa: E402

sys.path.insert(0, str(common.ROOT / "tests"))
import shapes  # noqa: E402

if "--code" in sys.argv:
    for _m in (mc, kkmeshcut_edit, ai):
        if Path(_m.__file__).resolve().parent != Path(sys.argv[sys.argv.index("--code") + 1]).resolve():
            sys.exit("%s kommt aus %s, nicht aus --code" % (_m.__name__, _m.__file__))

REC = {}


def _wrap(fn, kind):
    def inner(input, **opts):
        r = fn(input, **opts)
        out = Path(opts["out"])
        key = "%s:%s" % (kind, Path(input).name)
        REC[key] = {"sha": common.sha256_payload(out), "verdict": r.get("verdict"), "grund": r.get("reason")}
        return r
    return inner


def run_edit_bench(td):
    cases = [("loch", k, s_) for k in ("plate", "sphere") for s_ in ("rect", "c")] + [("swap", k, "") for k in ("box", "sphere", "cylinder")]
    for sc_i, scale in enumerate(eb.SCALES):
        work = Path(td) / ("e%d" % sc_i)
        work.mkdir()
        for typ, kind, form in cases:
            eb.case_hole(kind, scale, work, form) if typ == "loch" else eb.case_swap(kind, scale, work)


def run_real_bench(td, cache):
    work = Path(td) / "real"
    work.mkdir()
    for mi, name in enumerate(rb.MODELS):
        src = rb.fetch(name, cache)
        for fi, frac in enumerate(rb.FRACTIONS):
            rb.run_case(name, src, frac, work, mi * 10 + fi)


def _write_stl(p, V, F):
    p.write_bytes(mc.stl_bytes(np.asarray(V, float), np.asarray(F, np.int64)))


def split_cases():
    """(Name, V, F, Optionen) - wasserdichte Formen mit Ebenen, Gitter, Keilen; Formate stl/obj/3mf."""
    cube = shapes.cube(sub=3)
    sph = shapes.sphere(n=24, m=16)
    tor = shapes.torus()
    out = []
    for nm, msh in (("cube", cube), ("sphere", sph), ("torus", tor)):
        V, F = msh.V, msh.F
        out.append((nm + "_z", V, F, {"plane": ["z=0.3"]}))
        out.append((nm + "_tilt", V, F, {"plane": ["0.3,0.2,1,-0.1"]}))
        out.append((nm + "_grid", V, F, {"grid": "2x2x1"}))
        out.append((nm + "_wedges", V, F, {"wedges": 4}))
        out.append((nm + "_obj", V, F, {"plane": ["x=0.2"], "format": "obj"}))
        out.append((nm + "_3mf", V, F, {"plane": ["y=0.1"], "format": "3mf"}))
    return out


def run_split(td):
    for nm, V, F, opts in split_cases():
        d = Path(td) / ("s_" + nm)
        d.mkdir()
        src = d / "in.stl"
        _write_stl(src, V, F)
        parts = d / "parts"
        try:
            mc.split(src, parts, **opts)
        except mc.MeshcutError as e:
            REC["split:" + nm] = {"fehler": str(e)[:120]}
            continue
        files = sorted(p for p in parts.iterdir() if p.is_file())
        REC["split:" + nm] = {"sha": {p.name: common.sha256_payload(p) for p in files}}
        joined = d / "joined.stl"
        mc.join([parts], joined)
        REC["join:" + nm] = {"sha": common.sha256_payload(joined), "gleich_quelle": joined.read_bytes() == src.read_bytes()}


def segment_cases(cache):
    """(Name, Mesh) - eine Huelle ohne Innenknick (Wuerfel, Kugel, Torus: geometric findet dort nichts), getrennte Huellen, S-dev."""
    import compose
    import test_ai
    out = [("cube", shapes.cube(sub=3)), ("sphere", shapes.sphere(n=24, m=16)), ("torus", shapes.torus()), ("two_cubes", test_ai.two_cubes()),
           ("figure", test_ai.figure())]
    for row in common.read_json(common.HERE / "composites_dev.json"):
        for tag in ("sep", "mrg"):
            out.append(("%s_%s" % (row["name"], tag), compose.load_case(row, tag, cache)[0]))
    return out


def run_segment(td, cache):
    for nm, msh in segment_cases(cache):
        d = Path(td) / ("g_" + nm)
        d.mkdir()
        src = d / "in.obj"
        src.write_bytes(mc.obj_bytes(np.asarray(msh.V, float), np.asarray(msh.F, np.int64), "m"))
        rec = {}
        try:
            mc.segment(src, d / "km", backend="kmeans", format="obj")
            rec["sha"] = {p.name: common.sha256_payload(p) for p in sorted((d / "km").iterdir()) if p.is_file()}
        except mc.MeshcutError as e:
            rec["fehler"] = str(e)[:120]
        try:
            side = ai.segment_file(src, d / "vorgabe", fmt="obj")              # Rueckgabe mit "verfahren" (meshcut.json selbst nennt es nicht)
            rec["geliefert"] = True
            rec["verfahren_vorgabe"] = side.get("verfahren")
            rec["teile_vorgabe"] = len(side.get("parts", []))
        except mc.MeshcutError as e:
            rec["geliefert"] = False
            rec["fehler_vorgabe"] = str(e)[:120]
        REC["segment:" + nm] = rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write")
    ap.add_argument("--check")
    ap.add_argument("--code", help="Ordner mit kkmeshcut*.py, gegen den gerechnet wird (Vorgabe: dieser Arbeitsbaum)")
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE / "c3d"))
    ap.add_argument("--skip-real", action="store_true", help="ohne die 33 Fremdmodell-Faelle (brauchen Download)")
    ap.add_argument("--seg-cache", default=str(common.DEFAULT_CACHE), help="Cache mit composites/ (S-dev)")
    a = ap.parse_args()
    common.low_priority()
    mc.remove = _wrap(mc.remove, "remove")
    mc.swap = _wrap(mc.swap, "swap")
    with tempfile.TemporaryDirectory() as td:
        run_edit_bench(td)
        if not a.skip_real:
            run_real_bench(td, a.cache)
        run_split(td)
        run_segment(td, a.seg_cache)
    print("%d Ausgaben erfasst mit %s und %s" % (len(REC), mc.__file__, ai.__file__))
    if a.write:
        common.write_json(a.write, REC)
    if a.check:
        ref = common.read_json(a.check)
        bad, verdict, verfahren = [], [], []
        for k, v in sorted(ref.items()):
            if a.skip_real and k.startswith("remove:") and "_0.0" in k and k not in REC:
                continue
            got = REC.get(k)
            if got is None:
                bad.append("%s fehlt" % k)
                continue
            if k.startswith("segment:"):
                if got.get("sha") != v.get("sha") or got.get("fehler") != v.get("fehler"):
                    bad.append("%s: --backend kmeans schreibt andere Dateien als 0.3.1" % k)
                if v.get("geliefert") and not got.get("geliefert"):
                    bad.append("%s: Vorgabe liefert nichts, 0.3.1 lieferte (%s)" % (k, got.get("fehler_vorgabe")))
                if got.get("verfahren_vorgabe") != (v.get("verfahren_vorgabe") or "kmeans"):
                    verfahren.append("%s: %s -> %s (%s Teile)" % (k, v.get("verfahren_vorgabe") or "kmeans", got.get("verfahren_vorgabe"), got.get("teile_vorgabe")))
                continue
            if got.get("sha") != v.get("sha") or got.get("fehler") != v.get("fehler"):
                bad.append("%s: Datei anders" % k)
            elif got.get("verdict") != v.get("verdict") or got.get("grund") != v.get("grund"):
                verdict.append("%s: %s -> %s (%s)" % (k, v.get("verdict"), got.get("verdict"), (got.get("grund") or "")[:90]))
        for k in sorted(set(REC) - set(ref)):
            bad.append("%s neu" % k)
        print("Urteil geaendert (Geometrie gleich): %d" % len(verdict))
        for x in verdict:
            print("  " + x)
        print("segment: Vorgabe waehlt anders als 0.3.1 (Schritt 4, angesagt): %d" % len(verfahren))
        for x in verfahren:
            print("  " + x)
        print("Dateien abweichend: %d" % len(bad))
        for x in bad:
            print("  " + x)
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
