"""Schritt 3 KI-Niveau-Plan, zweiter Adapter: pmp-Fueller (Zweig fueller-pmp, Verfahren aus pmp-library, MIT) hinter --filler pmp.
Die Einheitstests stammen aus dem Zweig fueller-pmp (tests/test_verdict.py, Commit cf3eb4d), Namen angepasst (_refine -> _pmp_refine,
_Patch -> _PmpPatch); dazu die Vorpruefungen nach pmp-library #225 (entartete Randdreiecke) und #27 (Randlaenge)."""
import sys
from pathlib import Path

import numpy as np
import pytest

import kkmeshcut as mc
import kkmeshcut_edit as ed

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_verdict import write_case  # noqa: E402


def rep(**kw):
    base = dict(offene_kanten_vorher=0, offene_kanten_nachher=0, loecher_geschlossen=1, knick=None)
    base.update(kw)
    return base


def _wavy_rim(m=14):
    ang = np.linspace(0, 2 * np.pi, m, endpoint=False)
    P = np.stack([np.cos(ang), np.sin(ang), 0.2 * np.cos(2 * ang)], axis=1)   # leicht gewellter Kreis
    return P, np.tile([0.0, 0, 1.0], (m, 1))


def _sphere_fill_radius(tmp_path, flipped):
    p = write_case(tmp_path, "sphere", "c", name="f%d.obj" % flipped)
    out_path = tmp_path / ("o%d.obj" % flipped)
    mc.remove(p, name="bump", out=out_path, filler="pmp")
    out = ed.read_scene(out_path)
    T, _ = out.triangles()
    used = np.unique(T)
    return out.V[used]


def _sphere_deviation(P):
    A = np.hstack([2 * P, np.ones((len(P), 1))])
    sol, *_ = np.linalg.lstsq(A, (P ** 2).sum(axis=1), rcond=None)
    c = sol[:3]
    R = float(np.sqrt(sol[3] + c @ c))
    return float(np.abs(np.linalg.norm(P - c, axis=1) - R).max() / R)


def test_min_angle_triangulation_avoids_a_chord_that_already_exists_in_the_mesh():
    P = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    opp = np.tile([0.0, 0, 1.0], (4, 1))
    assert sorted(ed._min_angle_triangulation(P, opp)) in ([(0, 1, 2), (0, 2, 3)], [(0, 1, 3), (1, 2, 3)])
    bad = np.zeros((4, 4), dtype=bool)
    bad[0, 2] = True
    assert sorted(ed._min_angle_triangulation(P, opp, bad)) == [(0, 1, 3), (1, 2, 3)]
    bad[1, 3] = True
    assert ed._min_angle_triangulation(P, opp, bad) is None                      # beide Diagonalen verboten: keine Fuellung


@pytest.mark.parametrize("raised,want", [(2, [(0, 1, 3), (1, 2, 3)]), (1, [(0, 1, 2), (0, 2, 3)])])
def test_min_angle_triangulation_follows_the_fold_of_the_neighbours(raised, want):
    """Quadrat mit einer angehobenen Ecke, Nachbarn liegen in den Ebenen der Zieldreiecke: die Fuellung knickt ueber die passende Diagonale."""
    P = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    P[raised, 2] = 0.3
    opp = np.zeros((4, 3))
    for e in range(4):
        t = next(t for t in want if e in t and (e + 1) % 4 in t)
        nn = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])
        opp[e] = nn / np.linalg.norm(nn)
    assert sorted(ed._min_angle_triangulation(P, opp)) == want


def test_refine_keeps_the_rim_edges_and_makes_a_closed_disc():
    P, opp = _wavy_rim()
    m = len(P)
    X, T = ed._pmp_refine(P, ed._min_angle_triangulation(P, opp))
    assert np.allclose(X[:m], P) and len(X) > m and len(T) > m - 2          # Randpunkte unveraendert, Innenpunkte dazu
    assert set(np.array(T).ravel()) == set(range(len(X)))                     # keine verwaisten Punkte
    cnt, directed = {}, set()
    for a, b, c in T:
        for u, v in ((a, b), (b, c), (c, a)):
            cnt[(min(u, v), max(u, v))] = cnt.get((min(u, v), max(u, v)), 0) + 1
            assert (u, v) not in directed                                     # gleicher Umlaufsinn
            directed.add((u, v))
    rim = {(min(k, (k + 1) % m), max(k, (k + 1) % m)) for k in range(m)}
    assert all(cnt[e] == 1 for e in rim)                                      # jede Randkante genau einmal: die Nachbarflaechen bleiben dicht
    assert all(v == 2 for e, v in cnt.items() if e not in rim)                # alle inneren Kanten genau zweimal: eine Scheibe ohne Loch
    mean = np.mean(np.linalg.norm(P - np.roll(P, -1, axis=0), axis=1))
    inner = [np.linalg.norm(X[u] - X[v]) for u, v in cnt if u >= m and v >= m]
    assert inner and 0.6 * mean < np.mean(inner) < 1.5 * mean                 # Innenkanten angeglichen an die Randkante


