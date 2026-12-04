# M1 kleinster Versuch: Ursache der verschwiegenen Fehler horse 1 % / ogre 1 % (04.12.2026)

Zweig `fueller-pmp` (cf3eb4d), Fälle der verbrauchten blinden Menge (`real_bench.py --set held`, horse idx 5030, ogre idx 5050).
Messung: Normalenwinkel jedes Fülldreiecks gegen das nächste Originaldreieck, aufgeschlüsselt nach Abstand vom Lochrand (Ring 0 = berührt den Rand).
Skript: `specs/02-m1-diag.py` (Aufruf: `py specs/02-m1-diag.py <worktree fueller-pmp> horse 0.01 5030`; Modellpfad im Skript anpassen).

| | horse 1 % | ogre 1 % |
|---|---|---|
| Urteil / Lage (Abweichung) / Normale | ok / 1,28 % / 39,8° | ok / 0,27 % / 61,4° |
| Ring 0 (Median) | 1,3° | 3,2° |
| Ring 3 (Median) | 11,7° | 31,1° |
| Ring 8-15 (Median) | 20-42° | 64-86° |
| Mitte (wenige Dreiecke) | 80-100° | 107-115° |
| Streuung der **Originalnormalen** unter dem Fleck | **73°** | **62°** |

## Befund [gemessen]
1. Der Anschluss am Rand ist gut (Ring 0: 1-3°). Die Hypothese „Anschlussrichtung hängt an einem schmalen Ring“ (Spock-Bericht M1) ist für diese zwei Fälle **widerlegt**.
2. Die Lage stimmt (Abweichung 0,3-1,3 % der Diagonale, Schwelle 2 %). Der Normalenfehler wächst nach innen.
3. Die Wahrheit selbst ist unter dem Fleck stark gewellt (Originalnormalen streuen 62-73° um ihr Mittel): bei 1 % eines fein aufgelösten Modells (97k / 124k Dreiecke) umfasst der Fleck Detail (Falten, Muskelrelief). Eine glatte Füllung aus dem Rand kann dieses Detail grundsätzlich nicht wissen; ihr mittlerer Normalenwinkel gegen das gewellte Original ist deshalb groß, auch wenn sie als Fläche richtig liegt.
4. In der Mitte einige Dreiecke über 90° = umgeklappt (echter Füllerfehler, aber wenige Dreiecke).

## Folgerung
- „Normalen zuerst“ (Zhao 2007) würde den Hauptteil nicht beheben: interpolierte Normalen aus dem Rand sind ebenso glatt.
- Der verschwiegene Fehler ist ein **Urteilsproblem**: Das Urteil sagt „ok“, obwohl die Umgebung des Lochs stark gewellt ist. Ehrlich wäre „unsicher – Oberflächendetail unter dem Loch kann nicht rekonstruiert werden“. Messbar vorab am Rand: Streuung der Normalen im Band um das Loch (Ring 1-3 außen) im Vergleich zur Krümmung, die die glatte Füllung hat.
- Umgeklappte Dreiecke in der Mitte: Umklapp-Prüfung je Glättungsschritt (steht schon als Falle im Skill) auch nach `_minimize_curvature` am Ende.

## Nächster Versuch (Vorschlag, noch nicht gebaut)
1. Urteil: „Detail-Umgebung“ erkennen (Normalenstreuung im Außenband) -> `unsicher`; Ziel: 0 verschwiegene Fehler bei gleich vielen „ok und gut“.
2. Danach pmp-Füller + neues Urteil gegen 0.3.1 auf **neuer** blinder Menge. Vorschlag für die Menge (vor jeder Messung hier festgehalten): Modelle `bimba`, `igea`, `nefertiti`, `stanford-bunny` aus alecjacobson/common-3d-test-models, Flecken 1/3/6 %, Startwerte ab 7000. Kriterium vor dem Bau in diese Datei schreiben (Spock-Vorschlag: „geometrisch gut“ auf gekrümmten Flecken mindestens doppelt so oft wie 0.3.1, 0 verschwiegene, kein Modell schlechter, Entwicklungsmenge nicht schlechter).
