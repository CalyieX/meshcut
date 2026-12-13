"""Auswertung nach den eingefrorenen Regeln (BLIND_SEGMENT.md, BLIND_FUELLER.md, BLIND_SCHNITT.md). Liest die JSON der Laeufe, rechnet
nichts neu an den Netzen. Aufruf:
  python bench/ki/report.py seg  ERG.json [--meshcut meshcut]
  python bench/ki/report.py fill ERG.json [--meshcut meshcut_neu]
  python bench/ki/report.py cut  ERG.json
"""
import argparse
import math
import sys
from collections import defaultdict

import common
import metrics

SEG_EQ, FILL_EQ, CUT_EQ = -0.05, -0.10, -0.05
SEG_OPPONENTS = ("komponenten", "kmeans", "alles_ein_teil")           # lauffaehige Gegner ohne Modell; Modell-Adapter kommen dazu, wenn lauffaehig
FILL_OPPONENTS = ("trimesh", "open3d", "pymeshlab", "pymeshfix", "cgal")
CUT_OPPONENTS = ("trimesh", "manifold")


def verdict_rule(lo, eq):
    if math.isnan(lo):
        return "nicht gemessen"
    return "besser" if lo > 0 else ("gleichwertig" if lo >= eq else "verloren")


def seg(data, me):
    out = []
    by = defaultdict(list)
    for r in data["faelle"]:
        by[r["fassung"]].append(r)
    for tag, rows in sorted(by.items()):
        meth = list(rows[0]["werte"])
        mean = {m: sum(r["werte"][m]["miou"] for r in rows) / len(rows) for m in meth}
        rand = {m: sum(r["werte"][m].get("rand_fehler", float("nan")) for r in rows) / len(rows) for m in meth}
        valid = abs(mean.get("referenz", 0) - 1.0) < 1e-12 and mean.get("alles_ein_teil", 1) <= 0.8 and mean.get("boese_vertauscht", 1) < mean["referenz"] - 0.3
        opp = [m for m in meth if m in SEG_OPPONENTS or m.startswith("modell_")]
        best = max(opp, key=lambda m: mean[m])
        d = [[r["werte"][me]["miou"] - r["werte"][best]["miou"]] for r in rows]
        mu, lo, hi = metrics.paired_bootstrap(d)
        sd = float(__import__("numpy").std([x[0] for x in d], ddof=1)) if len(d) > 1 else float("nan")
        rt = [r.get("rundlauf_bitgleich") for r in rows]
        out.append("Fassung %s: %d Netze, Messung %s" % (tag, len(rows), "gueltig" if valid else "UNGUELTIG"))
        for m in meth:
            out.append("  %-18s mIoU %.3f   Rand-Fehler %.3f" % (m, mean[m], rand[m]))
        out.append("  bester Gegner: %s; %s - Gegner: %+.3f [%.3f, %.3f], Streuung je Netz %.3f -> %s" % (best, me, mu, lo, hi, sd, verdict_rule(lo, SEG_EQ)))
        out.append("  H1 segment->split->join bitgleich: %d von %d (%d Fehler)" % (sum(1 for x in rt if x), len(rt), sum(1 for x in rt if x is None)))
    return "\n".join(out)


