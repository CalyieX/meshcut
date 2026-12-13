# Abnahmepaket meshcut KI-Niveau (Zweig `ki-niveau`, 13.12.2026)

Für Spock. Plan: `specs/meshcut-ki-niveau-plan-2026-12-08.md`. Eingefrorene Regeln (vor jedem Ergebnis, Commit 2368c98):
`bench/BLIND_SEGMENT.md`, `bench/BLIND_FUELLER.md`, `bench/BLIND_SCHNITT.md`, Schwellen `bench/OK_SCHWELLEN.md`.
Nichts ist gepusht, getaggt oder auf PyPI.

## Commits (ältester zuerst)

| Commit | Inhalt |
|---|---|
| 2368c98 | Schritt 0: Prüfstand, CC0/PD-Korpus, Gegner, Messregeln eingefroren |
| cd70f21 | Prüfstand: 3MF nach Inhalt vergleichen, Füll-Messung schneller (gleiches Ergebnis) |
| 921d961 | Schritt 1: Urteil erkennt Detail unter dem Loch |
| 0da198f | Prüfstand: Messfehler im Selbstschnitt behoben (vor jedem blinden Lauf) |
| a54bcf6 | Schritt 2: Deckel bei Netzen mit Löchern (`--cap auto`) |
| 7838b9b | Schritt 3a: Füller als Baukasten, eine Prüfstelle (`_stitch`) |
| 10bcdf4 | Schritt 3b: pmp-Füller als Adapter, CGAL-Adapter als Befehl |
| ce97899 | serve: abgelehnte Anfrage beantwortet auch bei spätem Lesen (Ursache der wackligen HTTP-Tests) |
| 8b10729 | Schritt 4: `segment --backend auto` als Vorgabe, `geometric`, Kartenübertragung |
| ec48f05 | Schritt 3c: gefaltete Füllung → „unsicher“ (aus F-dev, vor dem blinden Lauf) |
| 45388a9 | Schritt 5: Dübel mit Spielmaß, Probestück |
| b2c8054, 45175e0, 87b2f3e | erstes Abnahmepaket (von Spock nicht freigegeben) |
| c9daef5 | Überarbeitung S: `auto` fällt auf `kmeans` zurück und sagt das; Bestandscheck um `segment` erweitert; CHANGELOG, README |
| f08f817 | neue blinde Menge S-blind2 eingefroren (vor dem Lauf) |

## Bestandsschutz (je Schritt)

Befehle im Arbeitsbaum:

```
python -m pytest -q tests
python bench/ki/bestand.py --check bench/ki/bestand_031.json     # 103 Ausgaben von 0.3.1 (Bytes, 3MF nach Inhalt, Urteil), seit c9daef5 dazu 45 segment-Fälle
python tests/mutate.py ki1 ki2 ki3 ki4 ki5 ki6 "ki3 Falte" "serve: Body" "verify volumen"
```

| Stand | pytest | Bestand: Dateien abweichend | Urteile geändert (Geometrie gleich) | Mutanten |
|---|---|---|---|---|
| 0.3.1 (Ausgangslage) | 765 passed | – | – | – |
| Schritt 1 | 782 passed | 0 | 12 (nur Grund ergänzt) | ki1 7/7 |
| Schritt 2 | 793 passed | 0 | wie 1 | ki2 9/9 (`mutate_ki2.log`; `ki2b` war der Zwischenstand davor) |
| Schritt 3a | 807 passed | 0 | 20 strenger | ki3 5/5 (`mutate_ki3b.log`; `mutate_ki3.log` ungültig, siehe unten) |
| Schritt 3b | 835 passed | 0 | dieselben 20 | ki3 9/9 (`mutate_ki3c.log` + Nachlauf Umklapp-Schutz) |
| Schritt 4 | 861 passed (`pytest_s4b.txt`) | 0 | wie 3b (segment ist nicht im Bestand; kmeans-Hashes per Test) | ki4 6/6 (`mutate_ki4b/c.log`) |
| Schritt 3c | 864 passed | 0 | 21 (+ teapot 6 % ok → unsicher, Fehlalarm) | Falte 4/4 |
| Schritt 5 | 879 passed | 0 | wie 3c | ki5 5/5 + verify-Volumen |
| Überarbeitung S (c9daef5) | 886 passed | 0 (148 Ausgaben inkl. segment) | wie 3c | ki6 4/4 |

