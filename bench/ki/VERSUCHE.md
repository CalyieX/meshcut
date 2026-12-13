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

Siehe Abschnitt unten (wird vor dem Einfrieren ergänzt).
