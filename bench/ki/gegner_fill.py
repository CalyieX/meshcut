"""Fremde Lochfueller als getrennter Prozess (Plan 1.6). Laeuft in einer EIGENEN Umgebung (venv) mit den Fremdpaketen; nichts davon wird
importiert oder mitgeliefert. GPL-Programme (PyMeshLab, pymeshfix, CGAL) werden nur aufgerufen.

Aufruf: <venv-python> gegner_fill.py VERFAHREN eingabe.off ausgabe.off
Eingabe: Netz mit Loch(ern) als OFF. Ausgabe: das Ergebnis des Verfahrens als OFF (so wie das Verfahren es liefert, ungeprueft).
Je Verfahren genau EINE Einstellung (Plan 1.2: keine Orakel-Auswahl); sie steht hier im Code und wird nicht an Ergebnissen gedreht.
"""
import sys

import numpy as np


def read_off(p):
    t = open(p, encoding="ascii").read().split()
    assert t[0] == "OFF"
    nv, nf = int(t[1]), int(t[2])
    k = 4
    V = np.array(t[k:k + 3 * nv], float).reshape(nv, 3)
    k += 3 * nv
    F = []
    for _ in range(nf):
        n = int(t[k])
        F.append([int(x) for x in t[k + 1:k + 1 + n]])
        k += 1 + n
    return V, np.array(F, np.int64)


def write_off(p, V, F):
    with open(p, "w", encoding="ascii") as f:
        f.write("OFF\n%d %d 0\n" % (len(V), len(F)))
        for v in V:
            f.write("%.17g %.17g %.17g\n" % tuple(v))
        for t in F:
            f.write("3 %d %d %d\n" % tuple(t))


def run_trimesh(V, F):
    import trimesh
    m = trimesh.Trimesh(V, F, process=False)
    trimesh.repair.fill_holes(m)                                  # Vorgabe: fuellt Dreiecks-/Viereckloecher
    return m.vertices, m.faces


def run_open3d(V, F):
    import open3d as o3d
    m = o3d.t.geometry.TriangleMesh()
    m.vertex.positions = o3d.core.Tensor(V, o3d.core.float64)
    m.triangle.indices = o3d.core.Tensor(F.astype(np.int64), o3d.core.int64)
    r = m.fill_holes(hole_size=1e30)                             # jede Lochgroesse
    return r.vertex.positions.numpy(), r.triangle.indices.numpy()


def run_pymeshlab(V, F):
    import pymeshlab
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(V, F))
    ms.meshing_close_holes(maxholesize=1_000_000)               # sonst bleiben Loecher ueber 30 Kanten offen; RefineHole bleibt aus (Vorgabe)
    m = ms.current_mesh()
    return m.vertex_matrix(), m.face_matrix()


def run_pymeshfix(V, F):
    import pymeshfix
    mf = pymeshfix.MeshFix(V, F)
    mf.repair()                                                  # Vorgabe
    return mf.points, mf.faces


def run_cgal(V, F, tmp_in):
    from CGAL.CGAL_Polygon_mesh_processing import triangulate_refine_and_fair_hole
    from CGAL.CGAL_Polyhedron_3 import Polyhedron_3
    P = Polyhedron_3(tmp_in)
    last = None
    for _ in range(1000):                                        # je Lochrand einmal (Vorgabe: fairing_continuity 1)
        border = [e for e in P.halfedges() if e.is_border()]
        if not border or len(border) == last:                    # fertig, oder das Verfahren hat das Loch nicht geschlossen
            break
        last = len(border)
        outf, outv = [], []
        triangulate_refine_and_fair_hole(P, border[0], outf, outv)
    # Ergebnis mit voller Genauigkeit auslesen (write_to_file rundet auf 6 Stellen und wuerde den Rest scheinbar veraendern)
    idx, V2 = {}, []
    for v in P.vertices():
        p = v.point()
        key = (p.x(), p.y(), p.z())
        if key not in idx:
            idx[key] = len(V2)
            V2.append(key)
    F2 = []
    for f in P.facets():
        h0 = f.halfedge()
        h, ring = h0, []
        while True:
            q = h.vertex().point()
            ring.append(idx[(q.x(), q.y(), q.z())])
            h = h.next()
            if h == h0:
                break
        F2 += [[ring[0], ring[i], ring[i + 1]] for i in range(1, len(ring) - 1)]
    return np.array(V2, float), np.array(F2, np.int64)


def main():
    meth, inp, outp = sys.argv[1:4]
    V, F = read_off(inp)
    if meth == "cgal":
        V2, F2 = run_cgal(V, F, inp)
    else:
        V2, F2 = {"trimesh": run_trimesh, "open3d": run_open3d, "pymeshlab": run_pymeshlab, "pymeshfix": run_pymeshfix}[meth](V, F)
    write_off(outp, np.asarray(V2, float), np.asarray(F2, np.int64))
    return 0


if __name__ == "__main__":
    sys.exit(main())