**Endstand aller Mutanten des Zweigs** (ki1–ki5, Falte, serve, verify-Volumen) auf b2c8054 = Code 45388a9: **33 von 33 getötet** (`rohdaten/pruefungen/mutate_final.log`). Berichtigt nach Spock: „serve: Body vor Ablehnung nicht lesen“ fällt **genau über den Verbindungsabbruch** (`ConnectionAbortedError`, WinError 10053), und zwar im eigens dafür gebauten Regressionstest `test_rejected_request_is_answered_even_when_the_client_reads_late`, der diesen Abbruch nachstellt; das ist die gewollte Erkennung, nicht der frühere Zufallsfehler. Die anderen 32 Mutanten fallen nicht über einen Verbindungsabbruch; „serve: Body-Grenze fehlt“ fällt an `assert 500 == 413`. Die Einzel-Logs je Schritt sind Zwischenstände, Überlebende darin bekamen danach Tests.

Rohdaten: `rohdaten/pruefungen/`. Hinweise zum Lesen:
- `mutate_ki3.log`: alle fünf „überlebt“, weil `mutate.py` für `kkmeshcut_edit.py` nur eine feste Testliste ohne `test_filler.py` lief. Behoben in 7838b9b, danach gültig getötet.
- `mutate_ki4.log` und `pytest_s4.txt`: drei Mutanten und ein Testlauf fielen nur über den wackligen HTTP-Test (WinError 10053). Ursache belegt und behoben in ce97899 (Regressionstest liest absichtlich spät); danach die drei Mutanten neu gelaufen (`mutate_ki4b.log`, `mutate_ki4c.log`), zwei überlebten zunächst und bekamen eigene Tests.
- Die 20 bzw. 21 strengeren Urteile sind gegen die Wahrheit abgeglichen (`rohdaten/entwicklung/befunde_s3.json`, Skript `bench/ki/pruef_befunde.py`): 15 echte Funde, 2 Fehlalarme (beetle 3 %/6 %), 1 Faltenfall nur als „unsicher“, 15 richtig unauffällig; dazu teapot 6 % als Fehlalarm der Faltenregel.

## Entwicklungsmessungen (vor den blinden Läufen)

- **Füller-Versuch** (`bench/ki/VERSUCHE.md` Abschnitt 3, `fill_dev_versuch*.json/txt`): CGAL 16/45 gut, meshcut 0.3.1 und `fueller-pmp` je 8/45; pmp gegen CGAL −0,178 [−0,289; −0,089] → Regel: CGAL-Technik lesen; F-B = CGAL als Befehl.
- **F-dev mit Endregeln** (`fill_dev_fold_mit_gegnern.json`, Berichte `fill_dev_meshcut_f?_fold_report.txt`): F-A (eingebaut) 8/45 gut, ok 4, verschwiegen 0; F-B (CGAL über meshcut) 16/45 gut = CGAL, ok 6, verschwiegen 0.
- **S-dev** (`seg_dev_auto.json`): mrg meshcut 0,797 gegen kmeans 0,644, +0,152 [0,063; 0,239] → besser; sep 1,000 = Komponenten; H1 20/20. Grundlage der Vorgabe `auto`; die Grenzen von `geometric` sind auf S-dev eingestellt.
- **C-dev** (`cut_dev_031.json`) und **C2-dev** (`c2_dev_final.json`, Endstand 45388a9): 30/30 bestanden, aber nur 5 Schnitte mit Löchern (9 Löcher). In 25 Schnitten passt der Vorgabe-Dübel (4 mm, Tiefe 6 mm, Wand 1,2 mm) nicht in den Querschnitt; viele Korpusnetze sind nur wenige Einheiten groß und werden als mm gelesen. Das Loch wird dann weggelassen und gemeldet (Kriterium 3). Die Kriterien 1, 2 und 4 sind also nur an diesen 5 Schnitten wirklich geprüft; die Einheitstests (`tests/test_dowels.py`) decken sie zusätzlich an Teilen mit Platz ab.

