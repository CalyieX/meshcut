# meshcut – Stand

Stand: 03.12.2026 (Betreuungs-Sitzung)

## Version
| lokal (`pyproject.toml`) | GitHub-Tag | PyPI (`kk-meshcut`) |
|---|---|---|
| 0.3.1 | v0.3.1 | 0.3.1 |

`main` liegt zwei Commits nach v0.3.1 (pmp-Füller zurückgenommen, Ergebnis festgehalten); am Paketcode hat sich seit v0.3.1 nichts geändert, nur `bench/real_bench.py`. Kein neues Release nötig.

CI: der rote `tests`-Lauf vom 02.12. war ein macOS-Runner, der nach 32 min abgebrochen ist (Kapazität), kein Testfehler; neu angestoßen.

## Erledigt (Harness wie pixelcut)
- `regions` (Bild + JSON, Nummern), `tools` (Schema aus dem Parser), Prüfzeile nach `remove`/`swap`, Urteil `ok/unsicher/nicht ok` mit vorab eingefrorenen Schwellen (`bench/OK_SCHWELLEN.md`), Ein-Satz-Befehl `edit`. Der Punkt „meshcut zieht pixelcut-Harness nach“ ist damit erledigt.

## Offen (wichtigstes zuerst)
1. **Lochfüller auf gekrümmten Flächen.** Blinde Menge: nur 4 von 18 Fällen „ok und gut“ (0.3.1). Der pmp-Port (Zweig `fueller-pmp`) war auf der Entwicklungsmenge besser, auf der blinden Menge aber mit 2 verschwiegenen Fehlern (horse, ogre: Normalen 40°/61°) → nicht freigegeben. Nächster Versuch: Ursache der zwei Fälle belegen, Umklapp-/Normalenprüfung je Schritt, dann NEUE vorab eingefrorene blinde Menge (`specs/01-ergebnis.md`).
2. `split`/`join`/`segment` führen UV, Farben, Materialien nicht mit (nur `regions`/`remove`/`swap` in OBJ).
3. STL/PLY/3MF/GLB werden bei Bearbeitung nur mit Geometrie geschrieben (Materialien/UV gehen verloren).
4. Deckel sind einfache Dreiecke, kein Remeshing.
