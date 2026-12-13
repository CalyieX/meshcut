"""Schritt 2 KI-Niveau-Plan: Deckel auch bei Netzen mit Loechern, wenn die Schnittschleife geschlossen ist (Vorbild: Bericht c, M1).

Ein Loch der Eingabe bleibt offen; jede Schnittschleife, die das Loch nicht beruehrt, wird gedeckelt. Trifft die Ebene das Loch, bricht
split ab (Vorgabe) oder laesst mit --cap auto dieses Teil ohne Deckel und meldet es. Rundlauf bitgleich in jedem Fall."""
import json

import numpy as np
import pytest

import kkmeshcut as mc
import shapes


def holed_sphere(r_hole=0.25):
    m = shapes.sphere(n=32, m=20)
    cen = m.V[m.F].mean(axis=1)
    hole = np.linalg.norm(cen - np.array([0.0, 0.0, 1.0]), axis=1) < r_hole
    return mc.Mesh(m.V, m.F[~hole])


def write(tmp_path, mesh, name="in.obj"):
    p = tmp_path / name
    p.write_bytes(mc.mesh_bytes("obj", mesh.V, mesh.F))
    return p


def same_as_source(src, joined):
    a, b = mc.load_mesh(src), mc.load_mesh(joined)
    return mc.sequence_hash(a.V, a.F) == mc.sequence_hash(b.V, b.F)


def test_cut_away_from_the_hole_gets_caps_and_only_the_hole_stays_open(tmp_path):
    m = holed_sphere()
    n_open = mc.edge_report(m.F, len(m.V))["open"]
    assert n_open > 0
    res = mc.split_planes(m, [mc.parse_plane("z=0.1")])
    assert [p.n_cap > 0 for p in res.parts] == [True, True]
    opens = sorted(mc.edge_report(p.F, len(p.V))["open"] for p in res.parts)
    assert opens == [0, n_open]                                            # unteres Teil dicht, oberes hat genau das Loch
    src = write(tmp_path, m)
    r = mc.split(src, tmp_path / "p", plane=["z=0.1"], format="obj")
    assert any("Loecher" in w for w in r["warnings"])
    v = mc.verify(tmp_path / "p", source=src)
    assert v["ok"], [c for c in v["checks"] if not c[1]]
    mc.join([tmp_path / "p"], tmp_path / "j.obj")
    assert same_as_source(src, tmp_path / "j.obj")


def test_two_planes_on_a_holed_mesh(tmp_path):
    m = holed_sphere()
    src = write(tmp_path, m)
    mc.split(src, tmp_path / "p", plane=["z=0.1", "z=-0.5"], format="obj")
    v = mc.verify(tmp_path / "p", source=src)
    assert v["ok"], [c for c in v["checks"] if not c[1]]
    mc.join([tmp_path / "p"], tmp_path / "j.obj")
    assert same_as_source(src, tmp_path / "j.obj")


def test_plane_through_the_hole_is_refused_by_default(tmp_path):
    m = holed_sphere()
    with pytest.raises(mc.MeshcutError, match="trifft ein Loch"):
        mc.split_planes(m, [mc.parse_plane("x=0.05")])


def test_plane_through_the_hole_with_cap_auto_leaves_that_part_open_and_says_so(tmp_path):
    m = holed_sphere()
    res = mc.split_planes(m, [mc.parse_plane("x=0.05")], cap="auto")
    assert res.report["open_cuts"] == 1
    src = write(tmp_path, m)
    r = mc.split(src, tmp_path / "p", plane=["x=0.05"], format="obj", cap="auto")
    assert any("ohne Deckel" in w for w in r["warnings"])
    v = mc.verify(tmp_path / "p", source=src)
    assert v["ok"]
    mc.join([tmp_path / "p"], tmp_path / "j.obj")
    assert same_as_source(src, tmp_path / "j.obj")


def test_cli_cap_auto(tmp_path, capsys):
    src = write(tmp_path, holed_sphere())
    assert mc.main(["split", str(src), str(tmp_path / "p"), "--plane", "x=0.05", "--format", "obj", "--cap", "auto"]) in (0, None)
    assert "ohne Deckel" in capsys.readouterr().out
    with pytest.raises((SystemExit, mc.MeshcutError)):
        mc.main(["split", str(src), str(tmp_path / "q"), "--plane", "x=0.05", "--format", "obj"])


def test_verify_notices_an_extra_open_edge_in_a_holed_split(tmp_path):
    m = holed_sphere()
    src = write(tmp_path, m)
    mc.split(src, tmp_path / "p", plane=["z=0.1"], format="obj")
    sp = tmp_path / "p" / mc.SIDECAR
    side = json.loads(sp.read_text(encoding="utf-8"))
    side["source"]["open_edges"] -= 1                                      # als haette die Eingabe ein Loch weniger: Teile haben eine offene Kante zu viel
    sp.write_text(json.dumps(side), encoding="utf-8")
    v = mc.verify(tmp_path / "p")
    assert not v["ok"] and any(c[0] == "wasserdicht" and not c[1] for c in v["checks"])


