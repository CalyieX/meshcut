"""Testkorpus mit Lizenz und Pruefsumme (Plan Abschnitt 1.5).

Quellen (nur frei nutzbare Lizenzen, Netze werden NIE ins Repo gelegt, nur dieses Skript und die Liste mit Pruefsummen):
  * Thingi10K (https://huggingface.co/datasets/Thingi10K/Thingi10K, Revision REV fest): je Modell eigene Lizenz im Feld `License`.
    Genommen werden 'Public Domain', 'Creative Commons - Public Domain Dedication' (CC0) und 'Creative Commons - Attribution' (CC BY, mit
    Namensnennung in corpus_manifest.json). Abweichung vom Plan: der Plan nannte nur die 187 gemeinfreien; davon erfuellen nur 16 die
    Netzbedingungen (geschlossen, mannigfaltig, eine Huelle, ohne Selbstschnitt) - zu wenig fuer 40+15 bzw. 100+20 Netze. CC BY ist kommerziell
    nutzbar; die Netze werden nur lokal gemessen und nicht veroeffentlicht, die Urheber stehen in der Liste.
  * Keenan Crane Model Repository (CC0 1.0 je Modell auf der Seite ausgewiesen), nur Modelle, die NICHT in alecjacobson/common-3d-test-models
    vorkommen (dort liegt die verbrauchte blinde Menge).
Nicht verwendet: PartObjaverse-Tiny (CC BY-NC; Rechtsfrage offen, Plan 1.5), Princeton-Benchmark, common-3d-test-models (keine Lizenzangaben).

Aufteilung Entwicklung/blind: je Thing (bzw. Keenan-Modell) per SHA-256 von SALT + Kennung; ein Thing liegt nie in beiden Mengen.

Aufruf:
  python bench/ki/corpus.py manifest      # Liste bauen (laedt Metadaten + Keenan-Zips, fragt Pruefsummen bei Hugging Face ab)
  python bench/ki/corpus.py fetch [--set F-dev ...]   # Netze laden und gegen die Pruefsumme pruefen
  python bench/ki/corpus.py blind2        # Ueberarbeitung S: neue blinde Teile-Menge P-blind2 (einmal)
"""
import argparse
import csv
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

import common
import numpy as np

import kkmeshcut as mc  # noqa: E402

REV = "2d5d3b2f3cd3711028ad75b12788c13b25559ec6"                     # Thingi10K-Datensatz auf Hugging Face, Stand 12.08.2026
HF = "https://huggingface.co/datasets/Thingi10K/Thingi10K"
META = ("input_summary.csv", "geometry_data.csv", "contextual_data.csv")
KEENAN = "https://www.cs.cmu.edu/~kmcrane/Projects/ModelRepository/"
KEENAN_CC0 = ("blub", "bob", "pig", "oloid", "desertrose", "snakeboard", "inigo", "yeahright", "constant-width", "dinoshade")   # CC0 laut Seite (13.12.2026)
SALT = "meshcut-ki-niveau-2026-12-13|"
LICENSES = {"Public Domain": ("PD", 0), "Creative Commons - Public Domain Dedication": ("CC0-1.0", 0), "Creative Commons - Attribution": ("CC-BY", 1)}
CLEAN = ("No duplicated faces", "Closed", "Edge manifold", "No degenerate faces", "Vertex manifold", "PWN", "Single Component")
MANIFEST = common.HERE / "corpus_manifest.json"

# Mengen: (Name, Flaechen min, max, Anzahl Entwicklung, Anzahl blind)
SETS = {"F": (10_000, 100_000, 15, 40),                              # Loch fuellen (Plan 1.3)
        "C": (2_000, 100_000, 20, 100),                              # Ebenenschnitt (Plan 1.4); 30 der blinden bekommen kleine Loecher
        "P": (1_000, 40_000, 20, 60)}                                # Einzelteile fuer die zusammengesetzten Netze S-eigen (Plan 1.2)