## Blinde Läufe (je genau einmal, Schnappschuss von 45388a9)

Befehl: `bash blind_alle.sh 45388a9` (liegt bei `rohdaten/blind/`; legt `git archive 45388a9` als Schnappschuss an und startet S, F-A, F-B, C1, C2).
Auswertung: `python bench/ki/report.py seg|fill|cut <json>`; F-B wird für den Vergleich mit den Gegnern aus dem F-A-Lauf zusammengeführt (`rohdaten/blind/fill_blind_fb_mit_gegnern.json`).

Ablauf: `rohdaten/blind/ablauf.log` (Start 19:06, Ende 20:54, alle Teile exit 0). **F-B lief aus Zeitgründen parallel** aus demselben Schnappschuss (`fill_blind_fb_parallel.json`, gleicher Befehl wie im Skript, Start 19:24, Notiz in `ablauf_notizen.log`); der F-B-Aufruf im Skript wurde beim Start von `stop_skript_fb.ps1` abgebrochen (darum dort „exit 1“). Jede Menge wurde genau einmal gemessen.

**Spocks Abnahme: nicht freigegeben („nachbessern“).** Die Urteile unten sind so berichtigt, wie die eingefrorenen Regeln sie verlangen; die Überarbeitung steht im nächsten Abschnitt.

| Disziplin | Ergebnis (Regel aus dem Freeze) | Urteil |
|---|---|---|
| **S** mrg (100) | meshcut 0,701 gegen kmeans 0,574: +0,127 [0,057; 0,191] | **besser** |
| **S** sep (100) | meshcut 1,000 = Komponenten 1,000 | **gleichwertig** |
| **S H1** | sep 100/100; mrg **88/100**: 12 Netze ohne Ausgabe (`geometric: keine Teilgrenze gefunden, kein Innenknick über 25 Grad`), wo 0.3.1 Teile lieferte. Nichts wird herausgerechnet. | **durchgefallen** |
| **F-A** eingebaut (120) | gut 30 (25 %) gegen CGAL 47 (39 %): −0,142 [−0,242; −0,042]; glatt 13/17 = CGAL, Intervall [−0,211; 0,267] | **verloren** |
| **F-B** CGAL über meshcut (120) | gut 45 (38 %) gegen CGAL 47: −0,017 [−0,042; 0,000]; glatt 13/17 = CGAL | **gleichwertig** |
| **H2 Füllen** (verschwiegene Fehler, Soll 0) | F-A **1**, F-B **1** (0.3.1 auf derselben Menge: 12) | **durchgefallen** (beide) |
| **F-A Eigenziel** (≥ 95 % der „ok“ wirklich gut) | 18/19 = 94,7 % (Wilson-Untergrenze 0,75) | **verfehlt** |
| F-B „ok“ wirklich gut | 19/20 = 95 % (Wilson-Untergrenze 0,76) | Punktwert erreicht, Untergrenze darunter |
| **C1** alle (300) | meshcut 296 (99 %) gegen trimesh 279 (93 %): +0,057 [0,027; 0,090] | **besser** |
| **C1** geschlossen (216) | meshcut 213 = manifold 213 | **gleichwertig** |
| **C1** mit Loch (84) | meshcut 83 gegen trimesh 76: +0,083 [0,036; 0,143]; manifold 0 | **besser** |
| **C1 Abweichung** | eingefroren waren 30 Netze × 3 Ebenen = **90** Schnitte an Netzen mit Loch; gelaufen sind **84** (die Netzzahl je Gruppe ergab 216 geschlossene + 84 mit Loch). Abweichung vom Freeze. Ursache: bei thingi_40583 und thingi_98625 fand `run_cut.py punch_hole` keinen Eckpunkt mit 1-Ring ≥ 10 % der Diagonale von allen drei Ebenen und liess das Netz still geschlossen, statt das zu melden; sie zählen bei den geschlossenen. | Abweichung |
| **C1 H1** | join bitgleich 299/299 gelieferte | bestanden |
| **C2** (30) | 30/30 bestanden; Löcher nur in 6 Schnitten (11 Löcher), 24 Schnitte ohne Platz für den Vorgabe-Dübel, gemeldet | bestanden, schwach abgedeckt |
| **C3** | kein Drucker | am Druck ungeprüft |

