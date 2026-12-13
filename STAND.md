# meshcut – Stand

Stand: 04.12.2026 (Betreuungs-Sitzung)

## Version
| lokal (`pyproject.toml`) | GitHub-Tag | PyPI (`kk-meshcut`) |
|---|---|---|
| 0.3.1 | v0.3.1 | 0.3.1 |

`main` liegt zwei Commits nach v0.3.1 (pmp-Füller zurückgenommen, Ergebnis festgehalten); am Paketcode hat sich seit v0.3.1 nichts geändert, nur `bench/real_bench.py`. Kein neues Release nötig.

CI: der rote `tests`-Lauf vom 02.12. war ein macOS-Runner, der nach 32 min abgebrochen ist (Kapazität), kein Testfehler; neu angestoßen.

## Zweig `ki-niveau` (13.12.2026, nicht veröffentlicht)
Plan `specs/meshcut-ki-niveau-plan-2026-12-08.md`, je Schritt ein Commit; Abnahme durch Spock (Paket `abnahme/`).
- **Verhaltensänderung `segment`:** Vorgabe ist jetzt `--backend auto` statt `kmeans` (getrennte Hüllen → `components`, sonst `MESHCUT_SEGMENTER_CMD`, wenn gesetzt, sonst das eingebaute `geometric`). Wer die Teilung von 0.3.1 braucht: `--backend kmeans` (Etiketten bitgleich zu 0.3.1, per Test und Bestandscheck festgehalten). Die Ausgabe nennt das gewählte Verfahren. Seit der Überarbeitung S (nach Spocks „nachbessern“) fällt `auto` auf `kmeans` zurück, wenn `geometric` keine Teilgrenze findet, und sagt das; der erste blinde Lauf (H1 88/100) gilt als durchgefallen. Zweiter blinder Lauf auf neuer Menge: H1 98/100, wieder durchgefallen (geometric liefert auf Netzen mit nicht-mannigfaltigen Kanten über 1024 Teile, `split` lehnt ab); nicht behoben, S in diesem Zweig nicht freigabefähig. Eintrag in `CHANGELOG.md`.
- **Neu, ohne Änderung bestehender Ausgaben** (Bestand 103 Dateien bitgleich bzw. 3MF nach Inhalt gleich): Urteil erkennt Detail unter dem Loch und gefaltete Füllungen („unsicher“); Deckel bei Netzen mit Löchern (`--cap auto`); Füller als Baukasten (`--filler builtin|pmp|command`, CGAL über `docs/filler_cgal.py`); `split --dowels` mit Spielmaß und `meshcut testpiece`.
- **Strengere Urteile:** 21 der 103 Bestandsausgaben haben bei gleicher Geometrie ein strengeres Urteil (Abgleich mit der Wahrheit in `abnahme/`).

## Erledigt (Harness wie pixelcut)
- `regions` (Bild + JSON, Nummern), `tools` (Schema aus dem Parser), Prüfzeile nach `remove`/`swap`, Urteil `ok/unsicher/nicht ok` mit vorab eingefrorenen Schwellen (`bench/OK_SCHWELLEN.md`), Ein-Satz-Befehl `edit`. Der Punkt „meshcut zieht pixelcut-Harness nach“ ist damit erledigt.

## Offen (wichtigstes zuerst)
0. **M1-Diagnose 04.12.2026** (`specs/02-m1-diagnose.md`): die zwei verschwiegenen Fehler des pmp-Füllers (horse/ogre 1 %) sind kein Anschlussproblem (Rand 1-3°), sondern Detail unter dem Loch (Originalnormalen streuen 62-73°), das keine glatte Füllung kennen kann -> zuerst das Urteil („unsicher“ bei gewellter Umgebung), dann pmp-Füller erneut auf neuer blinder Menge (Vorschlag dort). Paketcode unverändert, kein Release.
1. **Lochfüller auf gekrümmten Flächen.** Blinde Menge: nur 4 von 18 Fällen „ok und gut“ (0.3.1). Der pmp-Port (Zweig `fueller-pmp`) war auf der Entwicklungsmenge besser, auf der blinden Menge aber mit 2 verschwiegenen Fehlern (horse, ogre: Normalen 40°/61°) → nicht freigegeben. Nächster Versuch: Ursache der zwei Fälle belegen, Umklapp-/Normalenprüfung je Schritt, dann NEUE vorab eingefrorene blinde Menge (`specs/01-ergebnis.md`).
2. `split`/`join`/`segment` führen UV, Farben, Materialien nicht mit (nur `regions`/`remove`/`swap` in OBJ).
3. STL/PLY/3MF/GLB werden bei Bearbeitung nur mit Geometrie geschrieben (Materialien/UV gehen verloren).
4. Deckel sind einfache Dreiecke, kein Remeshing.