def _get(url, timeout=300):
    req = urllib.request.Request(url, headers={"User-Agent": "meshcut-bench"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def is_dev(key):
    return int(common.sha256_bytes((SALT + key).encode())[:8], 16) % 4 == 0


def order_key(key):
    return common.sha256_bytes((SALT + "order|" + key).encode())


def _hf_sizes(paths):
    out = {}
    for i in range(0, len(paths), 100):
        body = json.dumps({"paths": paths[i:i + 100], "expand": False}).encode()
        req = urllib.request.Request("https://huggingface.co/api/datasets/Thingi10K/Thingi10K/paths-info/" + REV, data=body,
                                     headers={"Content-Type": "application/json", "User-Agent": "meshcut-bench"})
        with urllib.request.urlopen(req, timeout=120) as r:
            for e in json.loads(r.read()):
                out[e["path"]] = e["lfs"]["oid"] if e.get("lfs") else None
    return out


def _keenan_mesh(data):
    """Groesstes geschlossenes Dreiecksnetz aus einem Keenan-Zip (OBJ)."""
    best = None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if n.lower().endswith(".obj") and "__MACOSX" not in n:
                try:
                    V, F = _obj_vf(z.read(n))
                except mc.MeshcutError as e:
                    print("keenan %s: %s" % (n, str(e)[:80]))
                    continue
                if best is None or len(F) > len(best[2]):
                    best = (n, V, F)
    return best


def _obj_vf(b):
    """OBJ-Bytes -> ein verschweisstes Netz (alle Objekte zusammen, wie load_mesh)."""
    meshes = mc.read_meshes_bytes("obj", b, "keenan")
    return mc.weld_triangles(np.concatenate([m.V[m.F] for m in meshes]))


def clean_mesh(V, F):
    er = mc.edge_report(F, len(V))
    return bool(er["watertight"]) and len(np.unique(_comp(F))) == 1 and mc.volume_area(V, F)[0] > 0


def _comp(F):
    import kkmeshcut_ai as ai
    return ai.shell_labels(mc.Mesh(np.zeros((int(F.max()) + 1, 3)), F))


def _candidates(cache):
    """Alle Netze, die Lizenz und Netzbedingungen erfuellen (Thingi10K + Keenan), mit dev-Kennzeichen und Reihenfolge. Rueckgabe: (Liste, meta_sha)."""
    meta = Path(cache) / "thingi_meta"
    meta.mkdir(parents=True, exist_ok=True)
    meta_sha = {}
    for f in META:
        p = meta / f
        if not p.exists():
            p.write_bytes(_get("%s/resolve/%s/metadata/%s" % (HF, REV, f)))
        meta_sha[f] = common.sha256_file(p)
    inp = list(csv.DictReader(open(meta / "input_summary.csv", encoding="utf-8")))
    geo = {r["file_id"]: r for r in csv.DictReader(open(meta / "geometry_data.csv", encoding="utf-8"))}
    ctx = {r["Thing ID"]: r for r in csv.DictReader(open(meta / "contextual_data.csv", encoding="utf-8"))}
    per_thing = {}
    for r in inp:
        if r["License"] not in LICENSES or not all(r[k] == "TRUE" for k in CLEAN):
            continue
        g = geo.get(r["ID"])
        if g is None or int(g["num_self_intersections"]) != 0:
            continue
        t = r["Thing ID"]
        if t not in per_thing or int(r["ID"]) < int(per_thing[t]["ID"]):     # ein Modell je Thing (Varianten desselben Dings sind fast gleich)
            per_thing[t] = r
    cands = []
    for t, r in per_thing.items():
        lic, rank = LICENSES[r["License"]]
        c = ctx.get(t, {})
        cands.append({"name": "thingi_%s" % r["ID"], "source": "thingi10k", "thing": t, "file_id": r["ID"], "faces": int(geo[r["ID"]]["num_faces"]),
                      "license": lic, "rank": rank, "author": (c.get("Author") or "").strip(), "title": (c.get("Name") or "").strip(),
                      "origin": "https://www.thingiverse.com/thing:%s" % t, "key": "thing:" + t})
    kdir = Path(cache) / "keenan"
    kdir.mkdir(parents=True, exist_ok=True)
    for k in KEENAN_CC0:
        zp = kdir / (k + ".zip")
        if not zp.exists():
            zp.write_bytes(_get(KEENAN + k + ".zip"))
        best = _keenan_mesh(zp.read_bytes())
        if best is None or not clean_mesh(best[1], best[2]):
            print("keenan %s: kein geschlossenes Netz mit einer Huelle - nicht verwendet" % k)
            continue
        cands.append({"name": "keenan_" + k, "source": "keenan", "member": best[0], "faces": int(len(best[2])), "license": "CC0-1.0", "rank": 0,
                      "author": "Keenan Crane", "title": k, "origin": KEENAN, "key": "keenan:" + k, "zip_sha256": common.sha256_file(zp)})
    for c in cands:
        c["dev"] = is_dev(c["key"])
        c["order"] = order_key(c["key"])
    return cands, meta_sha


def _finish(c, sha):
    c.pop("order"); c.pop("rank")
    if c["source"] == "thingi10k":
        p = "raw_meshes/%s.stl" % c["file_id"]
        if not sha.get(p):
            raise SystemExit("keine Pruefsumme fuer " + p)
        c["url"] = "%s/resolve/%s/%s" % (HF, REV, p)
        c["sha256"] = sha[p]
    return c


def build_manifest(cache):
    cands, meta_sha = _candidates(cache)
    sets = {}
    for s, (lo, hi, nd, nb) in SETS.items():
        el = sorted((c for c in cands if lo <= c["faces"] <= hi), key=lambda c: (c["rank"], c["order"]))
        dev = [c["name"] for c in el if c["dev"]][:nd]
        blind = [c["name"] for c in el if not c["dev"]][:nb]
        if len(dev) < nd or len(blind) < nb:
            print("Menge %s: nur %d/%d Entwicklung, %d/%d blind" % (s, len(dev), nd, len(blind), nb))
        sets[s + "-dev"], sets[s + "-blind"] = dev, blind
    used = {n for v in sets.values() for n in v}
    by = {c["name"]: c for c in cands if c["name"] in used}
    paths = ["raw_meshes/%s.stl" % c["file_id"] for c in by.values() if c["source"] == "thingi10k"]
    sha = _hf_sizes(paths)
    for c in by.values():
        _finish(c, sha)
    man = {"thingi10k_revision": REV, "metadata_sha256": meta_sha, "salt": SALT, "sets": sets, "models": dict(sorted(by.items())),
           "set_hash": {k: common.list_hash(v) for k, v in sets.items()}}
    common.write_json(MANIFEST, man)
    for k, v in sets.items():
        print("%-8s %3d  %s" % (k, len(v), man["set_hash"][k][:16]))


def add_blind2(cache, n=60):
    """Ueberarbeitung S (Plan 3.3): neue blinde Teile-Menge P-blind2 - dieselben Bedingungen wie P (1 000-40 000 Dreiecke, nicht dev, gleiche
    Reihenfolge), aber kein Netz, das S je gesehen hat (P-dev, P-blind). Netze aus F/C duerfen dabei sein: neue Teile ohne jede Vorgeschichte
    gibt es im Bereich nur 29 (Stand 13.12.2026), zu wenig fuer 60. Die bestehenden Mengen und Modelle bleiben unveraendert."""
    man = manifest()
    if "P-blind2" in man["sets"]:
        raise SystemExit("P-blind2 gibt es schon - eine blinde Menge wird nicht neu gezogen")
    cands, _ = _candidates(cache)
    used = set(man["sets"]["P-dev"]) | set(man["sets"]["P-blind"])
    lo, hi = SETS["P"][:2]
    el = sorted((c for c in cands if lo <= c["faces"] <= hi and not c["dev"] and c["name"] not in used), key=lambda c: (c["rank"], c["order"]))[:n]
    if len(el) < n:
        raise SystemExit("nur %d neue Teile" % len(el))
    sha = _hf_sizes(["raw_meshes/%s.stl" % c["file_id"] for c in el if c["source"] == "thingi10k"])
    for c in el:
        c = _finish(c, sha)
        if c["name"] in man["models"] and man["models"][c["name"]] != c:
            raise SystemExit("Eintrag weicht ab: " + c["name"])
        man["models"][c["name"]] = c
    man["models"] = dict(sorted(man["models"].items()))
    man["sets"]["P-blind2"] = [c["name"] for c in el]
    man["set_hash"]["P-blind2"] = common.list_hash(man["sets"]["P-blind2"])
    common.write_json(MANIFEST, man)
    print("P-blind2 %d  %s" % (n, man["set_hash"]["P-blind2"]))


def model_path(entry, cache):
    return Path(cache) / "models" / (entry["name"] + ".stl")


def fetch(entry, cache):
    """Netz laden (einmal), Pruefsumme pruefen, als STL im Cache. Rueckgabe: Pfad."""
    p = model_path(entry, cache)
    if p.exists():
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    if entry["source"] == "thingi10k":
        data = _get(entry["url"])
        if common.sha256_bytes(data) != entry["sha256"]:
            raise SystemExit("Pruefsumme falsch: " + entry["name"])
        p.write_bytes(data)
    else:
        zp = Path(cache) / "keenan" / (entry["title"] + ".zip")
        if not zp.exists():
            zp.write_bytes(_get(KEENAN + entry["title"] + ".zip"))
        if common.sha256_file(zp) != entry["zip_sha256"]:
            raise SystemExit("Pruefsumme falsch: " + entry["name"])
        with zipfile.ZipFile(zp) as z:
            V, F = _obj_vf(z.read(entry["member"]))
        p.write_bytes(mc.stl_bytes(V, F))
    return p


def load(entry, cache):
    """(V, F) eines Korpusmodells, zusammengeschweisst (STL hat keine gemeinsamen Eckpunkte)."""
    m = mc.load_mesh(fetch(entry, cache))
    return np.asarray(m.V, float), np.asarray(m.F, np.int64)


def manifest():
    return common.read_json(MANIFEST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("manifest", "fetch", "blind2"))
    ap.add_argument("--cache", default=str(common.DEFAULT_CACHE))
    ap.add_argument("--set", action="append")
    a = ap.parse_args()
    if a.cmd == "manifest":
        build_manifest(a.cache)
        return 0
    if a.cmd == "blind2":
        add_blind2(a.cache)
        return 0
    man = manifest()
    names = sorted({n for s in (a.set or man["sets"]) for n in man["sets"][s]})
    for i, n in enumerate(names):
        fetch(man["models"][n], a.cache)
        if i % 20 == 0:
            print("%d/%d" % (i + 1, len(names)), flush=True)
    print("geladen: %d" % len(names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
