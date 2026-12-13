"""Schritt 5 KI-Niveau-Plan: Duebel mit Spielmass (Kriterien C2 aus bench/BLIND_SCHNITT.md als Tests)."""
import json
import math

import numpy as np
import pytest

import kkmeshcut as mc
import shapes


def box(sx=40.0, sy=30.0, sz=50.0):
    m = shapes.cube(1.0)
    V = (m.V - m.V.min(axis=0)) / np.ptp(m.V, axis=0) * np.array([sx, sy, sz])
    return mc.Mesh(V, m.F)


def write(tmp_path, mesh, name="in.stl"):
    p = tmp_path / name
    p.write_bytes(mc.mesh_bytes("stl", mesh.V, mesh.F))
    return p


def split_dowels(tmp_path, mesh, n=2, extra=None, plane="z=25"):
    src = write(tmp_path, mesh)
    opts = {"plane": [plane], "format": "stl", "dowels": n}
    opts.update(extra or {})
    side = mc.split(src, tmp_path / "p", **opts)
    return src, side


def test_holes_share_axes_and_have_the_set_clearance(tmp_path):
    src, side = split_dowels(tmp_path, box())
    dw = side["dowels"]
    assert len(dw["holes"]) == 2
    for h in dw["holes"]:
        assert h["radius"] == pytest.approx(mc.DOWEL_D / 2 + 0.15, abs=1e-12)
        assert h["depth"] == pytest.approx(mc.DOWEL_DEPTH + 0.2, abs=1e-12)
    parts = mc.load_parts(tmp_path / "p")[1]
    # gemessen: Ringpunkte am Deckel in beiden Teilen auf demselben Kreis um dieselbe Achse
    for h in dw["holes"]:
        c, ax = np.array(h["center"]), np.array(h["axis"])
        for _, V, F in parts:
            rel = V - c
            along = rel @ ax
            radial = np.linalg.norm(rel - along[:, None] * ax, axis=1)
            ring = np.abs(radial - h["radius"]) < 1e-4                      # STL: float32, Kriterium C2 erlaubt 0,01 mm
            assert ring.sum() >= 2 * mc.DOWEL_SEGMENTS                     # Ring am Deckel und am Boden
            depth = np.abs(along[ring]).max()
            assert depth == pytest.approx(h["depth"], abs=1e-4)
    pin = mc.load_mesh(tmp_path / "p" / dw["pin"]["file"])
    rel = pin.V - pin.V.mean(axis=0)
    span = np.ptp(pin.V, axis=0)
    assert sorted(span)[-1] == pytest.approx(2 * mc.DOWEL_DEPTH, abs=1e-5)              # Stiftlaenge gesamt
    rad = np.sort(np.linalg.norm(rel[:, np.argsort(span)[:2]], axis=1))[-1]
    assert rad == pytest.approx(mc.DOWEL_D / 2, abs=1e-5)
    # Spiel radial = Lochradius - Stiftradius (je Seite), Tiefe = Lochtiefe - halbe Stiftlaenge
    assert dw["holes"][0]["radius"] - rad == pytest.approx(0.15, abs=0.01)
    assert dw["holes"][0]["depth"] - sorted(span)[-1] / 2 == pytest.approx(0.2, abs=0.01)


def test_parts_with_holes_are_watertight_and_join_is_bit_identical(tmp_path):
    src, side = split_dowels(tmp_path, box())
    for _, V, F in mc.load_parts(tmp_path / "p")[1]:
        assert mc.edge_report(F, len(V))["watertight"]
    v = mc.verify(tmp_path / "p", source=src)
    assert v["ok"], [c for c in v["checks"] if not c[1]]
    mc.join([tmp_path / "p"], tmp_path / "j.stl")
    a, b = mc.load_mesh(src), mc.load_mesh(tmp_path / "j.stl")
    assert mc.sequence_hash(a.V, a.F, "float32") == mc.sequence_hash(b.V, b.F, "float32")


def test_volume_drops_by_exactly_the_holes(tmp_path):
    src, side = split_dowels(tmp_path, box())
    vol = sum(mc.volume_area(V, F)[0] for _, V, F in mc.load_parts(tmp_path / "p")[1])
    assert vol == pytest.approx(40 * 30 * 50 - side["dowels"]["volume_removed"], rel=1e-5)


def test_hole_too_close_to_the_skin_is_left_out_and_reported(tmp_path):
    thin = box(40, 30, 50)
    src, side = split_dowels(tmp_path, thin, n=1, extra={"dowel_depth": 40.0})   # tiefer als das Teil hoch ist
    assert side["dowels"]["holes"] == []
    assert any("weggelassen" in w for w in side["warnings"])


def test_no_room_reports_how_many_fit(tmp_path):
    src, side = split_dowels(tmp_path, box(12, 12, 50), n=5)
    assert 1 <= len(side["dowels"]["holes"]) < 5
    assert any("kein Platz" in w for w in side["warnings"])


def test_output_says_per_side_and_total(tmp_path, capsys):
    src = write(tmp_path, box())
    mc.main(["split", str(src), str(tmp_path / "p"), "--plane", "z=25", "--dowels", "2"])
    out = capsys.readouterr().out
    assert "je Seite" in out and "gesamt" in out


def test_without_dowels_output_is_unchanged(tmp_path):
    src = write(tmp_path, box())
    mc.split(src, tmp_path / "a", plane=["z=25"], format="stl")
    side = json.loads((tmp_path / "a" / mc.SIDECAR).read_text(encoding="utf-8"))
    assert "dowels" not in side