def test_refine_never_creates_an_edge_that_exists_outside():
    P, opp = _wavy_rim()
    m = len(P)
    existing = {(i, k) for i in range(m) for k in range(i + 2, m) if not (i == 0 and k == m - 1)}
    tris = ed._min_angle_triangulation(P, opp)
    start = {tuple(sorted((a, b))) for t in tris for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    X, T = ed._pmp_refine(P, tris, existing)
    now = {tuple(sorted((a, b))) for t in T for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if a < m and b < m}
    assert now <= start                                                        # nur Randkanten und die Sehnen, die schon da waren


def test_minimize_curvature_pulls_a_displaced_point_back_into_the_plane():
    g = 5
    P = np.array([[x, y, 0.0] for y in range(g) for x in range(g)], float)
    T = []
    for y in range(g - 1):
        for x in range(g - 1):
            a = y * g + x
            T += [(a, a + 1, a + g + 1), (a, a + g + 1, a + g)]
    mid = 2 * g + 2
    Q = P.copy()
    Q[mid] += [0.0, 0.0, 0.7]
    out = ed._minimize_curvature(Q, T, [mid])
    assert abs(out[mid, 2]) < 1e-9 and np.allclose(np.delete(out, mid, 0), np.delete(Q, mid, 0))


def test_sane_rejects_points_that_run_away_from_the_rim():
    P, _ = _wavy_rim()
    assert ed._sane(np.array([[0.0, 0, 0.5]]), P, 2.0)
    assert not ed._sane(np.array([[0.0, 0, 3.0]]), P, 2.0) and not ed._sane(np.array([[-3.0, 0, 0]]), P, 2.0)


def test_smoothing_follows_the_sphere_far_better_than_the_unsmoothed_fill(tmp_path, monkeypatch):
    smooth = _sphere_fill_radius(tmp_path, 0)
    assert _sphere_deviation(smooth) < 0.002                                   # glatt an Rand und Nachbarring angeschlossen: Kugel bis auf 0,2 %
    monkeypatch.setattr(ed, "_minimize_curvature", lambda *a: None)            # ohne Glaettung bleibt die angeglichene, aber flachere Fuellung
    raw = _sphere_fill_radius(tmp_path, 1)
    assert _sphere_deviation(raw) > 2 * _sphere_deviation(smooth)


def test_normal_spread_measures_only_the_part_across_the_surface():
    P = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0.5, 0.5, 0]], float)
    T = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    Q = P.copy()
    Q[4] += [0.2, 0.0, 0.3]                                                    # 0,2 in der Flaeche, 0,3 quer dazu
    assert ed._normal_spread(P, Q, T, [4]) == pytest.approx(0.3)


@pytest.mark.parametrize("spread,level", [(0.019, "ok"), (0.021, "unsicher")])
def test_two_estimates_far_apart_make_the_verdict_unsure(spread, level):
    assert ed._verdict(ed.Scene(), rep(spanne=spread), "obj")[0] == level


def test_the_spread_of_the_real_fill_reaches_the_report(tmp_path, monkeypatch):
    seen = {}
    real = ed._verdict
    monkeypatch.setattr(ed, "_verdict", lambda sc, r, f: (seen.update(r), real(sc, r, f))[1])
    mc.remove(write_case(tmp_path, "sphere", "c"), name="bump", out=tmp_path / "o.obj", filler="pmp")
    assert 0.001 < seen["spanne"] < 0.3


def test_refine_never_turns_a_triangle_over_on_a_notched_rim():
    """Befund teapot 6 %: Kantentausch erzeugte ein zurueckgeklapptes Dreieck an zwei Randkanten."""
    ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    r = np.where(np.arange(24) % 6 == 0, 0.45, 1.0)                            # tiefe Kerben: einspringender Rand
    P = np.stack([r * np.cos(ang), r * np.sin(ang), np.zeros(24)], axis=1)
    X, T = ed._pmp_refine(P, ed._min_angle_triangulation(P, np.tile([0.0, 0, 1.0], (24, 1))))
    assert all(float(np.cross(X[b] - X[a], X[c] - X[a])[2]) > 0 for a, b, c in T)


def test_a_flip_or_collapse_never_creates_an_edge_that_exists_outside():
    P = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    tris = [(0, 1, 2), (0, 2, 3)]
    assert ed._PmpPatch(P, tris, set(), [0] * 4, 10).flip_ok(0, 2) is not None
    assert ed._PmpPatch(P, tris, {(1, 3)}, [0] * 4, 10).flip_ok(0, 2) is None   # die neue Kante 1-3 gibt es draussen schon
    assert ed._PmpPatch(P, tris, set(), [0] * 4, 10).flip_ok(0, 1) is None      # Randkante: nur ein Dreieck, nie getauscht


