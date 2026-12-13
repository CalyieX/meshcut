# Schritt 0: kleinste Versuche (Plan Abschnitt 2, Schritt 0) – vor dem Einfrieren

Stand 13.12.2026. Entscheidungsregeln standen vorher im Plan; hier nur Befund und Anwendung der Regel.

## 1. GeoSAM2 (kritische Annahme der Disziplin S)

Regel aus dem Plan: *„Läuft es ohne Eingabepunkte? … kein Automatik-Modus → GeoSAM2 wird nicht Adapter-Standard; Disziplin S misst dann S-A gegen Find3D, SDF und Kontrollen.“*

Befund [Code gelesen, `gh api`, Repo VAST-AI-Research/GeoSAM2, Commit b5de23c6 vom 07.05.2026]:
- README: „accepts an interactive prompt (a single 2D click or a 2D mask) on one view“. Ablauf: Blender rendert 12 Ansichten (`geosam2_render.py`, braucht Blender 4), dann `single_view_point_prompt_infer.py` mit Klickpunkten, dann `inference.py --mask-path … --mask-view …`.
- `inference.py`, Parser: `--mask-root` mit Hilfetext „Deprecated: automatic mask discovery is disabled; use --mask-path and --mask-view.“ Ohne Maske einer Ansicht gibt es kein Ergebnis. Die Option `--opposite-auto-segmentation` ergänzt nur die gegenüberliegende Ansicht einer vorhandenen Maske.
- Anforderungen laut README: Linux, CUDA-GPU (CPU „supported but slow“), Blender für eigene Netze.

**Entscheidung nach Regel: kein Automatik-Modus → GeoSAM2 wird nicht Adapter-Standard und nicht als Gegner gemessen.** Es bleibt beim Rezept in `docs/` (Schritt 4c), mit dem Hinweis, dass ein Mensch oder ein anderes Programm die Startmaske liefern muss. Ein Lauf auf Qo/Hetzner war für diese Entscheidung nicht nötig (Rechenzeit gespart; die Zeitfrage stellt sich erst, wenn es einen Automatik-Modus gibt).

## 2. Übrige Segmentier-Gegner

| Gegner | Status | Grund |
|---|---|---|
| Find3D (MIT) | nicht gemessen | braucht je Teil eine Textabfrage und liefert Etiketten je Punkt, keinen klassenagnostischen Automatik-Modus (Bericht c, Zeile 16/76); unsere Referenz hat keine Teilnamen. |
| SAMPart3D (MIT) | nicht gemessen | braucht GPU, etwa 15 min je Netz (Bericht c). Qo hat eine GTX 670M (Kepler, von aktuellem PyTorch nicht unterstützt), am Blade wird gespielt. Offen. |
| CGAL Shape Diameter Function | nicht gemessen | die pip-Bindung `cgal` 6.0.1 enthält kein `Surface_mesh_segmentation` (Modulliste geprüft in `venv-gegner`). Ein eigenes C++-Programm wäre nötig. Offen. |
| PartField, P3-SAM | nicht ausgeführt | Lizenz (nur nicht-kommerziell bzw. nicht in der EU). |
| Tripo, Meshy | nicht ausgeführt | kostenpflichtig; nur nach Calyies Ja. |

Damit misst Disziplin S: meshcut (S-A) gegen die Basislinien ohne Modell (Zusammenhangskomponenten, k-means wie 0.3.1, „alles ein Teil“) und die Pflicht-Kontrollen. **Die Aussage „so gut wie die besten KI-Segmentierer“ ist damit nicht messbar**; es gibt nur „gegen Basislinien“ und „nicht gemessen gegen Modelle“.

Streuung je Netz (Entwicklungsmenge, 20 Netze, `meshcut` 0.3.1 gegen bester Gegner, Fassung getrennt): 0,146. Der Plan hatte 0,15 angenommen; die Stichprobe von 100 blinden Netzen bleibt.

## 3. Füller-Versuch (15 Entwicklungsmodelle)

Nachtrag 13.12.2026: Der Lauf war beim Einfrieren (2368c98) noch nicht fertig; Regel und Messlatte standen vorher fest, hier nur Befund und Anwendung.