Ursachen der Ausreißer (nachträglich, Stand unverändert; `rohdaten/blind/ursachen/`):
- F-B verschwiegen, thingi_486859 1 %: zwei Fülldreiecke „umgeklappt“, aber 2–3° zu ihren Nachbarn. Das nächste Wahrheitsdreieck liegt gegenläufig 0,030 entfernt, das nächste gleichläufige 0,032 (1° Abweichung). Dünne Wand: die eingefrorene Messung nimmt die Rückseite. Nach Regel zählt der Fall trotzdem.
- F-A verschwiegen, thingi_75652 1 %: ein Dreieck 91° zur Wahrheit (Grenze 90°), glatte Füllung über Detail (Median 16,7°). Knapp, aber echt.
- F-B schlechter als CGAL selbst in 2 Fällen (thingi_64957 3 %, thingi_67919 1 %, beide „unsicher“ wegen Knick am Rand): Ursache **ungeklärt** (meshcut übernimmt die CGAL-Füllung; warum das Ergebnis dort nicht „gut“ ist, nicht untersucht).
- C1: thingi_124043 scheitert bei allen drei Verfahren an der Volumengrenze 1e-9 (meshcut 3–8e-7); thingi_656071 Ebene 1: meshcut lehnt mit Meldung ab (Schnitt läuft in das Loch), trimesh und manifold scheitern auch.

## Überarbeitung S (die eine nach Plan 3.3, nach Spocks „nachbessern“)

- **Ursache:** `auto` reichte den Fehler von `geometric` („keine Teilgrenze gefunden“) durch; dort ging `segment` leer aus, wo 0.3.1 mit `kmeans` Teile lieferte.
- **Fix (c9daef5):** `auto` fällt dann auf `kmeans` zurück, meldet „Verfahren kmeans, gewählt von auto“ und einen Hinweis. Ein gesetzter Modell-Befehl fällt nicht zurück. `geometric` selbst ist unverändert (keine Grenze, kein Schwellwert); an der alten blinden Menge wurde nichts eingestellt.
- **Bestandscheck um `segment` erweitert:** 45 Netze (Würfel, Kugel, Torus, zwei Würfel, Figur, S-dev in beiden Fassungen), Bezug mit dem Code von 0.3.1 (`--code wt-031`). Geprüft: `--backend kmeans` schreibt dieselben Dateien wie 0.3.1, die Vorgabe liefert überall, wo 0.3.1 lieferte. Gegenprobe: 45388a9 fällt durch (cube/sphere/torus ohne Ausgabe, `rohdaten/ueberarbeitung_s/bestand_s6_alt45388a9.log`), c9daef5 besteht (`bestand_s6.log`). Beim Bau gefunden und behoben: mit `--code` kam `kkmeshcut_ai` vorher aus dem Arbeitsbaum; jetzt wird die Herkunft aller drei Module geprüft.
- **Regressionstests** in `tests/test_segment_auto.py`; pytest 886 passed; Mutanten ki6 4/4 (`mutate_ki6.log`).
- **Neue blinde Menge S-blind2** (Freeze f08f817, `bench/BLIND_SEGMENT.md` Nachtrag): 100 Netze aus 60 neuen Teilen (keines aus P-dev/P-blind), neue Startwerte, Regeln unverändert. Genau ein Lauf aus `git archive f08f817`.

**Ergebnis S-blind2** (`rohdaten/blind2/`, Lauf 22:45–23:17, exit 0, ein Lauf):

