"""Schritt 4 KI-Niveau-Plan: segment --backend auto (getrennte Huellen -> components, sonst Modell-Befehl wenn gesetzt, sonst das eingebaute
geometrische Verfahren), Uebertragung einer Karte von einem fremden Netz mit Trefferquote, Rundlauf bitgleich fuer jedes Verfahren."""
import sys
from pathlib import Path

import numpy as np
import pytest

import kkmeshcut as mc
import kkmeshcut_ai as ai

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ai import figure, two_cubes, write  # noqa: E402


def voxel_mesh(cells):
    """Geschlossene Huelle aus Wuerfeln (Menge von (x, y, z)), Aussenflaechen als Dreiecke, Eckpunkte geteilt."""
    cells = set(cells)
    idx, V, F = {}, [], []

    def vid(p):
        if p not in idx:
            idx[p] = len(V)
            V.append(p)
        return idx[p]
    for (x, y, z) in cells:
        for ax in range(3):
            for s in (0, 1):
                nb = [x, y, z]
                nb[ax] += 1 if s else -1
                if tuple(nb) in cells:
                    continue
                u, v = (ax + 1) % 3, (ax + 2) % 3
                q = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = [x, y, z]
                    p[ax] += s
                    p[u] += a
                    p[v] += b
                    q.append(vid(tuple(float(c) for c in p)))
                if not s:
                    q = q[::-1]
                F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return mc.Mesh(np.array(V, float), np.array(F, np.int64), "voxel")


def tower():
    """Ein Koerper (eine Huelle): Sockel 4x4x1, darauf ein Turm 2x2x3 - Innenknick von 90 Grad am Fuss des Turms."""
    base = {(x, y, 0) for x in range(4) for y in range(4)}
    top = {(x, y, z) for x in (1, 2) for y in (1, 2) for z in (1, 2, 3)}
    return voxel_mesh(base | top)


def test_tower_is_one_watertight_shell():
    m = tower()
    assert mc.edge_report(m.F, len(m.V))["watertight"]
    assert int(ai.shell_labels(m).max()) == 0


def test_auto_takes_components_for_separate_shells(tmp_path):
    src = write(tmp_path / "z.obj", two_cubes())
    side = ai.segment_file(src, tmp_path / "o", backend="auto", fmt="obj")
    assert side["verfahren"] == "components" and [p["faces"] for p in side["parts"]] == [12, 12]


def test_auto_takes_the_geometric_method_for_one_shell_and_finds_the_tower(tmp_path, monkeypatch):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    m = tower()
    src = write(tmp_path / "t.obj", m)
    side = ai.segment_file(src, tmp_path / "o", backend="auto", fmt="obj")
    assert side["verfahren"] == "geometric" and len(side["parts"]) == 2
    lab = mc.read_label_file(tmp_path / "o" / side["labels"]) if side.get("labels") else None
    parts = mc.load_parts(tmp_path / "o")[1]
    zs = sorted(float(V[np.unique(F)][:, 2].min()) for _, V, F in parts)
    assert zs == [0.0, 1.0]                                                        # Sockel ab z=0, Turm ab z=1
    assert lab is None or len(lab) == len(m.F)


def test_auto_prefers_a_model_command_when_one_is_set(tmp_path, monkeypatch):
    script = tmp_path / "half.py"
    script.write_text("import sys, numpy as np\nn = sum(1 for l in open(sys.argv[1]) if l.startswith('f '))\nnp.save(sys.argv[2], (np.arange(n) * 2) // n)\n")
    monkeypatch.setenv("MESHCUT_SEGMENTER_CMD", '"%s" "%s" {input} {output}' % (sys.executable, script))
    src = write(tmp_path / "t.obj", tower())
    side = ai.segment_file(src, tmp_path / "o", backend="auto", fmt="obj")
    assert side["verfahren"] == "command"


