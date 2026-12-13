# meshcut

[English](README.md) | **Deutsch**

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-informational) [![PyPI](https://img.shields.io/pypi/v/kk-meshcut)](https://pypi.org/project/kk-meshcut/) ![tests](https://github.com/CalyieX/meshcut/actions/workflows/ci.yml/badge.svg)

**3D-Netze zerlegen und wieder zusammensetzen, mit Beweis, dass nichts verloren geht.**

![Spot in 8 wasserdichte Teile zerlegt](https://raw.githubusercontent.com/CalyieX/meshcut/main/examples/meshcut_hero.png)

*Modell „Spot“ von Keenan Crane (CC0).*

**Auf einen Blick**

- **Rundlauf mit Beweis:** `split` → `join` ergibt dieselben Dreiecke (SHA-256 über die Dreiecksmenge), `verify` prüft zusätzlich Volumen, Fläche, wasserdicht und Euler-Zahl.
- **Viele Arten zu schneiden:** Ebenen (`x=12.5`, schräg), Gitter (`--grid 2x2x3`), Druckraum (`--max 220x220x250`), Keile um eine Achse (`--wedges 8`) und eine Zuordnungskarte (ein Wert pro Dreieck, z. B. aus einer KI-Segmentierung).
- **Sauber geschnitten:** Neue Eckpunkte entstehen genau **einmal pro Kante** und werden von beiden Seiten geteilt: keine Spalten, keine T-Kreuzungen. Jeder Schnitt bekommt einen Deckel (auch mit Löchern und Inseln).
- **KI als Zulieferer, Beweis bleibt:** `meshcut segment` findet Teile (eingebaut, lokales Modell oder gehosteter Dienst) und benennt sie auf Wunsch (`--names Kopf,Arme,Beine` oder `--prompt "trenne Kopf, Arme, Beine"`). Egal woher die Karte kommt: sie läuft durch denselben Weg, `join` und `verify` bleiben exakt.
- **Ein Satz genügt:** `regions` nummeriert die Elemente eines Modells, `remove` und `swap` entfernen oder ersetzen eines (Loch zu, Material, UV und Normalen bleiben), und eine Prüfzeile sagt, was sich geändert hat und dass der Rest identisch ist. Kein Blender, keine Parameter.
- **Für Agenten gebaut:** MCP-Server (`meshcut serve --mcp`) und HTTP-API (`meshcut serve --http 8765`), beide nur in einem Wurzelordner.
- **Läuft überall:** Windows, Mac, Linux; nur numpy als Abhängigkeit; und [im Browser](https://calyiex.github.io/meshcut/) (auch iPhone), ohne Upload.

Gebaut von K&K AI als Schwesterwerkzeug von [pixelcut](https://github.com/CalyieX/pixelcut) (dort Bilder, hier Netze).

---

[![Unterstützen auf Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/kkwonderland)

## Leitidee

meshcut ist ein KI-Werkzeug mit Harness, kein Modellierprogramm zum Selberklicken. Niemand soll in Blender-Manier stundenlang Löcher flicken, Normalen glätten und Materialien neu zuweisen: Der Assistent nennt das Ziel, meshcut misst am Modell, entscheidet selbst und liefert ein Ergebnis, bei dem man keinen Unterschied zum Original sieht (Schattierung, UV und Materialien bleiben). Jede neue Funktion folgt dem: ein Befehl pro Aufgabe, gute Voreinstellungen statt Parameterlisten, eine Prüfzeile zum Schluss.

## Warum meshcut? Drei Alleinstellungsmerkmale

Stand der Recherche: 10.11.2026. Die Cloud-Dienste (Meshy Auto Split, Tripo) verändern oder erfinden Geometrie (Verstärkung, „Part Completion“) und verlangen ein Bezahlkonto; KI-Modelle (PartField, SAMesh, P3-SAM) liefern nur Labels ohne Schnitt; Slicer-Werkzeuge (PrusaSlicer, Bambu Studio) und Blender schneiden von Hand und beweisen nichts.

1. **Exakter Schnitt mit Beweis.** Neue Eckpunkte genau einmal pro Kante, ein wasserdichter Deckel je Schnitt, das Original-Netz bleibt außerhalb des Schnitts unverändert. Die Teile sind einzeln geschlossen, und `verify` weist es nach (wasserdicht, Euler, Volumen, Fläche, Deckel auf den Ebenen).
2. **Rundlauf bitgenau.** `join` stellt die *ursprünglichen Dreiecke* wieder her; ein SHA-256 über die Dreiecksmenge, ein zweiter über ihre Reihenfolge und ein Hash je Teil belegen es. Bricht das Schreiben mittendrin ab (Fehler, `kill -9`, Stromausfall), bleibt der Ordner entweder ganz alt oder ganz neu; Dateien werden vor dem Umbenennen mit `fsync` gesichert (die Ordnereinträge nur unter Linux/macOS, unter Windows verlässt sich meshcut auf NTFS).
3. **Die Zuordnungskarte als offene Schnittstelle.** Jedes Verfahren, das jedem Dreieck eine Teilnummer gibt, kann meshcut füttern: eingebaut, als Befehl für ein lokales Modell, als gehosteter Dienst. Danach ist es dasselbe wie ein Schnitt: exakt zusammensetzbar und nachprüfbar. So bleibt die KI austauschbar, der Beweis bleibt.

## Installation

```bash
pip install kk-meshcut        # Befehl: meshcut, Python-Modul: kkmeshcut
```

(Der Name `meshcut` auf PyPI gehört einem fremden Projekt, deshalb `kk-meshcut`. Der Befehl heißt trotzdem `meshcut`.)

## Schnellstart

```bash
# Ein Torus, an zwei Ebenen in vier Teile zerlegt, danach wieder zusammengesetzt
meshcut split examples/torus.stl teile --plane x=0 --plane z=0 --verify
meshcut join teile zurueck.obj
```

`--verify` liest die *gespeicherten* Dateien neu ein und meldet:

```
OK     hash        zusammengesetzt 9e2b374f3c40... = Hash der Quelle (float32)
OK     wasserdicht jedes Teil wasserdicht
OK     euler       Euler-Zahl je Teil gerade
OK     volumen     Summe der Teile 19069.6383337, Original 19069.6383337
OK     flaeche     Flaeche ohne Deckel 5501.38007, Original 5501.38007
OK     quelle      Quelldatei 9e2b374f3c40... = Hash in der Begleitdatei
OK     hausdorff   Hausdorff (Eckpunkte, ohne Begleitdatei zusammengesetzt) 0, erlaubt 0.000103
```

## Befehle

| Befehl | Was er tut |
|---|---|
| `meshcut split EIN AUSORDNER ...` | zerlegt ein Netz, schreibt die Teile und `meshcut.json`; `--cap auto` für Netze mit Löchern, `--dowels [N]` setzt Dübellöcher mit Spiel (`--dowel-d`, `--dowel-depth`, `--clearance`, `--depth-clearance`, `--wall`) und einen Stift |
| `meshcut testpiece --out ORDNER [--clearances 0.1,0.15,0.2]` | Probeblock mit Löchern für mehrere Spiele und ein Stift, um die Passung des eigenen Druckers zu finden |
| `meshcut join ORDNER AUS.stl` | setzt die Teile eines Ordners bitgenau wieder zusammen (mit `meshcut.json`) |
| `meshcut join teil1.stl teil2.stl AUS.stl` | ohne Begleitdatei: Näherung (Deckelpaare weg, Dreiecke bleiben fein) |
| `meshcut verify ORDNER [--source ORIGINAL]` | prüft den Rundlauf der gespeicherten Dateien |
| `meshcut segment EIN AUSORDNER [--parts N] [--names a,b,c] [--prompt "…"] [--backend …]` | findet Teile automatisch (und benennt sie), schreibt sie als Zuordnungskarte, prüft den Rundlauf |
| `meshcut regions EIN AUSORDNER` | nummeriert die Elemente (Teile, Objekte, Gruppen, Materialien): `regions.png` mit Nummern, `regions.json` mit Punkt, Rahmen, Fläche, Material |
| `meshcut edit EIN "entferne den Höcker"` | **ein Satz genügt**: meshcut versteht entfernen/ersetzen, wählt Element, Form und alles Weitere selbst und endet mit einem Urteil (siehe unten) |
| `meshcut remove EIN --region N [--filler builtin\|pmp\|command]` | entfernt ein Element, schließt das Loch sauber (Material, UV, Normalen der Umgebung), schreibt `EIN_edit.obj`; `command` ruft einen getrennt installierten Füller auf (z. B. CGAL, `docs/filler_cgal.py`), dessen Ergebnis meshcut prüft |
| `meshcut swap EIN --region N [--shape box\|sphere\|cylinder]` | ersetzt ein Element durch einen Grundkörper gleicher Größe, mit dem Material des Originals |
| `meshcut tools` | alle Befehle als Tool-Definition (JSON-Schema) für KI-Assistenten, aus dem Parser erzeugt |
| `meshcut serve --root ORDNER --mcp` oder `--http PORT` | MCP-Server (stdio) bzw. HTTP-API für Agenten |
| `meshcut info DATEI` | Eckpunkte, Dreiecke, Volumen, Fläche, wasserdicht, Euler-Zahl, Hash |
| `meshcut labels DATEI KARTE.npy --grid 2x2x2` | schreibt eine Zuordnungskarte (Teilnummer pro Dreieck) für ein Gitter |

### Arten zu zerlegen (`split`)

```bash
meshcut split m.stl out --plane x=12.5                  # eine Ebene (x, y oder z = Wert)
meshcut split m.stl out --plane x=0 --plane 1,1,0,4     # mehrere, auch schräg: a,b,c,d  =  a*x+b*y+c*z = d (negativ: --plane=-1,0,0,5)
meshcut split m.stl out --grid 2x2x3                    # Gitter über den Begrenzungsquader, Teilnummer = Zelle
meshcut split m.stl out --max 220x220x250               # so viele gleichmäßige Schnitte, dass jedes Teil in den Druckraum passt
meshcut split m.stl out --wedges 8 --axis z             # 8 Keile um die z-Achse (gerade Zahl; --center 10,5 verschiebt die Achse)
meshcut split m.stl out --labels karte.npy              # Zuordnungsmodus: Geometrie bleibt unverändert
```

Weitere Optionen: `--format stl|obj|ply|3mf|glb` (3MF und GLB legen alle Teile in **eine** Datei), `--no-cap` (ohne Deckel, für offene Netze), `--flip` (Dreiecke umdrehen, wenn das Netz nach innen orientiert ist), `--snap` (siehe unten), `--verify`.

**Zuordnungskarte:** eine Datei (`.npy`, `.json` oder `.csv`) mit **einer ganzen Zahl pro Dreieck** (Teilnummer, Lücken erlaubt, höchstens 1024 Teile). So lassen sich Ergebnisse einer Netz-Segmentierung (z. B. PartField, SAMesh, P3-SAM) verwenden: einfach ihre Dreiecks-Labels als `.npy` speichern. meshcut zeichnet selbst nur Gitter-Karten (`meshcut labels`).

## KI: Teile finden und benennen (`segment`)

```bash
meshcut segment figur.stl teile                                    # Vorgabe auto: getrennte Hüllen -> components, eine Hülle -> eingebautes geometric
meshcut segment figur.stl teile --parts 3 --backend kmeans         # räumliche Gruppen (k-Means, Vorgabe bis 0.3.1), ohne Modell und ohne Netz
meshcut segment figur.stl teile --names Kopf,Rumpf,Beine --format 3mf   # Anzahl und Namen; Namen werden Objektnamen in 3MF/GLB
meshcut segment szene.glb teile --backend components               # eigenständige Hüllen (Gehäuse, lose Teile)
meshcut segment figur.stl teile --prompt "trenne Kopf, Arme, Beine" # Sprachmodell holt die Namen aus dem Satz
```

Das Ergebnis ist **immer eine Zuordnungskarte** (ein Wert pro Dreieck). Teil 0 ist das höchste Teil (z), dann abwärts, damit Namen stabil bleiben. Die Namen stehen in `meshcut.json` (`names`) und werden beim Einlesen streng geprüft (Buchstaben, Ziffern, Leerzeichen, `- . _`, höchstens 64 Zeichen, eindeutig).

| Verfahren (`--backend`) | Quelle | Einrichtung |
|---|---|---|
| `auto` (Vorgabe) | getrennte Hüllen → `components`; sonst `command`, wenn `MESHCUT_SEGMENTER_CMD` gesetzt ist; sonst `geometric`. Findet `geometric` keine (oder nicht die gewünschte Zahl) Teilgrenzen, fällt `auto` auf `kmeans` zurück und sagt das als Hinweis. Die Ausgabe nennt das Verfahren, das lief. Bekannte Lücke: auf Netzen mit nicht-mannigfaltigen Kanten kann `geometric` über 1024 Teile liefern, das wird abgelehnt; dort `--backend kmeans` nehmen. | keine |
| `geometric`, `kmeans`, `components` | eingebaut, deterministisch, nur numpy. `geometric` trennt an Innenknicken über 25° (zu einem Körper verschmolzene Teile); `kmeans` gruppiert nur nach Lage (Etiketten wie 0.3.1) | keine |
| `command` | lokales Modell als Befehl (PartField, SAMesh, eigenes Skript) | `MESHCUT_SEGMENTER_CMD='python mein_modell.py {input} {output} {parts}'` |
| `http` | gehosteter Dienst, der ein GLB annimmt und `{"labels": [...]}` zurückgibt | `MESHCUT_SEGMENT_URL`, `MESHCUT_SEGMENT_KEY` |

Sprachmodell zum Benennen (`--prompt`): `ANTHROPIC_API_KEY` (Modell über `MESHCUT_LLM_MODEL`, Vorgabe `claude-sonnet-5-5`) **oder** ein OpenAI-kompatibler Endpunkt mit `MESHCUT_LLM_URL`, `MESHCUT_LLM_MODEL`, `MESHCUT_LLM_KEY`. Ist `MESHCUT_LLM_URL` gesetzt, gewinnt der Endpunkt; der Anthropic-Schlüssel geht nur an `api.anthropic.com`. Das Modell bekommt nur Namen und Kennzahlen der Teile (Lage, Größe), kein Netz; die Antwort wird geprüft (jeder Name genau einmal, nur bekannte Teile).

**Sicherheit.** Schlüssel kommen nur aus der Umgebung, nie aus Dateien oder Argumenten, und stehen weder in Ausgaben noch in `meshcut.json`. Entfernte Adressen müssen `https` sein (`http` nur für localhost), Weiterleitungen werden nicht befolgt, und was ein eigener Befehl auf stderr schreibt, reicht meshcut nicht weiter. Netzzugriff gibt es nur, wenn Sie ihn einrichten (`http`-Segmentierer, `--prompt`); `--prompt` mit `ANTHROPIC_API_KEY` ruft `api.anthropic.com` auf (oder den https-Endpunkt aus `MESHCUT_ANTHROPIC_URL`, falls Sie ihn setzen; der Schlüssel geht dann dorthin).

**Lizenzen der bekannten Modelle (Stand 10.11.2026, vor dem Einsatz selbst prüfen):** PartField (NVIDIA) nur nicht-kommerziell; P3-SAM/Hunyuan3D-Part (Tencent) gilt laut Lizenz nicht in EU, UK und Südkorea; SAMesh hat keine Lizenzdatei; PartCrafter (MIT) erzeugt Teile aus einem Bild, zerlegt aber kein vorhandenes Netz. meshcut bringt keines davon mit, der Adapter ruft nur an, was Sie selbst eingerichtet haben.

## Mit KI-Assistenten bedienen

meshcut ist dafür gebaut, dass ein KI-Assistent (Claude, ChatGPT, Codex und andere) es steuert: ein Befehl pro Aufgabe, klare Fehlerzeilen, Ergebnisse als Dateien. Sag zum Beispiel:

> „Nimm die Antenne vom Roboter ab und schließ die Stelle sauber.“
> „Ersetze den Knauf durch eine Kugel in derselben Größe, mit demselben Material.“
> „Teil das Modell so, dass es auf mein Druckbett 220 × 220 passt, und prüf, dass nichts fehlt.“

Der Assistent wählt den Befehl (`regions` + `remove`, `regions` + `swap`, `split --max` + `verify`), meshcut führt ihn exakt aus. meshcut selbst versteht keine Sätze, es ist die verlässliche Ausführung dahinter. Das Modellieren von Hand entfällt: der Assistent sagt, was er will, meshcut erledigt Auswahl, Lochschluss, Material, UV und Normalen selbst.

Das Werkzeug für Assistenten (Harness):

- `meshcut regions modell.obj ordner` nummeriert die erkennbaren Elemente: zusammenhängende Teile, Objekte, Gruppen und Materialien (`regions.png` mit Nummern im Bild, `regions.json` mit Punkt, Rahmen, Fläche, Volumen und Material). Der Assistent schaut das Bild an und nennt die Nummer, ohne Koordinaten zu raten; alternativ wählt `--at x,y,z` das kleinste Element an einem Punkt (bei gleich großen gewinnt die kleinere Nummer) und `--name` ein Material, Objekt oder eine Gruppe (auch wenn das Element in der Liste als „Teil N“ steht; passt ein Name auf mehrere Elemente, bricht meshcut ab). Das Bild zeigt eine Ansicht: verdeckte Elemente haben keine Nummer im Bild (`visible: false` in `regions.json`), sie sind trotzdem über Nummer, `--at` oder `--name` wählbar. Mehr als 500 Elemente werden nicht nummeriert; dann wählt `--at` unter den nummerierten das kleinste.
- `meshcut tools` gibt alle Befehle als Tool-Definition (JSON-Schema) aus, die jeder Agent so registrieren kann. Sie wird aus dem Parser erzeugt und bleibt damit immer aktuell. Der MCP-Server und die HTTP-API bieten `regions`, `remove` und `swap` ebenfalls an.
- `remove` und `swap` messen am Modell selbst: Das Loch wird mit einem Ohrenschnitt in der Randebene geschlossen (ohne neue Punkte, jedes Dreieck mit eigener Normale). Folgt die Umgebung einer Wölbung (Kugel, Zylinder, Schale), legt meshcut einen Paraboloid an Rand und ersten Nachbarring und füllt mit Zwischenringen auf dieser Fläche; das greift nur bei einem sternförmigen Rand und einer Wölbung ab 1 % des Lochdurchmessers, eine ebene Fläche bleibt exakt eben. Material und UV-Werte kommen von der Umgebung (die UV der Zwischenringe aus der Lage, am Rand gefittet), die Glättung des Ersatzes kommt aus der Form. Ein Rand, der weder ebene Triangulation noch einen Fächer erlaubt, wird abgewiesen. Ändert sich das Volumen eines einzelnen geschlossenen Körpers um mehr als 2 %, nennt der Bericht die Zahl. Folgt der Rand einer Kugel (Kappen bis zur Halbkugel), wird die Füllung eine Kugelkappe; sonst gilt ein Paraboloid, und ragt dessen Wölbung über 15 % des Lochdurchmessers, bleibt die Füllung flach, statt eine Spitze ins Leere zu setzen. Ein Loch mit nicht ebenem, aber triangulierbarem Rand (etwa ein Fenster von 180° in einem Rohr) wird flach gefüllt und meshcut sagt das ausdrücklich dazu (`Hinweis`); auch bei `swap` ohne `--shape` meldet es, wenn keine Form gut passt (Abweichung über 0,15 der Diagonale). Liegt das Loch auf einer UV-Naht, bekommen die neuen Ecken fortlaufende UV-Werte (z. B. 1,02 statt 0,02), die Textur muss dafür wiederholen. Der Ersatz hat die Größe des Originals mal `--scale` (0,01 bis 100); ohne Material im Original bleibt er ohne Material (`usemtl off`). Der Assistent muss keine Parameter mitliefern (`--shape`, `--axis`, `--scale`, `--material` sind nur Feinschliff).
- Bei `swap` ohne `--shape` rechnet meshcut alle Kandidaten (Quader, Kugel, Zylinder je Achse), misst bei jedem den Abstand zum Original in beide Richtungen und nimmt den besten; die Zeile „Kandidaten verglichen“ zeigt die Werte. Beim Lochschluss wird ein Ohrenschnitt mit Splittern gegen einen Fächer vom Mittelpunkt abgewogen.
- Der Messprüfstand `bench/edit_bench.py` baut Netze mit bekannter Wahrheit (Platte und Kugel mit Höcker, rechteckig und C-förmig, freie Teile zum Ersetzen), entfernt/ersetzt und misst Außenbereich, offene Kanten, Abweichung, Fläche, Normalen, UV, Windung, Dreiecksgüte und Doppellauf, in fünf Maßstäben von 1e-9 bis 1e9. Die Schwellen stehen im Kopf der Datei und wurden vor dem Messen festgelegt; eine nachträgliche Lockerung ist dort ausgewiesen.
- Am Ende steht eine Prüfzeile: „von 24 Dreiecken 2 entfernt, 2 neu dazugekommen; die übrigen 22 sind unverändert (Eckpunkt, UV, Normale, Material verglichen)“. Meshcut liest dafür die geschriebene Datei zurück, vergleicht jede unberührte Fläche und prüft bei den neuen Flächen Material, Zahl und endliche Koordinaten; die Zahlen in der Zeile stammen aus dieser Datei. Stimmt etwas nicht, bricht es ab und entfernt die Ausgabe. Die Prüfung belegt nicht, dass das Ergebnis schön aussieht; die Deckel sind einfache Dreiecke, kein Remeshing. Bearbeitet werden höchstens 500 000 Flächen (größere Netze vorher mit `split` teilen).

OBJ wird vollständig mitgeführt (Material, UV, Normalen, Objekt- und Gruppennamen, Glättungsgruppen, `mtllib` wird mitkopiert). STL, PLY, 3MF und GLB werden hier nur mit Geometrie geschrieben (Farben, Materialien, UV gehen verloren); dort prüft meshcut Dreieckszahl und Koordinaten, und die Prüfzeile sagt es. Die Eingabedatei wird nie überschrieben.

## Für Agenten: MCP und HTTP

```bash
meshcut serve --root ./arbeit --mcp          # MCP über stdin/stdout (Claude, Codex u. a.)
MESHCUT_TOKEN=geheim meshcut serve --root ./arbeit --http 8765
```

Werkzeuge: `info`, `split`, `segment`, `join`, `verify`, `regions`, `remove`, `swap` (Schema über `tools/list` bzw. `GET /v1/tools`). Dateien werden nur unterhalb von `--root` gelesen und geschrieben, auch nicht über Links oder `..`. Die HTTP-API bindet an `127.0.0.1`; ohne `MESHCUT_TOKEN` nimmt sie nur Anfragen mit `Host: localhost` und `Content-Type: application/json` an (Schutz vor Angriffen aus dem Browser). Eine andere Adresse (`--host`) geht nur mit Schlüssel (Bearer).

```bash
curl -s -H "Authorization: Bearer geheim" -H "Content-Type: application/json" \
  -d '{"input":"figur.stl","outdir":"teile","parts":3}' http://127.0.0.1:8765/v1/segment
```

## Ein Satz, ein Urteil

```text
$ meshcut edit kugel.obj "entferne das rote Teil"
Verstanden: entfernen, Element nach der Beschreibung 'rote'.
Entfernt: Region 2 (bump, 72 Dreiecke) entfernt.
Loch geschlossen (1 Rand), Material und UV der Umgebung uebernommen.
Pruefung (aus der geschriebenen Datei): von 2592 Dreiecken 72 entfernt, 120 neu dazugekommen; die uebrigen 2520 sind unveraendert (Eckpunkt, UV, Normale, Material verglichen).
Geschrieben: kugel_edit.obj
Knick am Fuellrand (am Ergebnis gemessen): im Mittel 7.5 Grad, hoechstens 11.3 Grad an 24 Randkanten.
verdict: ok
```

Beim Bearbeiten (`edit`, `remove`, `swap`) gilt: Der Nutzer sagt, was passieren soll; meshcut wählt Element, Form und Füllung selbst, prüft das Ergebnis **am fertigen Ergebnis** und sagt in der letzten Zeile ehrlich, ob es sich darauf verlassen würde:

| Zeile | Bedeutung | Exit-Code |
|---|---|---|
| `verdict: ok` | Loch zu, kein sichtbarer Knick am Rand, nichts Auffälliges | 0 |
| `verdict: unsicher - <Grund>` | Datei ist geschrieben, aber meshcut würde hinschauen (Grund in Klartext) | 0 |
| `verdict: nicht ok - <Grund>` | Datei ist geschrieben, aber ein Fehler ist sicher (z. B. das Loch ist nicht ganz zu, die Fläche knickt stark ab) | **2** |

`--json` gibt dasselbe als ein Objekt aus (`verdict`, `grund`, `knick_mittel_grad`, `offene_kanten_nachher`, ...). Die Python-Funktionen und der Dienst liefern `verdict` und `reason` mit; ein „nicht ok“ ist dort ein Ergebnis, kein Ausnahmefehler. Das Element wählt man mit `--region N`, `--name NAME` oder `--was "das rote Teil"` / `"das größte"` / `"Teil 7"` (Name auch als Teilwort, Material, deutsche Farbwörter). Die Schwellen stehen in [`bench/OK_SCHWELLEN.md`](bench/OK_SCHWELLEN.md) und wurden vor dem ersten Messlauf festgelegt; Nachträge sind dort mit Datum und Grund eingetragen.

Das Urteil ist „unsicher“, wenn eine dieser Grenzen berührt wird (je Grenze ein Test): Knick am Füllrand über 25° im Mittel (über 60°: „nicht ok“) · Volumen über 20 % anders · entfernte Fläche über 30 % des Modells (Inhalt müsste erfunden werden) · zwei oder mehr getrennte Löcher · flache Füllung auf Wölbung · Loch ab 2 % der Oberfläche in gewölbter Umgebung (Mitte geschätzt) · keine Grundform passt (`swap`) · Material-Tippfehler · Farben/Material/UV gehen im Zielformat verloren (alles außer OBJ) · Kanten mit mehr als zwei Flächen (nicht mannigfaltig). Neue offene Kanten sind immer „nicht ok“.

**Wie gut ist das auf echten Modellen?** `bench/real_bench.py` stanzt aus 11 frei verfügbaren Fremdmodellen (alecjacobson/common-3d-test-models) je einen Fleck von 1, 3 und 6 % der Dreiecke und vergleicht mit dem Original (Abweichung ≤ 2 % der Diagonale, mittlerer Normalenwinkel ≤ 30°). Stand 17.11.2026, 33 Fälle: **30 % „ok“ und wirklich gut (95 %-Intervall 17–47 %) bei 0 verschwiegenen Fehlern; 33 von 33 bestanden (gut oder gemeldet; Intervall 90–100 %).** Davon sind 6 Fälle trivial (Fleck exakt eben, Modelle alligator und woody): **auf gekrümmten Flächen sind es nur 4 von 27 = 15 % (Intervall 6–32 %), das ist die ehrliche Hauptzahl.** Eine Gegenprobe mit neuen Zufallsstartwerten und dem Stanford-Bunny (Spock, 36 Fälle) bestätigt 0 verschwiegene Fehler. Die Prüfmenge ist nicht blind: die Regel unten wurde an denselben Modellen abgeleitet; eine nie benutzte Prüfmenge fehlt noch. Das Ziel von 85 % „ok“ ist **nicht erreicht**: meshcut meldet bei gewölbten Modellen lieber „unsicher“, als still etwas Geschätztes als gut auszugeben. Der Weg dorthin (alter Füller: 27 % ok, 3 verschwiegene Fehler; glatter Füller ohne neue Regel: 7 verschwiegene) steht in `bench/REAL_RESULTS*.md`. Die Regel „Loch ab 2 % in gewölbter Umgebung“ stammt aus diesen Messwerten (an 6 Modellen angepasst, an 5 anderen geprüft); sie ist im Nachtrag von `bench/OK_SCHWELLEN.md` offen ausgewiesen.

## Was genau garantiert wird

Zwei Stufen, die man nicht vermischen darf:

**Zuordnungsmodus.** Die Eckpunkte und Dreiecke bleiben unverändert, es werden nur Dreiecke auf Teile verteilt. Setzt man die Teile wieder zusammen, kommt dieselbe Dreiecksmenge heraus: gleicher SHA-256, **bitgenau**.

**Schnittmodus.** Dreiecke werden an Ebenen zerlegt. Der Rundlauf ist trotzdem exakt, weil meshcut in `meshcut.json` für jedes Teildreieck die Nummer seines Quelldreiecks und für jedes zerschnittene Dreieck dessen Original-Koordinaten (64 Bit) speichert. `join` entfernt die Deckel und setzt die Original-Dreiecke wieder ein; der Hash stimmt mit dem der Quelle überein. Ohne Begleitdatei bleibt die Geometrie gleich (Hausdorff-Abstand ~ Rundungsfehler), nur die Dreiecke bleiben so fein, wie der Schnitt sie gemacht hat.

**Dateiformat und Genauigkeit.** STL und GLB speichern 32 Bit: der Hash wird dann nach Rundung auf float32 gebildet (steht in `meshcut.json` als `precision`). Wer **wirklich 64 Bit** will, nimmt `--format obj` oder `3mf` (Text mit 17 Stellen, ohne Verlust).

**Rundlauf-Kriterien des Schnittmodus** (alle in `verify`):
- **Teile unverändert:** jede Teildatei hat denselben Hash wie beim Schreiben (Fragmente und Deckel eingeschlossen). Verschobene, beschädigte oder ausgetauschte Teile fallen sofort auf, auch ohne `--source`.
- **Deckel auf den Schnittebenen:** jedes Deckel-Dreieck liegt mit allen drei Ecken auf einer der in `meshcut.json` gespeicherten Ebenen. Ein Schnitt an der falschen Stelle fällt auf.
- Volumen aller Teile = Volumen des Originals, Fläche ohne Deckel = Originalfläche, jedes Teil wasserdicht (jede Kante genau zweimal, gegenläufig), Euler-Zahl gerade, Hash gleich.
- Mit `--source`: Hash der Quelldatei und Hausdorff-Abstand der ohne Begleitdatei zusammengesetzten Teile. Bei großen Netzen prüft der Hausdorff-Abstand eine **Stichprobe** der Eckpunkte (steht dann im Text); die Sicherheit kommt aus den Hashes, der Hausdorff-Abstand ist eine zusätzliche, unabhängige Gegenprobe.

Erlaubt sind 1e-9 relativ bei 64 Bit und 1e-4 bei 32 Bit; bei STL/GLB weit vom Ursprung kommt die float32-Rundung der Koordinaten dazu.

**Einheiten.** 3MF-Dateien werden beim Einlesen nach Millimeter umgerechnet (`inch`, `centimeter`, `meter`, `micron`, `foot`); meshcut schreibt 3MF immer in Millimeter. Die Größe in der Welt bleibt gleich, nur die Zahlen ändern sich.

**Abbruch beim Schreiben.** `split` ersetzt einen Ausgabeordner als Ganzes: Fehler und Ausnahmen rollen zurück, und auch nach einem harten Abbruch (Stromausfall, `kill -9`) legt ein Journal im versteckten `.meshcut_…`-Ordner fest, was passiert: Der nächste Aufruf von `split` auf diesen Ordner stellt den alten Satz wieder her (oder schließt ein fertiges Ersetzen ab) und meldet das auf stderr. `join` und `verify` räumen nur eigene Reste (Marker `.meshcut-staging` oder Journal, keine Links) auf, die älter als zehn Minuten sind, damit sie einen gerade laufenden `split` in einem anderen Prozess nicht stören. Zwei `split` gleichzeitig in denselben Ordner sind nicht vorgesehen (innerhalb des Dienstes sorgt eine Sperre dafür, dass immer nur ein Werkzeug läuft).

### Wie geschnitten wird

1. Jeder Eckpunkt bekommt ein Vorzeichen zur Ebene (davor / dahinter / auf der Ebene). Weil das Vorzeichen pro Eckpunkt feststeht, entscheiden beide Dreiecke an einer Kante gleich.
2. Je Kante, die die Ebene kreuzt, entsteht **genau ein** neuer Eckpunkt (Endpunkte sortiert, `p = a + t·(b−a)`, `t = da/(da−db)`), beide Seiten verweisen darauf.
3. Der Rand jedes Teils liegt danach in der Ebene. Daraus entstehen geschlossene Umrisse; Außenumrisse und Löcher werden erkannt, Löcher über Brückenkanten angebunden, die Fläche mit Ohrenschnitt trianguliert. Alle Randpunkte bleiben erhalten, deshalb schließt der Deckel ohne Spalt.
4. Der Deckel des einen Teils ist das gespiegelte Gegenstück des anderen. Bei mehreren Ebenen werden auch Deckel weiter zerschnitten und bleiben dabei Paare.
5. **Dreiecke, die in der Ebene liegen**, gehören zu der Seite, hinter der das Material liegt. Flächenlose Dreiecke in der Ebene gehen auf die Seite ihrer Nachbarn.
6. `--snap` (Standard 1e-12): Eckpunkte, die nur um Rundungsrauschen neben der Ebene liegen (z. B. `cos(90°)` bei einer Kugel), gelten als *auf* der Ebene. Das verschiebt keinen Eckpunkt, es vermeidet nur Haarrisse-Dreiecke. `--snap 0` nimmt das exakte Vorzeichen.

## Python

```python
import kkmeshcut as mc

side = mc.split("examples/torus.stl", "teile", plane=["x=0", "z=0"], verify=True)   # dict aus meshcut.json
mc.join("teile", "zurueck.obj")
r = mc.verify("teile", source="examples/torus.stl")      # {'ok': True, 'checks': [...], ...}
print(mc.info("examples/torus.stl")["volume"])

mc.regions("figur.obj", "nummern")                          # nummern/regions.png + regions.json
r = mc.swap("figur.obj", region=3, shape="sphere")          # {'output': 'figur_edit.obj', 'text': '... Pruefung: ...'}
mc.remove("figur.obj", name="Antenne", out="ohne.obj")
```

Die Schnittstelle führt dieselben Befehle aus wie die Kommandozeile (gleiche Optionen mit Unterstrich: `no_cap=True`), schweigt auf stdout und stderr und wirft `mc.MeshcutError` statt das Programm zu beenden. Tiefer unten liegen `Mesh`, `split_planes`, `split_labels`, `triangle_hash`, `mesh_stats` für eigene Abläufe mit numpy-Arrays.

## Im Browser

**[calyiex.github.io/meshcut](https://calyiex.github.io/meshcut/)** – derselbe Kern läuft in Pyodide/WebAssembly, nichts wird hochgeladen. Datei wählen, Schnitt einstellen, Teile als ZIP speichern; zum Zusammensetzen alle Teile samt `meshcut.json` wieder auswählen. Bis 40 MB je Datei. Bei jedem Commit prüft das CI die Seite in WebKit (Safari/iPhone-Engine), Chromium und Firefox: Zerlegen und Zusammensetzen im Browser müssen den Hash der Quelle ergeben.

## Grenzen (ehrlich)

- **`split`, `join`, `segment` behandeln nur Geometrie.** UV-Koordinaten, Farben, Normalen und Materialien werden dort nicht übernommen; Texturen und Vertexfarben bleiben also nicht erhalten. (`regions`, `remove` und `swap` führen sie in OBJ mit, siehe unten.) Eckpunkte mit gleichen Koordinaten werden beim Einlesen verschmolzen (GLB-Nähte, STL-Dreiecksuppe).
- **Deckel brauchen ein wasserdichtes, nach außen orientiertes Netz.** Sonst bricht `split` mit einer klaren Meldung ab (`--no-cap` schneidet trotzdem, `--flip` dreht die Orientierung).
- **Keile nur in gerader Zahl.** Ungerade Keilzahlen bräuchten Halbebenen.
- **Stifte und Passungen:** `split --dowels` setzt runde Dübellöcher mit Spiel, nur bei genau einer Ebene (keine Zapfen, keine Schwalbenschwänze); ein Loch ohne Platz für die Wand wird weggelassen und gemeldet. Am echten Druck noch ungeprüft. Keine Bearbeitung mehrerer Objekte einer Datei auf einmal (3MF/GLB mit mehreren Objekten werden als ein Netz gelesen). manifold3d wird nur in den Tests als unabhängige Gegenprobe benutzt (Volumen der Teile gegen `split_by_plane`), nicht zur Laufzeit.
- **Triangulierung der Deckel** ist gültig und deckungsgleich, aber nicht „schön“: Ohrenschnitt erzeugt gern lange schmale Dreiecke. Für den Druck unkritisch, für Simulation ungeeignet. Läuft der Ohrenschnitt in einen Notfall (Punkte exakt aufeinander), meldet `split` das.
- **Bearbeiten (`remove`/`swap`) – bekannte Lücken:** Texturen in Unterordnern werden bei `--out` in einen anderen Ordner nicht mitkopiert (nur die `.mtl`); OBJ-Eingaben in UTF-16 oder mit Zeilenfortsetzung `\` werden abgelehnt; Vertexfarben (`v x y z r g b`) bekommen für neue Eckpunkte keine Farbe; eine Füllung, die weder einer Kugel noch einem flachen Paraboloid folgt (z. B. eine hohe Spitze), bleibt flach und verkleinert das Volumen ohne eigenen Hinweis; sehr große Netze (100 000+ Dreiecke) brauchen Sekunden, weil die Bearbeitung Python-Schleifen nutzt; Koordinaten jenseits von etwa 1e76 bricht `remove` mit einer Meldung zum Zahlenbereich ab.
- **Löcher mit mindestens 12 Randpunkten und nicht ebenem Rand** (oder in gewölbter Umgebung) füllt `remove`/`swap` seit 0.3 glatt: Dreiecke kleinster Fläche im Raum, verfeinert auf die Kantenlänge des Rands, dann so verschoben, dass die Fläche ohne Krümmungssprung an Rand und ersten Nachbarring anschließt. Das ist eine Schätzung ohne Wissen über das Original; sie ist auf organischen Modellen oft gut (siehe Fremdmodelle oben), bei Kanten und scharfen Formen (CAD-Teile) nicht. Kleinere Löcher bleiben bei Ohrenschnitt oder Fächer. Die Dreiecke der glatten Füllung sind nicht „schön“ (lange schmale möglich).
- **Form der Füllung ist eine Näherung.** Auf einer echten Kugel mit glattem Rand folgt sie der Kugel (Kappen bis zur Halbkugel; bei zackigem Rand, etwa einer Auswahl per Schwerpunkt, fällt sie auf eine flache Füllung zurück und der Bericht sagt das, Beispiel −17 % bei 65°); sonst gilt ein Paraboloid durch Rand und ersten Ring, der Ellipsoide bis rund 9 % Volumen überschießen kann und bis 0,14 der Kugelgröße neben der Fläche liegen darf. Eine Halbkugel-Kappe liegt zwar auf der Kugel, verliert aber durch die feste Dichte (unten) rund 6 % Volumen. Bei mehr als 2 % Volumenänderung nennt der Bericht die Zahl; darunter schweigt er. Der Hinweis rechnet mit dem Betrag des Volumens und gilt nur für einen einzelnen geschlossenen Körper; bei Koordinaten jenseits von etwa 1e100 oder unter 1e-100 fehlt er. Die Füllung hat eine feste Dichte (rund 240 Dreiecke), bei sehr großen Kappen wird sie grob. Zufällig gezackte Ränder werden oft abgelehnt (Selbstprüfung, „zu verwickelt“), nicht falsch gefüllt; auf der Testmatrix mit Ellipsoiden und Kugeln waren es rund 40 %. `swap` ersetzt ein Element durch den besten Grundkörper und meldet erst ab einer Abweichung von 0,15 der Diagonale, dass er nur grob passt.
- **Geschwindigkeit.** Der Kern ist numpy; die Deckel-Triangulierung ist Python. Gemessen: `split` mit einer Ebene auf rund 100 000 Dreiecken etwa 5 Sekunden (mit Schreiben und Prüfungen), ein Gitter 3×3×3 etwa 18 Sekunden; Deckel mit mehreren tausend Randpunkten brauchen Sekunden. `remove` braucht auf 100 000 Dreiecken rund 10 Sekunden.
- **Ebene durch einen konkaven Eckpunkt oder eine Kante des Netzes:** berühren sich die Teile danach an einer Kante, ist ein Teil nicht wasserdicht. `split` meldet das („Teil … ist nicht wasserdicht“), `verify` ebenfalls.
- **Zielformat mit 32 Bit (STL, GLB):** liegt eine Ebene weniger als etwa 5e-7 der Netzgröße neben einem Eckpunktring, würden Eckpunkte des Deckels beim Runden mit denen des Netzes zusammenfallen. `split` erkennt das (Test auf den gerundeten Teilen) und zählt solche Eckpunkte dann als auf der Ebene; liegt das Netz weit vom Ursprung (gröbere 32-Bit-Schritte), wächst die Schwelle mit dem Abstand; hilft das nicht (auch bei eigenem `--snap`), verweigert `split` und schreibt nichts Kaputtes. Sind die 32-Bit-Schritte grob im Verhältnis zur Netzgröße (über 1e-4), nennt `split` das in einem Hinweis; Schnittflächen und Summen weichen dann messbar ab. Die Hinweise stehen auch in der Rückgabe von `meshcut.split()` und `warnings` im Dienst (nicht in `meshcut.json`); `verify` erlaubt für Volumen und Fläche dann den Rundungsfehler der Quelle. Mit eigenem `--snap` gilt Ihr Wert unverändert und `--verify` zeigt dann, ob die Dateien halten.
- **Eine Ebene mit negativer erster Zahl** (`--plane -0.55,-0.43,0.72,4.1`) liest argparse als Option; mit `--plane=-0.55,-0.43,0.72,4.1` geht es.
- **Weit vom Ursprung:** bei einem Netz, das um mehr als etwa das 1e5-fache seiner Größe vom Ursprung entfernt liegt, scheitern in `verify` Volumen und Fläche (und bei noch größerem Abstand die Wasserdichtheit) auch bei Formaten mit 64 Bit; die Rechnung verliert dort Stellen. `verify` meldet das laut, es bleibt kein stiller Fehler. Das Netz vorher zum Ursprung verschieben.
- **Die Reihenfolge der Dreiecke in einer Teildatei gehört zum Beweis.** Die Deckel stehen am Ende der Datei; schreibt ein anderes Programm (Slicer, Mesh-Editor) eine Teildatei mit denselben Dreiecken in anderer Reihenfolge neu, schlagen `ebenen`, `hash`, `reihenfolge` und `flaeche` an, obwohl die Geometrie gleich ist. Dann `join` ohne Ordner (aus den Dateien, Näherung) oder die Teile unverändert lassen.
- **`--flip` und der Rundlauf-Beweis.** `--flip` dreht die Dreiecke vor dem Teilen; `meshcut.json` und `join` gelten für das gedrehte Netz. Ein `verify --source` gegen die ursprüngliche Datei zeigt darum Abweichungen bei Quelle und Reihenfolge. `split` sagt das beim Start.
- **3MF mit 64 Bit.** meshcut schreibt 3MF mit float64 (Hash bitgenau); manche Slicer lesen 3MF als float32, dann gilt der bitgenaue Rundlauf nur für meshcut selbst.
- **32-Bit-Dateien und Topologie.** Bei STL/GLB können nahe beieinanderliegende Schnittpunkte beim Runden auf float32 zusammenfallen; dann meldet `verify` eventuell `wasserdicht`, obwohl der 64-Bit-Satz in Ordnung wäre. Wer das nicht will, nimmt `--format obj`, `ply` oder `3mf`.
- **Die Begleitdatei ist keine Signatur.** Die Hashes in `meshcut.json` belegen, dass nichts zufällig oder unbemerkt verloren ging oder vertauscht wurde. Wer die Teile *und* `meshcut.json` absichtlich zusammen umschreibt und alle Zahlen neu rechnet, erzeugt einen in sich stimmigen Satz, den `verify` ohne Quelle nicht von einem echten unterscheidet. Für Echtheit gegenüber Dritten: `verify --source ORIGINAL` mit der Originaldatei oder den Hash der Quelle (`source_hash`) getrennt aufbewahren.
- **Dienst: ein Werkzeug zur Zeit.** Ein Aufruf über MCP/HTTP hält die Sperre, bis er fertig ist, und der HTTP-Dienst hat keine Obergrenze für gleichzeitige Verbindungen (er ist für Vertrauenswürdige gedacht, nicht fürs offene Netz); ein eigener Segmentierungsbefehl darf bis zu einer Stunde laufen. Wer den Dienst teilt, schaltet ihn mit `MESHCUT_TOKEN` ab und lässt nur Vertrauenswürdige heran: jeder Aufrufer kann den eingerichteten Befehl oder das Sprachmodell (Kosten) auslösen.
- **Eingelesene Dateien sind begrenzt** (Schutz vor Dateien, die klein sind und sich beim Auflösen vervielfachen): höchstens 10 Millionen Dreiecke nach dem Auflösen aller Instanzen (GLB-Knoten, 3MF-Komponenten), 100 000 Knoten-/Komponentenbesuche, 128 MiB entpackte 3MF-Modelldatei, 5000 Ecken je Fläche und ein Arbeitsbudget für alle Flächen mit mehr als drei Ecken (Vierecke zählen ebenfalls; konvexe Vierecke gehen einen schnellen Weg, alles andere kostet mehr). Das ist ein Deckel gegen Hänger, kein Speicherschutz: 10 Millionen Dreiecke brauchen mehrere GB Arbeitsspeicher, 3MF-Dateien etwa das 20-fache der XML-Größe. Wer meshcut als Dienst für Fremde betreibt, begrenzt zusätzlich Speicher und Laufzeit des Prozesses selbst.
- **Sehr große Koordinaten.** Weit vom Ursprung (ab etwa dem 1e8-fachen der Netzgröße) geht in 64 Bit die Auflösung aus; in STL/GLB (32 Bit) schon ab etwa dem 1e5-fachen. Vorher das Netz in die Nähe des Ursprungs verschieben.
- **Bearbeiten (`remove`, `swap`) ist kein exakter Schnitt.** Es gibt keinen Rundlauf-Beweis wie bei `split`; stattdessen liest meshcut die geschriebene Datei zurück und belegt, dass jede unberührte Fläche (Eckpunkt-, UV-, Normalen- und Materialtext, Reihenfolge) unverändert ist, und prüft, dass keine neue Fläche gegenläufig auf einer vorhandenen liegt (gerichtete Doppelkanten). Das Schließen eines Lochs und der Ersatz sind eine gute, keine perfekte Wahl: ebene und konkave Ränder werden mit einem Ohrenschnitt aus Randpunkten gefüllt (bei konkaven Löchern auf gewölbter Fläche bleibt der Deckel flach: im Prüfstand verliert er dort etwa 8 % Fläche), sternförmige Löcher auf gewölbter Fläche folgen der Wölbung; Inseln im Loch (ein behaltenes Dreieck mitten im Rand) werden nicht erkannt; als Ersatz gibt es Quader, Zylinder und Kugel in der Größe des Originals (keine Nachbildung der Form, keine Textur-Neuberechnung, die UV nehmen den Bereich des Originals). Fehlen dem Modell UV oder Normalen, schreibt meshcut auch keine.
- **Elemente heißen nach Reihenfolge.** Die Nummern aus `regions` gelten für genau diese Datei in ihrem jetzigen Zustand; nach einer Bearbeitung neu nummerieren. Als Elemente zählen zusammenhängende Teile (über gleiche Eckpunktlage, UV-Nähte trennen nichts), Objekte, Gruppen und Materialien; Elemente, die dieselben Flächen haben wie ein früheres, stehen nicht doppelt da. Linien und Punkte (`l`, `p`) eines OBJ werden nicht übernommen (meshcut sagt es).
- **Die eingebauten Verfahren sind einfach.** `kmeans` teilt nach Lage, nicht nach Bedeutung; für echte Teilerkennung (Arm, Griff, Rad) braucht es ein Modell über `command` oder `http`. Das ist beabsichtigt: meshcut garantiert, was nach der Karte kommt, nicht die Qualität der Karte.
- **Höchstens 1024 Teile** (`--grid`, `--max`): wird vor dem Schneiden geprüft.
- Nichtmanifold-Eckpunkte, an denen sich zwei Teile nur in einem Punkt berühren, sind erlaubt; `verify` zählt sie für die Euler-Zahl getrennt.

## Entwicklung

```bash
pip install -e ".[check]"     # pytest, hypothesis, trimesh, manifold3d (Gegenproben)
python -m pytest -q tests
MESHCUT_EXAMPLES=300 python -m pytest -q tests/test_property.py     # gründlicher
```

Die Tests prüfen unter anderem (Befunde aus den Prüfrunden stehen in `tests/test_review.py`, auch der harte Abbruch mit `os._exit`): Zufallsebenen, Ebenen durch Eckpunkte/Kanten/Flächen (hypothesis), Dreiecke in der Ebene, Keile um eine Achse, Torus/Hohlkugel (Löcher und Inseln im Deckel), alle fünf Formate, Absturz-Injektion beim Schreiben, Fremddateien im Ausgabeordner und den Vergleich mit trimesh und manifold3d. Dazu kommt ein Mutationstest (371 absichtlich eingebaute Fehler in Kern, Bearbeitung (159 davon), KI-Schicht und Dienst, jeder wird von den Tests bemerkt; `python tests/mutate.py`) sowie Tests für KI-Adapter (lokale Fake-Dienste), MCP und HTTP-API. Die Browser-Version liegt als Kopie in `docs/kkmeshcut.py`; ein Test stellt sicher, dass beide Dateien gleich sind.

Lizenz: MIT, © K&K AI.