| Fassung | Ergebnis | Urteil |
|---|---|---|
| mrg (100) | meshcut 0,791 gegen kmeans 0,567: +0,224 [0,183; 0,265] | **besser** |
| sep (100) | 1,000 = Komponenten | **gleichwertig** |
| **H1** | sep 100/100; mrg **98/100** | **durchgefallen** |

Die 2 Fehler (sn_014, sn_067, `mrg`): `geometric` liefert 4118 bzw. 2554 Teile, `split` lehnt über 1024 Teile ab, also keine Ausgabe, wo 0.3.1 zwei Teile lieferte. Ursache (nachgeprüft an sn_014): das vereinigte Netz hat nicht-mannigfaltige Kanten (28 406 Kanten, nur 25 031 Kantenpaare); Dreiecke, die nur über solche Kanten hängen, bilden Inseln ohne Kantenpaar, die `geometric` beim Zusammenlegen kleiner Bereiche nicht erreicht (4100 Teile mit genau 1 Dreieck, 4,5 % der Fläche). Der Rückfall greift nicht, weil `geometric` keinen Fehler meldet, sondern zu viele Teile liefert; der neue Bestandscheck hat diesen Fall nicht (S-dev und die Formen haben keine solchen Kanten). **Nicht behoben:** Plan 3.3 erlaubt genau eine Überarbeitung je Disziplin; S ist damit in diesem Zweig **nicht freigabefähig**. Naheliegender Fix für später, ungeprüft: Inseln über gemeinsame Eckpunkte zusammenlegen oder bei mehr als 1024 Teilen ebenfalls auf `kmeans` zurückfallen, dazu ein Bestandsfall mit nicht-mannigfaltigen Kanten.

## Offen oder ungeprüft

- **Freigabestand nach den Regeln:** S: H1 im ersten und im zweiten blinden Lauf durchgefallen (88/100, 98/100). F: H2 durchgefallen (F-A und F-B je 1 verschwiegener Fehler), F-A verloren gegen CGAL, F-A-Eigenziel (≥ 95 % der „ok“ gut) mit 94,7 % verfehlt; F wurde nicht überarbeitet. C1 besser bzw. gleichwertig, aber mit Abweichung vom Freeze (84 statt 90 Loch-Schnitte). C2 bestanden (schwach abgedeckt), C3 ungeprüft.
- **C3 Probedruck:** am Druck ungeprüft (kein Drucker). Prüfschritt: `meshcut testpiece --out t --clearances 0.1,0.15,0.2`, drucken, Stift in jedes Loch stecken.
- **Segmentierung gegen KI-Modelle nicht gemessen:** GeoSAM2 hat keinen Automatik-Modus (VERSUCHE.md Abschnitt 1), SAMPart3D braucht eine GPU (Qo: GTX 670M, am Blade wird gespielt), CGAL-SDF fehlt in der pip-Bindung; PartField und Hunyuan3D-Part wegen Lizenz weder eingebunden noch ausgeführt. Disziplin S ist damit nur „gegen Basislinien ohne Modell“.
- **GeoSAM2-Rezept** (`docs/segment_geosam2.md`): das Hüllen-Skript ist ungeprüft (kein Lauf auf GPU).
- **F-A unter CGAL:** der eingebaute Füller liegt auf F-dev klar unter CGAL (−0,18). Die CGAL-Technik ist gelesen (VERSUCHE.md Abschnitt 3: Suchraum 2D-CDT → 3D-Delaunay → kubisch), nicht nachgebaut. „So gut wie die besten“ erreicht beim Füllen nur F-B (CGAL als getrennt installiertes Programm, Lizenz beim Nutzer).
- **verify** zählt nur offene Kanten; einen schwebenden Deckel ohne neue offene Kante hätte es nicht bemerkt (gefunden in Schritt 2, dort am Code behoben, verify selbst unverändert).
- **Bezug `fueller-pmp`** wurde auf F-blind nicht mitgemessen (Rechenzeit); er ist nur Kontext, die Regel vergleicht mit dem besten Gegner.
- **Rechenort:** alle Läufe am Blade mit Prozesspriorität „Leerlauf“; Qo hatte WoW offen und unter 1 GB frei.