def fill(data, me):
    rows = [r for r in data["faelle"] if r.get("verdict") != "kein Fleck"]
    meth = sorted({r["verfahren"] for r in rows})
    case = defaultdict(dict)
    for r in rows:
        case[(r["modell"], r["anteil"])][r["verfahren"]] = r
    out = []
    for strat in (None, "glatt", "detail", "eben"):
        cs = {k: v for k, v in case.items() if strat is None or next(iter(v.values())).get("umgebung") == strat}
        if not cs:
            continue
        out.append("Umgebung %s: %d Faelle" % (strat or "alle", len(cs)))
        rate = {}
        for m in meth:
            g = sum(1 for v in cs.values() if v.get(m, {}).get("gut"))
            gs = sum(1 for v in cs.values() if v.get(m, {}).get("gut_streng"))
            ok = [v[m] for v in cs.values() if m in v and v[m].get("verdict") == "ok"]
            okg = sum(1 for x in ok if x.get("gut"))
            hid = sum(1 for v in cs.values() if v.get(m, {}).get("verschwiegen"))
            rest = sum(1 for v in cs.values() if v.get(m, {}).get("rest_fehlend", 0))
            rate[m] = g / len(cs)
            extra = ""
            if m.startswith("meshcut"):
                lo, _ = metrics.wilson(okg, len(ok))
                extra = "  ok %d, davon gut %d (Wilson-Untergrenze %.2f), ok-und-gut %d, verschwiegen %d" % (len(ok), okg, lo, okg, hid)
            out.append("  %-12s gut %3d (%.0f %%)  streng %3d  Rest veraendert in %d Faellen%s" % (m, g, 100 * rate[m], gs, rest, extra))
        opp = [m for m in meth if m in FILL_OPPONENTS]
        if me in meth and opp:
            best = max(opp, key=lambda m: rate[m])
            per_model = defaultdict(list)
            b = c = 0
            for (mod, _), v in cs.items():
                a1, a2 = bool(v.get(me, {}).get("gut")), bool(v.get(best, {}).get("gut"))
                per_model[mod].append(int(a1) - int(a2))
                b += a1 and not a2
                c += a2 and not a1
            mu, lo, hi = metrics.paired_bootstrap(list(per_model.values()))
            out.append("  %s gegen besten Gegner %s: %+.3f [%.3f, %.3f], McNemar p=%.3g (b=%d, c=%d) -> %s" % (me, best, mu, lo, hi, metrics.mcnemar_exact(b, c), b, c, verdict_rule(lo, FILL_EQ)))
    return "\n".join(out)


def cut(data, me="meshcut"):
    rows = data["faelle"]
    meth = sorted({r["verfahren"] for r in rows})
    case = defaultdict(dict)
    for r in rows:
        case[(r["modell"], r["ebene"])][r["verfahren"]] = r
    out = []
    for strat in (None, False, True):
        cs = {k: v for k, v in case.items() if strat is None or next(iter(v.values()))["loch"] == strat}
        if not cs:
            continue
        out.append("Netze %s: %d Schnitte" % ({None: "alle", False: "geschlossen", True: "mit Loch"}[strat], len(cs)))
        rate = {}
        for m in meth:
            s = sum(1 for v in cs.values() if v.get(m, {}).get("erfolg"))
            rate[m] = s / len(cs)
            lo, hi = metrics.wilson(s, len(cs))
            out.append("  %-9s Erfolg %3d (%.0f %%, %.0f-%.0f %%)" % (m, s, 100 * rate[m], 100 * lo, 100 * hi))
        if me in meth:
            jb = [v[me].get("join_bitgleich") for v in cs.values() if me in v and v[me].get("teile")]
            out.append("  H1 join bitgleich: %d von %d gelieferten Schnitten" % (sum(1 for x in jb if x), len(jb)))
            opp = [m for m in meth if m in CUT_OPPONENTS]
            best = max(opp, key=lambda m: rate[m])
            per_model = defaultdict(list)
            b = c = 0
            for (mod, _), v in cs.items():
                a1, a2 = bool(v.get(me, {}).get("erfolg")), bool(v.get(best, {}).get("erfolg"))
                per_model[mod].append(int(a1) - int(a2))
                b += a1 and not a2
                c += a2 and not a1
            mu, lo, hi = metrics.paired_bootstrap(list(per_model.values()))
            out.append("  meshcut gegen %s: %+.3f [%.3f, %.3f], McNemar p=%.3g (b=%d, c=%d) -> %s" % (best, mu, lo, hi, metrics.mcnemar_exact(b, c), b, c, verdict_rule(lo, CUT_EQ)))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("seg", "fill", "cut"))
    ap.add_argument("file")
    ap.add_argument("--meshcut")
    a = ap.parse_args()
    data = common.read_json(a.file)
    if a.what == "seg":
        print(seg(data, a.meshcut or "meshcut"))
    elif a.what == "fill":
        print(fill(data, a.meshcut or "meshcut_neu"))
    else:
        print(cut(data, a.meshcut or "meshcut"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
