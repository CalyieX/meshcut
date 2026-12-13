"""Disziplin C2: Duebel, geometrische Abnahme nach bench/BLIND_SCHNITT.md (die ersten 10 Netze der Menge x dieselben 3 Ebenen wie C1,
`--dowels` in der Vorgabe). Je Schnitt fuenf Kriterien, gemessen an den geschriebenen Dateien (OBJ, float64), nicht an meshcut.json:
1. Lochachsen beider Haelften gleich (Mitte der Lochringe am Deckel, Abstand <= 1e-6 mm).
2. Spiel radial = Lochradius (gemessen) - Stiftradius (gemessen an dowel_pin.stl) und Spiel in der Tiefe = Lochtiefe - halbe Stiftlaenge,
   je +- 0,01 mm zum eingestellten Wert.
3. Wand: Stichproben auf der Huelle im Abstand 0,99 x Wand um das Loch (Mantel, Kante, Boden) liegen im Teil (Windungszahl > 0,5);
   fehlt ein Loch (weniger als verlangt), steht es in der Ausgabe ("weggelassen").
4. Teile wasserdicht; `join` ergibt die Dreiecksfolge des Originals bitgleich.
5. Jede Zahl mit "mm" in der Duebel-Ausgabe traegt "je Seite" oder "gesamt".
Ein verletztes Kriterium = Schnitt durchgefallen.

Aufruf: python bench/ki/run_dowels.py --set C-dev|C-blind --out ERG.json [--code ORDNER] [--limit 10]
"""
import argparse
import contextlib
import io
import re
import sys
import tempfile
import time
from pathlib import Path

import common

_CODE = next((sys.argv[i + 1] for i, x in enumerate(sys.argv[:-1]) if x == "--code"), None)
if _CODE:                                                         # vor corpus: der Codestand muss als erster kkmeshcut liefern
    sys.path.insert(0, _CODE)
import corpus  # noqa: E402
import numpy as np  # noqa: E402
from run_cut import planes_for  # noqa: E402

N_MODELS = 10
COUNT = 2                      # --dowels ohne Zahl = 2
AXIS_TOL = 1e-6
CLEAR_TOL = 0.01
MM = re.compile(r"(\d+(?:\.\d+)?(?:e-?\d+)?) mm(?! je Seite| gesamt)")