Lauf: `python bench/ki/run_fill.py --set F-dev --methods meshcut_031,meshcut_pmp,trimesh,open3d,pymeshlab,pymeshfix,cgal`, dann `python bench/ki/report.py fill … --meshcut meshcut_pmp`. Rohdaten im Abnahmepaket (`fill_dev_versuch.json`, Bericht `fill_dev_versuch_report.txt`). 15 Modelle × 3 Fleckgrößen = 45 Fälle; `meshcut_pmp` ist der Zweig `fueller-pmp` (cf3eb4d) in eigenem Arbeitsbaum.

| Verfahren | gut, alle 45 | gut, glatt (4) | gut, detail (41) |
|---|---|---|---|
| CGAL `triangulate_refine_and_fair_hole` | 16 (36 %) | 2 | 14 |
| PyMeshLab | 11 (24 %) | 3 | 8 |
| meshcut 0.3.1 | 8 (18 %) | 3 | 5 |
| meshcut fueller-pmp | 8 (18 %) | 2 | 6 |
| pymeshfix | 3 (7 %) | 0 | 3 |
| Open3D, trimesh | 0 | 0 | 0 |

`meshcut_pmp` gegen CGAL, gepaart: −0,178 [−0,289; −0,089], McNemar p = 0,008 (b = 0, c = 8). Auf „glatt“ gibt es nur 4 Fälle (bester Gegner PyMeshLab, −0,25 [−0,75; 0]); dort ist nichts auflösbar.

**Regel angewandt: der beste Gegner ist klar (mehr als 10 Punkte, Untergrenze unter null) besser → der pmp-Weg allein reicht nicht; zuerst wird CGALs Verfahren als Technik gelesen (GPL: nur nachbauen, nie einbinden).**

Woran es liegt [gemessen, 8 Fälle mit CGAL gut und pmp nicht gut]: In 7 von 8 Fällen hat die pmp-Füllung umgeklappte Dreiecke (2 bis 30 Stück, über 90° zur Wahrheit), Abweichung und Normalenwinkel liegen meist innerhalb der Grenzen. Der Rückstand ist also kein Formfehler der glatten Fläche, sondern lokale Falten in der Füllung.

Folgen für Schritt 3:
- **F-B** ist CGAL als getrenntes Programm über `MESHCUT_FILLER_CMD` (`docs/filler_cgal.py`, Lizenz bleibt beim Nutzer); meshcut liefert die Randschleife und prüft das Ergebnis (Vertrag, Falten, Selbstschnitte). So bleibt „ein Modell darf nur liefern, meshcut prüft“.
- **F-A** (eingebaut) bleibt ohne GPL-Code. Die Faltenprüfung aus Schritt 3a meldet solche Füllungen als „nicht ok“ statt still (Abgleich mit der Wahrheit in `befunde_s3.json`: 15 echte Funde, 2 Fehlalarme (beetle 3 % und 6 %), 1 Fall mit Falten nur als „unsicher“ gemeldet, 15 richtig unauffällig).
- Technik aus CGAL nachbauen (Liepa-Verfeinerung mit Dichtefaktor √2 statt Remeshing, Glättung mit festem Ring) ist der nächste Hebel für F-A; nicht in diesem Zweig umgesetzt.
- Technik gelesen (CGAL-Doku `PMP_hole_filling_grp`, nur Doku, kein Code): Suchraum zuerst eine 2D-Constrained-Delaunay-Triangulierung in der Ausgleichsebene des Rands, wenn der Rand innerhalb von 1/4 der Höhe seines Hüllquaders eben ist; sonst 3D-Delaunay-Suchraum; erst dann der kubische Liepa-Suchraum. Verfeinerung mit Dichtefaktor √2, Glättung mit C1-Anschluss (Vorgabe). Der pmp-Port und der eingebaute Füller starten immer im vollen Suchraum (Min-Winkel/Min-Fläche). Der Unterschied im Suchraum ist die plausibelste Quelle der Falten; als Hypothese vermerkt, nicht gemessen.
