"""Fueller-Adapter fuer meshcut: CGAL `triangulate_refine_and_fair_hole` als getrennt installiertes Programm (MESHCUT_FILLER_CMD).

CGAL ist GPL und wird deshalb weder in meshcut eingebunden noch mitgeliefert; dieses Skript laeuft in einer eigenen Umgebung
(`pip install cgal`) und wird von meshcut nur als Befehl aufgerufen:

    MESHCUT_FILLER_CMD="C:/pfad/zur/venv/python.exe docs/filler_cgal.py {input} {output}"
    meshcut remove modell.obj --name fleck --filler command --out neu.obj

Vertrag (meshcut prueft alles, was zurueckkommt - ein Adapter liefert nur):
  Eingabe {input} (JSON): {"meshcut_filler": 1,
      "rim": [[x, y, z], ...]                Randpunkte des Lochs; die neuen Dreiecke enthalten jede Randkante als k -> k+1,
      "ring": {"points": [...], "triangles": [[a, b, c], ...]}}   behaltene Flaechen um das Loch (die ersten Punkte = rim)
  Ausgabe {output} (JSON): {"points": [[x, y, z], ...],      nur die NEUEN Punkte
      "triangles": [[a, b, c], ...]}          Nummern 0..m-1 = rim, ab m = die neuen Punkte
Randpunkte werden nicht veraendert; ein Ergebnis, das den Vertrag bricht, wird von meshcut verworfen.
"""
import json
import sys
import tempfile
from pathlib import Path


def main():
    from CGAL.CGAL_Polygon_mesh_processing import triangulate_refine_and_fair_hole
    from CGAL.CGAL_Polyhedron_3 import Polyhedron_3
    inp, outp = sys.argv[1], sys.argv[2]
    job = json.loads(Path(inp).read_text(encoding="utf-8"))
    rim = [tuple(map(float, p)) for p in job["rim"]]
    pts = [tuple(map(float, p)) for p in job["ring"]["points"]]
    tris = [tuple(int(x) for x in t) for t in job["ring"]["triangles"]]
    m = len(rim)
    with tempfile.TemporaryDirectory() as d:
        off = Path(d) / "ring.off"
        lines = ["OFF", "%d %d 0" % (len(pts), len(tris))]
        lines += ["%r %r %r" % p for p in pts]
        lines += ["3 %d %d %d" % t for t in tris]
        off.write_text("\n".join(lines) + "\n", encoding="ascii")
        P = Polyhedron_3(str(off))
    if P.size_of_vertices() != len(pts):
        raise SystemExit("Ring liess sich nicht als Polyeder lesen")
    key = lambda p: (p.x(), p.y(), p.z())                                   # noqa: E731
    rim_at = {p: i for i, p in enumerate(rim)}
    start = None
    for h in P.halfedges():                                                  # Randhalbkante auf dem Lochrand: von rim[k] nach rim[k+1]
        if h.is_border():
            a, b = rim_at.get(key(h.opposite().vertex().point())), rim_at.get(key(h.vertex().point()))
            if a is not None and b is not None and (a + 1) % m == b:
                start = h
                break
    if start is None:
        raise SystemExit("Lochrand im Ring nicht gefunden")
    before = set()
    for t in tris:
        before.add(frozenset(pts[i] for i in t))
    triangulate_refine_and_fair_hole(P, start, [], [])
    new_pts, new_at, out_tris = [], {}, []
    ring_only = set(pts[m:])
    for f in P.facets():
        h0 = f.halfedge()
        h, ring = h0, []
        while True:
            ring.append(key(h.vertex().point()))
            h = h.next()
            if h == h0:
                break
        if len(ring) != 3 or frozenset(ring) in before or any(p in ring_only for p in ring):
            continue
        ids = []
        for p in ring:
            if p in rim_at:
                ids.append(rim_at[p])
            else:
                if p not in new_at:
                    new_at[p] = m + len(new_pts)
                    new_pts.append(list(p))
                ids.append(new_at[p])
        out_tris.append(ids)
    Path(outp).write_text(json.dumps({"points": new_pts, "triangles": out_tris}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