def ring_stats(V, F, h):
    """Lochring am Deckel (auf der Ebene, Abstand zur Achse = Lochradius +- 5 %) und, ueber die Kanten der Rohrwand, der Ring am Boden.
    Rueckgabe: Punkte des Deckelrings, Tiefen der Bodenpunkte, Abstaende aller Ringpunkte zur Achse."""
    c, ax = np.array(h["center"]), np.array(h["axis"])
    rel = V - c
    al = rel @ ax
    rad = np.linalg.norm(rel - al[:, None] * ax, axis=1)
    eps = 1e-6 * max(1.0, float(np.abs(V).max()))
    near = np.abs(rad - h["radius"]) < 0.05 * h["radius"]
    top = near & (np.abs(al) < eps)
    hit = top[F].any(axis=1)                                     # Dreiecke an einem Deckelringpunkt: Deckel und Rohrwand
    cand = np.zeros(len(V), bool)
    cand[np.unique(F[hit])] = True
    bot = cand & near & (np.abs(al) >= eps)
    return V[top], al[bot], rad[top | bot]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE))
    ap.add_argument("--code", default=str(common.ROOT))
    ap.add_argument("--limit", type=int, default=N_MODELS)
    a = ap.parse_args()
    common.low_priority()
    import kkmeshcut as mc
    if Path(mc.__file__).resolve().parent != Path(a.code).resolve():
        sys.exit("kkmeshcut kommt aus %s, nicht aus --code %s" % (mc.__file__, a.code))
    print("Code:", mc.__file__, flush=True)
    man = corpus.manifest()
    names = man["sets"][a.set][:a.limit]
    seed0 = 60_000 if a.set.endswith("dev") else 80_000
    rows = []
    for mi, nm in enumerate(names):
        V, F = corpus.load(man["models"][nm], a.cache)
        for pi, (n, d) in enumerate(planes_for(V, seed0 + mi)):
            row = {"modell": nm, "ebene": pi}
            t0 = time.time()
            with tempfile.TemporaryDirectory(prefix="mkdow_") as td:
                src = Path(td) / "in.obj"
                src.write_bytes(mc.obj_bytes(V, F, "m"))
                out = Path(td) / "p"
                buf = io.StringIO()
                try:
                    with contextlib.redirect_stdout(buf):
                        mc.main(["split", str(src), str(out), "--plane=%.17g,%.17g,%.17g,%.17g" % (n[0], n[1], n[2], d), "--format", "obj", "--dowels"])
                except SystemExit as e:
                    if e.code not in (0, None):
                        row.update({"geliefert": False, "fehler": buf.getvalue()[-300:]})
                        rows.append(row)
                        print(nm, pi, "nicht geliefert", flush=True)
                        continue
                text = buf.getvalue()
                side, parts = mc.load_parts(out)
                dw = side["dowels"]
                holes = dw["holes"]
                row.update({"geliefert": True, "loecher": len(holes), "ausgabe": [l for l in text.splitlines() if "Duebel" in l]})
                # 1 Achsen
                axis_dev = 0.0
                clear_r, clear_d = [], []
                pin = mc.load_mesh(out / dw["pin"]["file"]) if holes else None
                if pin is not None:
                    span = np.ptp(pin.V, axis=0)
                    ia = int(np.argmax(span))
                    pin_len = float(span[ia])
                    q = [i for i in range(3) if i != ia]
                    cen = (pin.V.max(axis=0) + pin.V.min(axis=0)) / 2
                    pin_r = float(np.linalg.norm(pin.V[:, q] - cen[q], axis=1).max())
                for h in holes:
                    centers = []
                    for _, Vp, Fp in parts:
                        top, depths, rads = ring_stats(Vp, Fp, h)
                        centers.append(top.mean(axis=0) if len(top) else np.full(3, np.nan))
                        clear_r.append(float(rads.max()) - pin_r)
                        clear_d.append(float(np.abs(depths).max()) - pin_len / 2 if len(depths) else float("nan"))
                    axis_dev = max(axis_dev, float(np.linalg.norm(centers[0] - centers[1])))
                k1 = bool(axis_dev <= AXIS_TOL) if holes else True
                k2 = all(abs(x - dw["clearance_radial"]) <= CLEAR_TOL for x in clear_r) and all(abs(x - dw["clearance_depth"]) <= CLEAR_TOL for x in clear_d)
                # 3 Wand
                wall_ok = True
                for h in holes:
                    c, ax = np.array(h["center"]), np.array(h["axis"])
                    ref = np.zeros(3)
                    ref[int(np.argmin(np.abs(ax)))] = 1
                    u = np.cross(ax, ref)
                    u /= np.linalg.norm(u)
                    v = np.cross(ax, u)
                    for _, Vp, Fp in parts:
                        # Richtung ins Teil: die Bodenmitte des Lochs liegt im Teil auf der Seite, wo die Lochwand liegt
                        rel = Vp - c
                        al = rel @ ax
                        rad = np.linalg.norm(rel - al[:, None] * ax, axis=1)
                        wallpts = al[(np.abs(rad - h["radius"]) < 0.05 * h["radius"]) & (np.abs(al) > 1e-6)]
                        sgn = float(np.sign(wallpts.mean())) if len(wallpts) else 1.0
                        r0, h0, w0 = h["radius"], h["depth"], 0.99 * dw["wall"]
                        S = []
                        for ang in np.linspace(0, 2 * np.pi, 48, endpoint=False):
                            e = np.cos(ang) * u + np.sin(ang) * v
                            for t in np.linspace(0.01, h0, 13):                       # Mantel
                                S.append(c + sgn * t * ax + (r0 + w0) * e)
                            for phi in np.linspace(0, np.pi / 2, 7)[1:]:               # Kante
                                S.append(c + sgn * (h0 + w0 * np.sin(phi)) * ax + (r0 + w0 * np.cos(phi)) * e)
                            for rr in np.linspace(0, r0, 4):                           # Boden
                                S.append(c + sgn * (h0 + w0) * ax + rr * e)
                        if (mc._winding(np.array(S), Vp, Fp) < 0.5).any():
                            wall_ok = False
                reported = len(holes) == COUNT or any("weggelassen" in w for w in side.get("warnings", []) + text.splitlines())
                k3 = wall_ok and reported
                # 4 dicht + join
                tight = all(mc.edge_report(Fp, len(Vp))["watertight"] for _, Vp, Fp in parts)
                j = Path(td) / "j.obj"
                with contextlib.redirect_stdout(io.StringIO()):
                    mc.join([out], j)
                m0, m1 = mc.load_mesh(src), mc.load_mesh(j)
                same = mc.sequence_hash(m0.V, m0.F) == mc.sequence_hash(m1.V, m1.F)
                k4 = tight and same
                # 5 Beschriftung
                bad = [m for l in row["ausgabe"] for m in MM.findall(l)]
                k5 = not bad
                row.update({"achse_abweichung": axis_dev, "spiel_radial": clear_r, "spiel_tiefe": clear_d, "wand_ok": wall_ok, "gemeldet": reported,
                            "wasserdicht": tight, "join_bitgleich": same, "unbeschriftet": bad,
                            "k1": k1, "k2": k2, "k3": k3, "k4": k4, "k5": k5, "bestanden": k1 and k2 and k3 and k4 and k5})
            row["sekunden"] = round(time.time() - t0, 2)
            rows.append(row)
            print(nm, pi, "loecher", row.get("loecher"), "bestanden", row.get("bestanden"), [k for k in ("k1", "k2", "k3", "k4", "k5") if not row.get(k, True)], flush=True)
    ok = sum(1 for r in rows if r.get("bestanden"))
    summary = {"schnitte": len(rows), "bestanden": ok, "loecher_gesamt": sum(r.get("loecher", 0) for r in rows),
               "schnitte_ohne_loch": sum(1 for r in rows if r.get("geliefert") and r.get("loecher") == 0)}
    common.write_json(a.out, {"set": a.set, "code": a.code, "zusammenfassung": summary, "faelle": rows})
    print(summary)


if __name__ == "__main__":
    main()
