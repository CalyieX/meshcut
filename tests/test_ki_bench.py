"""Pruefstand bench/ki (Plan Schritt 0): die Kontrollen muessen trennen, ein boeser Gegner muss schlecht abschneiden, eine Aenderung
ausserhalb des Lochs muss auffallen (wie bei pymeshfix), sonst ist die Messung wertlos."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KI = Path(__file__).resolve().parent.parent / "bench" / "ki"
sys.path.insert(0, str(KI))
import metrics  # noqa: E402
import shapes  # noqa: E402

import kkmeshcut_ai as ai  # noqa: E402


def two_parts():
    a = shapes.cube(sub=2)
    b = shapes.sphere(n=16, m=10, c=(0.5, 0.5, 1.4))
    V = np.vstack([a.V, b.V])
    F = np.vstack([a.F, b.F + len(a.V)])
    ref = np.r_[np.zeros(len(a.F), int), np.ones(len(b.F), int)]
    return V, F, ref


def test_reference_is_perfect_and_all_one_is_clearly_worse():
    V, F, ref = two_parts()
    w = metrics.face_areas(V, F)
    r = metrics.seg_scores(ref, ref, w)
    one = metrics.seg_scores(ref, np.zeros(len(F), int), w)
    each = metrics.seg_scores(ref, np.arange(len(F)), w)
    assert r["miou"] == pytest.approx(1.0) and r["rand_fehler"] == pytest.approx(0.0, abs=1e-12)
    assert one["miou"] < 0.8 and each["miou"] < 0.1
    assert one["rand_fehler"] > 0.3


def test_label_ids_do_not_matter_but_shuffled_triangles_do():
    V, F, ref = two_parts()
    w = metrics.face_areas(V, F)
    assert metrics.seg_scores(ref, 7 - ref, w)["miou"] == pytest.approx(1.0)                       # klassenagnostisch
    bad = np.random.default_rng(1).permutation(ref)
    assert metrics.seg_scores(ref, bad, w)["miou"] < 0.7                                          # boeser Gegner faellt durch


def test_components_solve_separate_shells():
    V, F, ref = two_parts()
    import kkmeshcut as mc
    lab = ai.shell_labels(mc.Mesh(V, F))
    assert metrics.seg_scores(ref, lab, metrics.face_areas(V, F))["miou"] == pytest.approx(1.0)


def test_outside_change_is_detected():
    m = shapes.sphere(n=24, m=16)
    V, F = m.V.copy(), m.F
    rest = list(range(10, len(F)))
    assert metrics.outside_unchanged(V, F, rest, V, F[rest]) == (1.0, 0)
    V2 = V.copy()
    V2[F[200][0]] += 1e-12                                                                        # ein Punkt minimal verschoben
    frac, miss = metrics.outside_unchanged(V, F, rest, V2, F)
    assert miss > 0 and frac < 1.0
    F3 = F.copy()
    F3[200] = F3[200][::-1]                                                                       # Umlaufrichtung umgedreht
    assert metrics.outside_unchanged(V, F, rest, V, F3)[1] == 1


def test_self_intersection_and_no_false_alarm():
    m = shapes.sphere(n=12, m=8)
    assert metrics.self_intersections(m.V, m.F, range(len(m.F))) == 0
    V = np.vstack([m.V, [[-2, 0, 0], [2, 0.1, 0], [0, 0.1, 2]]])
    F = np.vstack([m.F, [[len(m.V), len(m.V) + 1, len(m.V) + 2]]])
    assert metrics.self_intersections(V, F, [len(F) - 1]) > 0


def test_coplanar_neighbours_that_do_not_touch_are_no_intersection():
    """Regression (13.12.2026): zwei Streifen derselben Zylinderfacette von thingi_101330, 1 mm auseinander - mit 13 Achsen ein falscher Schnitt."""
    p = np.array([[16.53396987915039, 8.362323760986328, 30.5], [16.021469116210938, 9.25, 24.375], [16.021469116210938, 9.25, 30.5]])
    q = np.array([[16.53396987915039, 8.362323760986328, 24.375], [16.53396987915039, 8.362323760986328, 18.25], [16.021469116210938, 9.25, 18.25]])
    assert not metrics._tri_tri(p, q)
    assert not metrics._tri_tri_batch(p[None], q[None])[0]
    q2 = p + np.array([0.0, 0.0, 1.0])                                                            # dasselbe Dreieck 1 mm verschoben: ueberlappt in der Ebene
    assert metrics._tri_tri(p, q2) and metrics._tri_tri_batch(p[None], q2[None])[0]


def test_fast_measures_equal_the_plain_ones():
    rng = np.random.default_rng(5)
    m = shapes.sphere(n=24, m=16)
    V = m.V.copy()
    V[m.F[:30].ravel()] += rng.normal(size=(90, 3)) * 0.3                                         # Beulen, die andere Dreiecke durchstossen
    focus = list(range(40))
    assert metrics.self_intersections_fast(V, m.F, focus) == metrics.self_intersections(V, m.F, focus, budget_s=1e9) > 0
    import kkmeshcut as mc
    pts = rng.normal(size=(200, 3))
    assert np.array_equal(metrics.dist_to_mesh_near(pts, m.V, m.F), mc.dist_to_mesh(pts, m.V, m.F))
    P = rng.normal(size=(500, 3, 3))
    Q = rng.normal(size=(500, 3, 3)) * 0.7
    Q[:50, :, 2] = P[:50, :, 2] = 0.0                                                             # auch Paare in derselben Ebene
    assert np.array_equal(metrics._tri_tri_batch(P, Q), np.array([metrics._tri_tri(a, b) for a, b in zip(P, Q)]))


def test_detail_angle_smooth_sphere_low_wavy_high():
    m = shapes.sphere(n=64, m=40)
    patch = set(range(500, 540))
    smooth = metrics.detail_angle(m.V, m.F, metrics.band_triangles(m.F, patch))
    g = np.linspace(0, 1, 41)
    X, Y = np.meshgrid(g, g)
    Z = 0.03 * np.sin(40 * X) * np.cos(40 * Y)
    V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    F = []
    for i in range(40):
        for j in range(40):
            a = i * 41 + j
            F += [[a, a + 1, a + 42], [a, a + 42, a + 41]]
    F = np.array(F)
    mid = [k for k, t in enumerate(F) if (np.abs(V[t][:, :2].mean(axis=0) - 0.5) < 0.08).all()]
    wavy = metrics.detail_angle(V, F, metrics.band_triangles(F, set(mid)))
    assert smooth < 3.0 < metrics.DETAIL_GRENZE < wavy


def test_statistics():
    assert metrics.mcnemar_exact(0, 0) == 1.0
    assert metrics.mcnemar_exact(10, 0) < 0.01
    mu, lo, hi = metrics.paired_bootstrap([[1], [1], [1]])
    assert mu == lo == hi == 1.0
    lo, hi = metrics.wilson(50, 100)
    assert 0.39 < lo < 0.5 < hi < 0.61


VENV = Path.home() / "meshcut-ki-niveau-runs" / "venv-gegner" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


@pytest.mark.skipif(not VENV.exists(), reason="Gegner-Umgebung (venv-gegner) nicht installiert")
def test_real_pymeshfix_changes_outside_and_bench_sees_it(tmp_path):
    import run_fill
    m = shapes.sphere(n=32, m=20)
    t = shapes.cube(a=0.1, lo=(3, 3, 3))                 # kleine lose Huelle: pymeshfix entfernt sie (Vorgabe), also eine Aenderung ausserhalb
    V, F = np.vstack([m.V, t.V]), np.vstack([m.F, t.F + len(m.V)])
    patch = set(range(300, 330))
    rest = np.array([i for i in range(len(F)) if i not in patch])
    run_fill._off(tmp_path / "in.off", V, F[rest])
    subprocess.run([str(VENV), str(KI / "gegner_fill.py"), "pymeshfix", str(tmp_path / "in.off"), str(tmp_path / "o.off")], check=True,
                   capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    V1, F1 = run_fill._read_off(tmp_path / "o.off")
    diag = float(np.linalg.norm(V.max(axis=0) - V.min(axis=0)))
    r = run_fill.measure(V, F, patch, V1, F1, diag)
    assert r["rest_fehlend"] > 0                         # pymeshfix ordnet/aendert das Netz ausserhalb des Lochs: der Pruefstand muss es melden
