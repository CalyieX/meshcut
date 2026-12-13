"""Schritt 3 KI-Niveau-Plan: Fueller als Baukasten. Ein Fueller liefert nur Punkte und Dreiecke; meshcut prueft (Vertrag, umgeklappte
Dreiecke, Selbstschnitt) an genau einer Stelle (_stitch) und naeht ein. "Ein Modell darf nur liefern, meshcut prueft."
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

import kkmeshcut as mc
import kkmeshcut_edit as ed

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_verdict import write_case  # noqa: E402

# Fueller als eigenes Programm: liest den Rand und schneidet ihn in seiner Ausgleichsebene in Ohren (keine neuen Punkte).
# MODE waehlt einen Fehler, den meshcut finden muss; "spike" setzt einen Punkt weit durch das Modell (OFFSET x Randdurchmesser).
FAN = r'''
import json, sys
import numpy as np
inp, out, mode, offset = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
d = json.load(open(inp, encoding="utf-8"))
assert d["meshcut_filler"] == 1
P = np.array(d["rim"], float)
m = len(P)
c = P.mean(axis=0)
n = np.zeros(3)
for k in range(m):
    n += np.cross(P[k] - c, P[(k + 1) % m] - c)
n /= np.linalg.norm(n)
diam = float(np.linalg.norm(P.max(axis=0) - P.min(axis=0)))
u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
u /= np.linalg.norm(u)
v = np.cross(n, u)
Q = np.stack([(P - c) @ u, (P - c) @ v], axis=1)

def cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

idx = list(range(m))
tris = []
while len(idx) > 3:                            # Ohrenschnitt (Umlauf wie der Rand, darum gegen den Uhrzeigersinn in (u, v))
    for j in range(len(idx)):
        a, b, cc = idx[j - 1], idx[j], idx[(j + 1) % len(idx)]
        if cross2(Q[a], Q[b], Q[cc]) <= 0:
            continue
        if any(cross2(Q[a], Q[b], Q[x]) > 0 and cross2(Q[b], Q[cc], Q[x]) > 0 and cross2(Q[cc], Q[a], Q[x]) > 0 for x in idx if x not in (a, b, cc)):
            continue
        tris.append([a, b, cc])
        idx.pop(j)
        break
    else:
        sys.exit(5)
tris.append(idx[:])
pts = []
if mode == "spike":                            # erstes Ohr mit einem Punkt weit hinter der Flaeche in drei Dreiecke teilen
    a, b, cc = tris.pop(0)
    s_ = (P[a] + P[b] + P[cc]) / 3 - n * offset * diam
    pts = [s_.tolist()]
    tris += [[a, b, m], [b, cc, m], [cc, a, m]]
if mode == "cone":                             # Kegel nach innen: jedes Dreieck haengt am Rand und an einer Spitze OFFSET x Randdurchmesser unter der Mitte
    pts = [(c - n * offset * diam).tolist()]
    tris = [[k, (k + 1) % m, m] for k in range(m)]
if mode == "fold":                             # Faecher um einen Punkt ausserhalb des Rands: die Dreiecke auf der Rueckseite liegen falsch herum
    pts = [(c + (P[0] - c) * 2.5).tolist()]
    tris = [[k, (k + 1) % m, m] for k in range(m)]
if mode == "edge_missing":
    tris = tris[1:]
elif mode == "flipped":
    tris = [[b, a, cc] for a, b, cc in tris]
elif mode == "orphan":
    pts.append((c + 1).tolist())
elif mode == "bad_index":
    tris[0][2] = m + 5
elif mode == "garbage":
    open(out, "w").write("kein json")
    sys.exit(0)
elif mode == "crash":
    sys.exit(3)
open(out, "w", encoding="utf-8").write(json.dumps({"points": pts, "triangles": tris}))
open(out + ".called", "w").write("1")
'''


@pytest.fixture
def fan_cmd(tmp_path, monkeypatch):
    script = tmp_path / "fan_filler.py"
    script.write_text(FAN, encoding="utf-8")

    def use(mode="good", offset=0.0):
        monkeypatch.setenv("MESHCUT_FILLER_CMD", '"%s" "%s" {input} {output} %s %r' % (sys.executable, script, mode, offset))
    return use


def remove(tmp_path, filler=None, name="o.obj"):
    p = write_case(tmp_path, "sphere", "c")
    opts = {"name": "bump", "out": tmp_path / name}
    if filler:
        opts["filler"] = filler
    return mc.remove(p, **opts)


def test_builtin_is_the_default_and_bytes_match_the_explicit_choice(tmp_path):
    a = remove(tmp_path, name="a.obj")
    b = remove(tmp_path, filler="builtin", name="b.obj")
    assert (tmp_path / "a.obj").read_bytes() == (tmp_path / "b.obj").read_bytes()
    assert a["verdict"] == b["verdict"] and a["reason"] == b["reason"]


def test_command_filler_result_is_stitched_in(tmp_path, fan_cmd):
    fan_cmd("good")
    r = remove(tmp_path, filler="command")
    out = ed.read_scene(tmp_path / "o.obj")
    assert all(v == 2 for v in ed.edge_counts(out, ed.position_ids(out)).values())       # geschlossen
    assert r["verdict"] in ("ok", "unsicher")                                              # flacher Ohrenschnitt auf der Kugel: hoechstens unsicher
    assert "verworfen" not in r["text"] and "falsch herum" not in r["text"] and "schneidet" not in r["text"]
    assert (tmp_path / "o.obj").read_bytes() != (tmp_path / "builtin.obj").read_bytes() if (tmp_path / "builtin.obj").exists() else True
    assert "flach gefuellt" not in r["text"]                                               # die Fuellung kam vom Befehl, nicht vom Notweg


@pytest.mark.parametrize("mode,why", [("edge_missing", "Randkante"), ("flipped", "Randkante"), ("orphan", "Punkte ohne Dreieck"),
                                      ("bad_index", "nicht gibt")])
def test_broken_filler_output_is_rejected_with_the_reason(tmp_path, fan_cmd, mode, why):
    fan_cmd(mode)
    r = remove(tmp_path, filler="command")
    notes = r["text"]
    assert "Fueller command verworfen" in notes and why in notes
    out = ed.read_scene(tmp_path / "o.obj")
    assert all(v == 2 for v in ed.edge_counts(out, ed.position_ids(out)).values())       # meshcut faellt auf den eigenen Weg zurueck, nichts bleibt offen


@pytest.mark.parametrize("mode,why", [("garbage", "kein gueltiges"), ("crash", "Code 3")])
def test_filler_program_failure_is_reported_not_swallowed(tmp_path, fan_cmd, mode, why):
    fan_cmd(mode)
    r = remove(tmp_path, filler="command")
    assert why in r["text"]


def test_filler_that_pokes_through_the_model_is_not_ok(tmp_path, fan_cmd):
    fan_cmd("spike", offset=-6.0)                                                          # Spitze nach innen durch die ganze Kugel (Lochdurchmesser x 6)
    r = remove(tmp_path, filler="command")
    assert r["verdict"] == "nicht ok"
    assert "schneidet sich selbst oder die Flaeche daneben" in r["reason"]


def test_filler_with_triangles_folded_back_is_not_ok(tmp_path, fan_cmd):
    fan_cmd("fold")
    r = remove(tmp_path, filler="command")
    assert "verworfen" not in r["text"]                                                    # der Vertrag ist erfuellt: nur die Faltenpruefung kann es finden
    assert r["verdict"] == "nicht ok"
    assert "falsch herum" in r["reason"]


def test_fill_that_folds_is_unsure_and_says_so(tmp_path, fan_cmd):
    # F-dev thingi_387871 1 %: zwei Dreiecke am Rand standen ueber 90 Grad gegen die Flaeche daneben, ohne gegen ihre Fuellnachbarn umzuklappen.
    fan_cmd("cone", offset=0.4)                                                            # Kegel nach innen: Randdreiecke und Spitze falten ueber 90 Grad
    r = remove(tmp_path, filler="command")
    assert r["verdict"] != "ok"
    assert "die Fuellung faltet sich" in r["reason"]


def test_fill_fold_measures_inner_edges_and_the_rim():
    # F-dev thingi_395055 1 %: ein Fuelldreieck stand 109 Grad gegen einen Fuellnachbarn, die Summe der Nachbarn zeigte aber noch richtig.
    sc = ed.Scene()
    sc.V = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0.5, -1, 0]], float)
    sc.faces = [ed.Face([(0, -1, -1), (1, -1, -1), (4, -1, -1)], "", "", "", "")]          # behaltene Flaeche an der Randkante 0 -> 1, falsch herum (Normale -z)
    rloop = [(0, 0, -1, -1, 0), (1, 1, -1, -1, 0), (2, 2, -1, -1, 0), (3, 3, -1, -1, 0)]
    X = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    flat = [(0, 1, 2), (0, 2, 3)]
    ang, where = ed._fill_fold(sc, rloop, X, flat)
    assert ang == pytest.approx(180.0) and where == "am Lochrand"                           # Fuellung zeigt nach +z, die Flaeche daneben nach -z
    sc.faces[0] = ed.Face([(1, -1, -1), (0, -1, -1), (4, -1, -1)], "", "", "", "")          # richtig herum (Kante 1 -> 0): Normale +z wie die Fuellung
    assert ed._fill_fold(sc, rloop, X, flat)[0] == pytest.approx(0.0)
    bent = X.copy()
    bent[3] = [0.0, 1.0, -0.2]                                                             # zweites Dreieck um die Diagonale nach unten geklappt ...
    a, _ = ed._fill_fold(sc, rloop, bent, flat)
    assert 0 < a < 90
    bent[3] = [1.5, 0.2, 0.3]                                                              # ... und ueber die Diagonale zurueckgefaltet
    a, where = ed._fill_fold(sc, rloop, bent, flat)
    assert a > 90 and where == "innen"


def test_command_filler_without_the_variable_fails_loudly(tmp_path, monkeypatch):
    monkeypatch.delenv("MESHCUT_FILLER_CMD", raising=False)
    with pytest.raises(mc.MeshcutError, match="MESHCUT_FILLER_CMD"):
        remove(tmp_path, filler="command")


def test_unknown_filler_name_is_refused(tmp_path):
    with pytest.raises(mc.MeshcutError):
        remove(tmp_path, filler="zauberei")


def test_contract_unit():
    Pr = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
    X = np.vstack([Pr, [[0.5, 0.5, 0.1]]])
    good = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    assert ed._patch_contract(Pr, X, good) is None
    moved = X.copy()
    moved[0, 0] += 1e-12
    assert "verschoben" in ed._patch_contract(Pr, moved, good)
    assert "doppelt" in ed._patch_contract(Pr, X, good + [good[0]])
    assert ed._patch_contract(Pr, X, good[1:]).startswith("Randkante 0 ")                  # der Grund nennt die Randkante, an der es fehlt
    assert ed._patch_contract(Pr, X, [(b, a, c) for a, b, c in good]).startswith("Randkante 0 ")
    assert "entartet" in ed._patch_contract(Pr, np.vstack([Pr, [[0.5, 0.0, 0.0]]]), good)


def test_fill_fold_takes_the_kept_face_of_the_same_rim_edge():
    # Die behaltene Flaeche an der Randkante k -> k+1 steht bei rloop[k + 1][4] (rloop ist die umgedrehte Schleife); die erste Fassung las
    # rloop[k][4] und verglich so mit der Flaeche der Nachbarkante (an thingi_387871: 26 von 32 Kanten falsch).
    # Faecher aus drei Dreiecken um Punkt 0, je um 50 Grad gegeneinander gekippt; jede behaltene Flaeche liegt in der Ebene ihres Fuelldreiecks.
    a = np.radians(50)
    c, s = np.cos(a), np.sin(a)
    X = np.array([[0, 0, 0], [0.5, -c, s], [1, 0, 0], [0, 1, 0], [-c, 0.5, s]], float)
    tris = [(0, 1, 2), (0, 2, 3), (0, 3, 4)]
    owner = {(0, 1): 2, (1, 2): 0, (2, 3): 0, (3, 4): 0, (4, 0): 3}                         # Randkante -> gegenueberliegende Ecke im Fuelldreieck
    sc = ed.Scene()
    sc.V = np.vstack([X] + [X[u] + X[v] - X[o] for (u, v), o in owner.items()])           # gespiegelt: gleiche Ebene, andere Seite der Kante
    sc.faces = [ed.Face([(v, -1, -1), (u, -1, -1), (5 + k, -1, -1)], "", "", "", "") for k, (u, v) in enumerate(owner)]
    m = 5
    rloop = [None] * m
    for k, (u, v) in enumerate(owner):
        rloop[v] = (v, v, -1, -1, k)                                                       # Flaeche der Kante u -> v steht bei rloop[v]
    ang, where = ed._fill_fold(sc, rloop, X, tris)
    assert ang == pytest.approx(50.0, abs=1e-6) and where == "innen"                        # nur die beiden inneren Kanten knicken; jede Randkante 0 Grad