def test_min_angle_comes_before_area():
    """Fuenfeck, bei dem die flaechenkleinste Zerlegung staerker knickt: wie im Original zaehlt zuerst der Knick."""
    P = np.array([[1.0, 0.0, -0.1], [0.3, 1.0, 0.0], [-0.8, 0.6, 0.1], [-0.8, -0.6, 0.5], [0.3, -1.0, -0.1]])
    assert sorted(ed._min_angle_triangulation(P, np.tile([0.0, 0, 1.0], (5, 1)))) == [(0, 1, 3), (0, 3, 4), (1, 2, 3)]


# ----------------------------------------------------------------------------- Adapter im Baukasten
def test_pmp_is_only_used_when_asked(tmp_path):
    p = write_case(tmp_path, "sphere", "c")
    mc.remove(p, name="bump", out=tmp_path / "a.obj")
    mc.remove(p, name="bump", out=tmp_path / "b.obj", filler="builtin")
    mc.remove(p, name="bump", out=tmp_path / "c.obj", filler="pmp")
    assert (tmp_path / "a.obj").read_bytes() == (tmp_path / "b.obj").read_bytes() != (tmp_path / "c.obj").read_bytes()


@pytest.mark.parametrize("filler", ["builtin", "pmp"])
@pytest.mark.parametrize("kind,form", [("sphere", "c"), ("sphere", "rect"), ("plate", "rect"), ("plate", "c")])
def test_every_filler_on_every_hole_type_closes_and_keeps_the_rest(tmp_path, filler, kind, form):
    p = write_case(tmp_path, kind, form)
    r = mc.remove(p, name="bump", out=tmp_path / "o.obj", filler=filler)
    out = ed.read_scene(tmp_path / "o.obj")
    src = ed.read_scene(p)
    assert sum(1 for v in ed.edge_counts(out, ed.position_ids(out)).values() if v != 2) == sum(1 for v in ed.edge_counts(src, ed.position_ids(src)).values() if v != 2)
    assert "die uebrigen" in r["text"] and "unveraendert" in r["text"]
    assert r["verdict"] in ("ok", "unsicher")


def test_degenerate_rim_triangle_is_not_faired_and_unsure(tmp_path, monkeypatch):
    """pmp-library #225: entartete Dreiecke am Rand verderben die Glaettung - nicht glaetten, 'unsicher' mit Grund."""
    monkeypatch.setattr(ed, "_degenerate_ring", lambda sc, faces: True)
    r = mc.remove(write_case(tmp_path, "sphere", "c"), name="bump", out=tmp_path / "o.obj", filler="pmp")
    assert r["verdict"] in ("unsicher", "nicht ok") and "entartete Dreiecke" in r["reason"]


def test_degenerate_ring_finds_a_sliver():
    sc = ed.Scene()
    sc.V = np.array([[0, 0, 0], [1, 0, 0], [0.5, 1e-5, 0], [0, 1, 0]], float)
    sc.faces = [ed.Face([(0, -1, -1), (1, -1, -1), (2, -1, -1)], "", "", "", ""), ed.Face([(0, -1, -1), (1, -1, -1), (3, -1, -1)], "", "", "", "")]
    assert ed._degenerate_ring(sc, [0]) and not ed._degenerate_ring(sc, [1])


def test_long_rim_falls_back_to_builtin_with_a_note(tmp_path, monkeypatch):
    """pmp-library #27: Rechenzeit O(m^3) - lange Raender rechnet der eingebaute Fueller, und die Ausgabe sagt es."""
    p = write_case(tmp_path, "sphere", "c")
    mc.remove(p, name="bump", out=tmp_path / "a.obj")
    monkeypatch.setattr(ed, "PMP_MAX_RIM", 3)
    r = mc.remove(p, name="bump", out=tmp_path / "b.obj", filler="pmp")
    assert "eingebauter Fueller" in r["text"]
    assert (tmp_path / "a.obj").read_bytes() == (tmp_path / "b.obj").read_bytes()


def test_smoothing_that_turns_a_triangle_over_is_thrown_away(tmp_path, monkeypatch):
    """Nach dem Glaetten darf kein Fuelldreieck umklappen; sonst bleibt die ungeglaettete Fuellung (wie beim eingebauten Fueller)."""
    p = write_case(tmp_path, "sphere", "c")
    monkeypatch.setattr(ed, "_minimize_curvature", lambda *a: None)                  # ohne Glaettung
    mc.remove(p, name="bump", out=tmp_path / "raw.obj", filler="pmp")
    monkeypatch.undo()
    orig = ed._minimize_curvature

    def folded(P, tris, free):                                                       # Glaettung, die den ersten freien Punkt durch die Flaeche drueckt
        out = orig(P, tris, free)
        if out is None:
            return None
        out = np.array(out, dtype=float)
        k = list(free)[0]
        rim = np.asarray(P)[:min(free)]
        c = rim.mean(axis=0)
        out[k] = c - (out[k] - c) * 0.5                                              # gespiegelt um die Randmitte: bleibt nah (_sane), klappt aber um
        return out
    monkeypatch.setattr(ed, "_minimize_curvature", folded)
    mc.remove(p, name="bump", out=tmp_path / "folded.obj", filler="pmp")
    assert (tmp_path / "folded.obj").read_bytes() == (tmp_path / "raw.obj").read_bytes()