def test_dowels_need_exactly_one_plane(tmp_path):
    src = write(tmp_path, box())
    with pytest.raises(mc.MeshcutError, match="genau eine Schnittebene"):
        mc.split(src, tmp_path / "p", plane=["z=25", "x=20"], format="stl", dowels=1)


def test_polylabel_matches_known_answers():
    sq = [[0, 0], [10, 0], [10, 10], [0, 10]]
    x, y, d = mc.polylabel([sq], 1e-6)
    assert (x, y) == pytest.approx((5, 5), abs=1e-5) and d == pytest.approx(5, abs=1e-5)
    hole = [[4, 4], [4, 6], [6, 6], [6, 4]]                                            # Loch in der Mitte: der Punkt weicht aus
    x, y, d = mc.polylabel([sq, hole], 1e-6)
    assert d < 5 and min(abs(x - 5), abs(y - 5)) >= 0 and (abs(x - 5) > 1 or abs(y - 5) > 1)


def test_testpiece_writes_holes_with_each_clearance(tmp_path, capsys):
    mc.main(["testpiece", "--out", str(tmp_path / "t"), "--clearances", "0.1,0.15,0.2"])
    out = capsys.readouterr().out
    piece = mc.load_mesh(tmp_path / "t" / "testpiece.stl")
    assert mc.edge_report(piece.F, len(piece.V))["watertight"]
    assert (tmp_path / "t" / "pin.stl").is_file()
    for c in ("0.1", "0.15", "0.2"):
        assert c in out
    assert "je Seite" in out


def _hole_in_part(V, h):
    """Gemessene Lochtiefe und Lochradius eines Teils um die Achse des Lochs (Ringpunkte am Boden des Lochs)."""
    c, ax = np.array(h["center"]), np.array(h["axis"])
    rel = V - c
    along = rel @ ax
    radial = np.linalg.norm(rel - along[:, None] * ax, axis=1)
    ring = np.abs(radial - h["radius"]) < 1e-4
    return np.abs(along[ring]).max(), radial[ring].mean(), ring.sum()


@pytest.mark.parametrize("clearance,depth_clearance", [(0.3, 0.5), (0.0, 0.0), (0.12, 0.7)])
def test_set_clearances_reach_both_halves(tmp_path, clearance, depth_clearance):
    # Fehlerberichte Orca-Slicer #14299 (Spiel in der Tiefe ignoriert) und #16883 (Loecher 0,05 mm flacher als eingestellt),
    # PrusaSlicer #15072 (Spiel nicht gleich auf beide Haelften verteilt): jedes Teil bekommt das volle eingestellte Spiel, radial und in der Tiefe.
    src, side = split_dowels(tmp_path, box(), n=2, extra={"clearance": clearance, "depth_clearance": depth_clearance})
    dw = side["dowels"]
    assert len(dw["holes"]) == 2
    parts = mc.load_parts(tmp_path / "p")[1]
    assert len(parts) == 2
    for h in dw["holes"]:
        for _, V, F in parts:
            depth, radius, n = _hole_in_part(V, h)
            assert n >= 2 * mc.DOWEL_SEGMENTS
            assert depth == pytest.approx(mc.DOWEL_DEPTH + depth_clearance, abs=2e-4)
            assert radius == pytest.approx(mc.DOWEL_D / 2 + clearance, abs=2e-4)


def test_holes_sit_at_the_same_place_in_both_halves_on_an_off_centre_shape(tmp_path):
    # PrusaSlicer #10056: Loecher in den beiden Haelften an verschiedenen Stellen. Unsymmetrischer Querschnitt (Keil), damit ein
    # Spiegel- oder Vorzeichenfehler auffaellt: in beiden Teilen muss das Loch dieselbe Achse haben (Ringpunkte am Deckel deckungsgleich).
    m = box(60, 30, 50)
    V = m.V.copy()
    V[:, 1] *= 0.3 + 0.7 * V[:, 0] / 60.0                                   # Querschnitt wird ein Trapez, schmal bei x=0
    src, side = split_dowels(tmp_path, mc.Mesh(V, m.F), n=2)
    parts = mc.load_parts(tmp_path / "p")[1]
    for h in side["dowels"]["holes"]:
        c, ax = np.array(h["center"]), np.array(h["axis"])
        rims = []
        for _, Vp, F in parts:
            rel = Vp - c
            along = rel @ ax
            radial = np.linalg.norm(rel - along[:, None] * ax, axis=1)
            rim = Vp[(np.abs(radial - h["radius"]) < 1e-4) & (np.abs(along) < 1e-4)]
            assert len(rim) == mc.DOWEL_SEGMENTS
            rims.append(rim[np.lexsort(rim.T)])
        assert np.abs(rims[0] - rims[1]).max() < 1e-4


def test_defaults_are_the_documented_ones(capsys, tmp_path):
    # PrusaSlicer #9794: Voreinstellungen fuer das Spiel stimmen nicht mit der Anzeige ueberein. Hier: Hilfetext nennt genau die Werte, die gelten.
    with pytest.raises(SystemExit):
        mc.main(["split", "--help"])
    out = capsys.readouterr().out.replace("\n", " ")
    import re
    out = re.sub(r"\s+", " ", out)
    for label, v in (("radial in mm", mc.DOWEL_CLEARANCE), ("Tiefe je Loch in mm", mc.DOWEL_DEPTH_CLEARANCE),
                     ("Stift-Durchmesser in mm", mc.DOWEL_D), ("doppelt so lang", mc.DOWEL_DEPTH), ("Aussenhaut in mm", mc.DOWEL_WALL)):
        m = re.search(re.escape(label) + r"[^()]*\(Vorgabe ([0-9.]+)\)", out)
        assert m and float(m.group(1)) == v, label
