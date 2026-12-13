# Disziplin F – Loch füllen nach `remove`: eingefrorene Regeln (13.12.2026, vor Schritt 1)

Grundlage: Plan Abschnitt 1.1/1.3, `bench/OK_SCHWELLEN.md` (17.11.2026). Prüfstand `bench/ki/run_fill.py`, Auswertung `bench/ki/report.py fill`.
Kein Ergebnis der blinden Menge liegt vor; sie wird genau einmal benutzt.

## Menge
- **F-blind:** 40 Modelle (corpus_manifest.json; geschlossen, eine Hülle, 10 000–100 000 Dreiecke; Thingi10K PD/CC0/CC BY, Keenan Crane CC0), je Fleck 1 %, 3 %, 6 % der Dreiecke = 120 Fälle. Fleck wie `real_bench.grow_patch`, Startwert 40000 + 10·Modell + Fleck. Prüfsumme der Liste: `ba4ba05c3a19c50e959dc555ffb8e8523a77b488c4cfdbddef72a469ce523579`.
- Entwicklung F-dev (15 Modelle, Startwerte ab 20000): `c3399843952db0aa2d78af9e47ebfb99b35fd0362bd5293b6ae172552a5b48fb`. Dazu die bisherige Entwicklungsmenge von `real_bench.py`. Die verbrauchte blinde Menge (horse, ogre …) bleibt verbraucht.

## Maße je Fall (gegen das Original)
- Abweichung der Füllung (größter Abstand, Anteil der Diagonale), mittlerer Normalenwinkel zur Wahrheit, offene Kanten mehr als das Original, umgeklappte Fülldreiecke (> 90° zur Wahrheit), Selbstüberschneidungen der Füllung (gegen alle Dreiecke im Hüllquader der Füllung, Zeitbudget 120 s; Abbruch wird vermerkt).
- **gut** = Abweichung ≤ 2 % UND Normale ≤ 30° UND keine zusätzlichen offenen Kanten UND keine Selbstüberschneidung UND nichts umgeklappt (die letzten zwei sind neu und stehen hier vor dem ersten Lauf).
- **gut_streng** = gut UND Rest bitgleich (jedes behaltene Dreieck mit exakt denselben Koordinaten und derselben Umlaufrichtung im Ergebnis).
- **Umgebung:** `eben` (Fleck exakt eben), `detail` (Band-Restwinkel > 10°: flächengewichteter mittlerer Winkel der Bandnormalen – Rand plus zwei Ringe außerhalb des Flecks – gegen eine quadratische Höhenfläche, `metrics.DETAIL_GRENZE`), sonst `glatt` (glatt oder gekrümmt).

## Verfahren
- meshcut F-A: `meshcut remove` mit eingebautem Füller des geprüften Commits (Vorgabe). meshcut F-B: mit dem besten Füller-Adapter, den Schritt 3 anbietet (Option/`MESHCUT_FILLER_CMD`), Urteil und Prüfung von meshcut.
- Bezug: 0.3.1 (Commit 2454145) und Zweig `fueller-pmp` (cf3eb4d).
- Gegner (getrennter Prozess, eigene venv, je eine Einstellung in `bench/ki/gegner_fill.py`): trimesh `fill_holes`, Open3D `fill_holes(hole_size=∞)`, PyMeshLab `meshing_close_holes(maxholesize=10⁶)`, pymeshfix `repair()`, CGAL `triangulate_refine_and_fair_hole` (Vorgabe).

## Regeln
- **Vergleich:** Anteil „gut“ von meshcut gegen den besten Gegner (höchster Anteil „gut“ auf der blinden Menge, getrennt je Umgebung `glatt` und alle). Gepaart: McNemar exakt; 95-%-Intervall der Differenz per Bootstrap über Modelle. **Gleichwertig:** Untergrenze ≥ −0,10. **Besser:** Untergrenze > 0.
- **H2:** Fälle mit Urteil „ok“, die nicht gut sind: **0**. Gilt in allen Umgebungen; in `detail` wird von niemandem „gut“ erwartet, dort zählt nur H2.
- **Eigenes Ziel:** von allen „ok“ ≥ 95 % gut (Wilson-Untergrenze berichtet); „ok und gut“ in `glatt` ≥ 40 % der `glatt`-Fälle.
- **H1:** in jedem meshcut-Ergebnis ist der Rest bitgleich (gut_streng = gut).
- Auflösung: ±10 Punkte; feinere Unterschiede werden nicht behauptet.
- Eine Überarbeitung je Disziplin, vorher angekündigt; danach neue blinde Menge.

## Nachtrag 13.12.2026 (vor jedem Lauf auf F-blind): Messfehler im Selbstschnitt behoben, Messung beschleunigt
- **Fehler:** `metrics._tri_tri` prüfte nur 13 Trennachsen. Zwei Dreiecke **derselben Ebene**, die sich nicht berühren, galten dann als Schnitt. Gefunden, weil die Wahrheit selbst (Original statt Füllung) auf thingi_101330 1 951 „Schnitte“ hatte, obwohl Thingi10K das Netz ohne Selbstschnitt führt. Behoben mit den 6 Kantennormalen in der Ebene (19 Achsen, wie `_tri_pairs_intersect` in meshcut). Regressionstest `tests/test_ki_bench.py::test_coplanar_neighbours_that_do_not_touch_are_no_intersection`.
- **Regel unverändert:** „keine Selbstüberschneidung der Füllung“; nur die Messung war falsch. Das Zeitbudget von 120 s entfällt, weil die Messung jetzt vollständig in Sekunden läuft (Kandidaten über Umkugeln, gleiche Paare, gleicher Test; `self_intersections_fast`, `dist_to_mesh_near`, Gleichheit mit den einfachen Fassungen per Test).
- Betroffen waren nur Entwicklungsläufe (F-dev, verbrauchte Fremdmenge); sie werden mit der behobenen Messung neu gerechnet.