def test_closed_mesh_sidecar_has_no_open_edge_fields(tmp_path):
    src = write(tmp_path, shapes.sphere(n=32, m=20))
    mc.split(src, tmp_path / "p", plane=["z=0.1"], format="obj")
    side = json.loads((tmp_path / "p" / mc.SIDECAR).read_text(encoding="utf-8"))
    assert "open_edges" not in side["source"] and "volume_origin" not in side["source"]


def test_non_manifold_edges_are_still_refused():
    m = shapes.sphere(n=32, m=20)
    bad = mc.Mesh(m.V, np.vstack([m.F, m.F[:1]]))                          # ein Dreieck doppelt: Kante mit gleicher Richtung zweimal
    with pytest.raises(mc.MeshcutError, match="wasserdicht"):
        mc.split_planes(bad, [mc.parse_plane("z=0.1")])


def grid_cube(n=4, size=2.0):
    """Wuerfel [0, size]^3 mit n x n Quadraten je Seite (Dreiecke nach aussen orientiert, Eckpunkte gemeinsam)."""
    idx, V, F = {}, [], []

    def vid(p):
        k = tuple(round(float(x), 9) for x in p)
        if k not in idx:
            idx[k] = len(V)
            V.append(k)
        return idx[k]
    t = np.linspace(0.0, size, n + 1)
    for ax in range(3):
        for side in (0.0, size):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for i in range(n):
                for j in range(n):
                    q = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = np.zeros(3)
                        p[ax], p[u], p[v] = side, t[a], t[b]
                        q.append(vid(p))
                    if side == 0.0:
                        q = q[::-1]
                    F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return mc.Mesh(np.array(V, float), np.array(F, np.int64))


def test_hole_edge_lying_on_the_plane_is_not_taken_as_cut_edge(tmp_path):
    """Liegt der Rand eines Lochs genau auf der Ebene, ist er keine Schnittkante: die Schleife ist dann nicht geschlossen und split bricht ab
    (statt mit dem alten Lochrand einen Deckel ueber das Loch zu legen)."""
    m = grid_cube()
    P = m.V[m.F]
    cen = P.mean(axis=1)
    top = np.all(np.abs(P[:, :, 2] - 2.0) < 1e-12, axis=1)
    hole = top & (cen[:, 0] > 1.0) & (cen[:, 0] < 1.5) & (cen[:, 1] > 0.5) & (cen[:, 1] < 1.5)
    assert hole.sum() == 4
    src = write(tmp_path, mc.Mesh(m.V, m.F[~hole]))
    with pytest.raises(mc.MeshcutError, match="Loch"):
        mc.split(src, tmp_path / "p", plane=["x=1"], format="obj")
    side = mc.split(src, tmp_path / "q", plane=["x=1"], format="obj", cap="auto")
    assert side.get("open_cuts", 0) >= 1 or any("ohne Deckel" in w for w in side.get("warnings", []))


@pytest.mark.parametrize("below", [False, True])
def test_hole_rim_on_the_plane_gets_no_cap(tmp_path, below):
    """Ein Lochrand, der ganz auf der Ebene liegt (Band am Aequator entfernt, Schnitt am Aequator), ist kein Schnitt: kein Deckel ueber dem Loch
    und keine lose Deckelscheibe im anderen Teil. Eine zweite, geschlossene Kugel daneben sorgt dafuer, dass die Ebene wirklich schneidet.
    Fehler vor dem Fix (Band unter dem Aequator): Teil oben bekam einen Deckel ueber das Loch, Teil unten eine lose Scheibe mit 32 offenen Kanten."""
    m = shapes.sphere(n=32, m=20)
    cz = m.V[m.F][:, :, 2]
    band = ((cz.max(axis=1) <= 1e-12) & (cz.min(axis=1) > -0.2)) if below else ((cz.min(axis=1) >= -1e-12) & (cz.max(axis=1) < 0.2))
    holed = m.F[~band]
    V = np.vstack([m.V, m.V + np.array([3.0, 0.0, 0.1])])
    F = np.vstack([holed, m.F + len(m.V)])
    src = write(tmp_path, mc.Mesh(V, F))
    mc.split(src, tmp_path / "p", plane=["z=0"], format="obj")
    parts = mc.load_parts(tmp_path / "p")[1]
    for _, Vp, Fp in parts:                                         # kein Teil hat Dreiecke auf z=0 ausserhalb der geschlossenen Kugel (x > 2)
        P = Vp[Fp]
        on_plane = np.all(np.abs(P[:, :, 2]) < 1e-12, axis=1) & (P[:, :, 0].mean(axis=1) < 1.5)
        assert not on_plane.any()
    assert sum(mc.edge_report(Fp, len(Vp))["open"] for _, Vp, Fp in parts) == mc.edge_report(F, len(V))["open"] == 64