def test_cli_names_what_ran(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    src = write(tmp_path / "t.obj", tower())
    mc.main(["segment", str(src), str(tmp_path / "o"), "--backend", "auto", "--format", "obj"])
    out = capsys.readouterr().out
    assert "Verfahren geometric, gewaehlt von auto" in out


@pytest.mark.parametrize("backend,make", [("components", two_cubes), ("kmeans", figure), ("geometric", tower), ("auto", tower), ("auto", two_cubes)])
def test_segment_split_join_is_bit_identical_for_every_backend(tmp_path, backend, make, monkeypatch):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    src = write(tmp_path / "in.obj", make())
    mc.segment(src, tmp_path / "o", backend=backend, format="obj")
    assert mc.verify(tmp_path / "o", source=src)["ok"]
    j = tmp_path / "j.obj"
    mc.join([tmp_path / "o"], j)
    a, b = mc.load_mesh(src), mc.load_mesh(j)
    assert mc.sequence_hash(a.V, a.F) == mc.sequence_hash(b.V, b.F)


def test_geometric_with_a_part_count_and_without_any_fold():
    m = tower()
    assert len(np.unique(ai.GeometricSegmenter().labels(m, 2))) == 2
    with pytest.raises(mc.MeshcutError, match="keine Teilgrenze"):
        ai.GeometricSegmenter().labels(voxel_mesh({(0, 0, 0), (1, 0, 0)}))       # Quader: nur Aussenknicke


@pytest.mark.parametrize("lab,match", [(np.zeros(5, np.int64), "Werte"), (np.array([-1] * 24), "negativ|ab 0|Nummer"), (np.full(24, 0.5), "ganze")])
def test_validate_labels_refuses_bad_maps(lab, match):
    with pytest.raises(mc.MeshcutError, match=match):
        ai.validate_labels(lab, 24)


# ----------------------------------------------------------------------------- Karte von einem fremden Netz
REMESH = r'''
import sys, numpy as np
inp, out, outm, shift = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
V, F = [], []
for l in open(inp):
    if l.startswith('v '):
        V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('f '):
        F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:4]])
V, F = np.array(V) + shift, np.array(F)[::-1]                   # anders sortiert und (bei shift) verschoben: ein "neues" Netz
with open(outm, 'w') as fh:
    fh.write(''.join('v %r %r %r\n' % tuple(float(x) for x in p) for p in V) + ''.join('f %d %d %d\n' % tuple(t + 1) for t in F))
c = V[F].mean(axis=1)
np.save(out, (c[:, 2] > np.median(c[:, 2])).astype(np.int64))
'''


@pytest.mark.parametrize("shift,ok", [(0.0, True), (5.0, False)])
def test_a_map_on_a_changed_mesh_is_carried_over_with_its_hit_rate_or_refused(tmp_path, monkeypatch, shift, ok):
    script = tmp_path / "remesh.py"
    script.write_text(REMESH)
    monkeypatch.setenv("MESHCUT_SEGMENTER_CMD", '"%s" "%s" {input} {output} {output_mesh} %r' % (sys.executable, script, shift))
    src = write(tmp_path / "t.obj", tower())
    if ok:
        side = ai.segment_file(src, tmp_path / "o", backend="command", fmt="obj")
        assert side["trefferquote"] == pytest.approx(1.0)
        assert mc.verify(tmp_path / "o", source=src)["ok"]
    else:
        with pytest.raises(mc.MeshcutError, match="anderes Netz"):
            mc.segment(src, tmp_path / "o", backend="command", format="obj")


@pytest.mark.parametrize("make,want", [
    (figure, "ec597a72b403c8d0315361fef0e6183a2cccd59dfaa7216939d697ccaa26b30f"),
    (two_cubes, "ec8f7f144f82c1df7543a1a5d41bbcf5973b5254b9f440e288871241715e3517"),
    (tower, "a10e8681e2b7b54973187f34737404fc961c3bcc31349d505ace9fbbe385f653")])
def test_kmeans_labels_are_the_same_as_in_0_3_1(make, want):
    """Bestandsschutz: --backend kmeans (Vorgabe bis 0.3.1) liefert bitgleich dieselbe Karte (Werte mit dem Code von 0.3.1 erzeugt)."""
    import hashlib
    lab, _ = ai.segment_mesh(make(), backend="kmeans")
    assert hashlib.sha256(np.asarray(lab, np.int64).tobytes()).hexdigest() == want


def mound(angle):
    """Platte 6x6x1 mit einem Stumpf darauf (Fuss 4x4, Deckel 2x2), dessen Waende um ANGLE Grad ansteigen: Innenknick von ANGLE Grad rund um den Fuss."""
    m = voxel_mesh({(x, y, 0) for x in range(6) for y in range(6)} | {(x, y, 1) for x in range(1, 5) for y in range(1, 5)})
    V = m.V.copy()
    top = V[:, 2] > 1.5
    V[top, 0] = 3.0 + (V[top, 0] - 3.0) * 0.5
    V[top, 1] = 3.0 + (V[top, 1] - 3.0) * 0.5
    V[top, 2] = 1.0 + np.tan(np.radians(angle))                                   # Lauf 1, Hoehe tan(ANGLE)
    return mc.Mesh(V, m.F, "huegel")


@pytest.mark.parametrize("angle", [35.0, 50.0])
def test_geometric_splits_at_an_inner_crease_above_the_limit(angle):
    m = mound(angle)
    assert mc.edge_report(m.F, len(m.V))["watertight"] and int(ai.shell_labels(m).max()) == 0
    lab, _ = ai.segment_mesh(m, backend="geometric", parts=2)
    z = m.V[m.F].mean(axis=1)[:, 2]
    assert len(set(lab[z > 1.01].tolist())) == 1 and lab[z > 1.01][0] not in set(lab[z < 0.5].tolist())   # Stumpf fuer sich, Platte fuer sich


def test_geometric_finds_no_part_boundary_below_the_limit():
    with pytest.raises(mc.MeshcutError, match="keine Teilgrenze"):
        ai.segment_mesh(mound(15.0), backend="geometric", parts=2)


def test_library_defaults_are_auto(tmp_path, monkeypatch):
    # die Vorgabe gilt auch ohne CLI: segment_file und segment_mesh ohne backend waehlen wie --backend auto
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    src = write(tmp_path / "c.obj", two_cubes())
    assert ai.segment_file(src, tmp_path / "o", fmt="obj")["verfahren"] == "components"
    info = {}
    ai.segment_mesh(tower(), info=info)
    assert info["verfahren"] == "geometric"


# ----------------------------------------------------------------------------- Ueberarbeitung S (nach Spock): auto geht nie leer aus
# Blinder Lauf 45388a9: 12 von 100 verschmolzenen Netzen bekamen von auto nichts (geometric fand keinen Innenknick), wo 0.3.1 mit kmeans
# Teile lieferte. auto faellt jetzt auf kmeans zurueck und sagt das; Etiketten dann bitgleich zu --backend kmeans.
def _box():
    return voxel_mesh({(0, 0, 0), (1, 0, 0)})                                     # Quader: nur Aussenknicke, geometric findet nichts


@pytest.mark.parametrize("parts", [None, 2, 3])
def test_auto_falls_back_to_kmeans_where_geometric_finds_nothing_and_says_so(monkeypatch, parts):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    m = _box()
    info = {}
    lab, _ = ai.segment_mesh(m, parts=parts, info=info)
    ref, _ = ai.segment_mesh(m, backend="kmeans", parts=parts)
    assert info["verfahren"] == "kmeans" and "Rueckfall auf kmeans" in info["hinweis"] and "keine Teilgrenze" in info["hinweis"]
    assert np.array_equal(lab, ref)


def test_auto_falls_back_when_geometric_finds_too_few_parts(monkeypatch):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    info = {}
    lab, _ = ai.segment_mesh(tower(), parts=4, info=info)
    assert info["verfahren"] == "kmeans" and "nur 2 Teile gefunden" in info["hinweis"] and len(np.unique(lab)) == 4


def test_auto_without_fallback_has_no_notice(monkeypatch):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    info = {}
    ai.segment_mesh(tower(), info=info)
    assert info["verfahren"] == "geometric" and "hinweis" not in info


def test_a_failing_model_command_is_reported_not_covered_by_the_fallback(tmp_path, monkeypatch):
    script = tmp_path / "bad.py"
    script.write_text("import sys\nsys.exit(3)\n")
    monkeypatch.setenv("MESHCUT_SEGMENTER_CMD", '"%s" "%s" {input} {output}' % (sys.executable, script))
    with pytest.raises(mc.MeshcutError):
        ai.segment_mesh(_box())


def test_cli_says_when_auto_fell_back(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("MESHCUT_SEGMENTER_CMD", raising=False)
    src = write(tmp_path / "b.obj", _box())
    mc.main(["segment", str(src), str(tmp_path / "o"), "--format", "obj"])
    out = capsys.readouterr().out
    assert "Verfahren kmeans, gewaehlt von auto" in out and "Hinweis: Rueckfall auf kmeans" in out
    j = tmp_path / "j.obj"
    mc.join([tmp_path / "o"], j)
    a, b = mc.load_mesh(src), mc.load_mesh(j)
    assert mc.sequence_hash(a.V, a.F) == mc.sequence_hash(b.V, b.F)
