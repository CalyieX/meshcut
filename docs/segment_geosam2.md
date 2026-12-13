# GeoSAM2 als Segmentierer für `meshcut segment` (Rezept)

Stand 13.12.2026, GeoSAM2 Commit b5de23c6 (VAST-AI-Research/GeoSAM2, Apache-2.0). meshcut enthält **keinen** Modellcode; GeoSAM2 läuft getrennt und wird über die Befehls-Schnittstelle angebunden. **Ungeprüft:** auf unseren Rechnern nicht ausgeführt (braucht Linux mit CUDA-GPU und Blender 4).

## Was GeoSAM2 kann und was nicht
- GeoSAM2 zerlegt ein Netz **ab einer Startmaske**: ein Klick oder eine 2D-Maske in einer der 12 gerenderten Ansichten. Einen Automatik-Modus gibt es nicht (`inference.py`: `--mask-root` ist „deprecated: automatic mask discovery is disabled“). Ein Mensch oder ein anderes Programm muss die Startmaske liefern.
- Deshalb ist GeoSAM2 nicht Teil von `--backend auto`; `auto` nimmt es nur, wenn du es ausdrücklich als Befehl setzt.

## Ablauf (laut README von GeoSAM2)
1. Ansichten rendern: `blender -b -P geosam2_render.py -- <netz>` (12 Ansichten, Positions-Karten).
2. Startmaske aus einem Klick: `python single_view_point_prompt_infer.py …` (Ansicht und Pixel angeben).
3. Zerlegen: `python inference.py --mask-path <maske> --mask-view <ansicht> …`; Ergebnis im Ordner `exp/inference_results/<name>/`.

## Anbindung an meshcut
`MESHCUT_SEGMENTER_CMD` bekommt ein eigenes Hüllskript, das die drei Schritte ausführt und das Ergebnis im meshcut-Vertrag ablegt:

```
MESHCUT_SEGMENTER_CMD="python geosam2_huelle.py --mesh {input} --out {output} --out-mesh {output_mesh}"
meshcut segment teil.obj ordner --backend command
```

Vertrag (siehe `kkmeshcut_ai.CommandSegmenter`):
- `{input}`: das Netz als OBJ, Dreiecke in meshcut-Reihenfolge.
- `{output}`: Karte mit einem ganzzahligen Etikett je Dreieck (`.npy`, `.json` oder `.csv`).
- `{output_mesh}` (nur wenn das Modell ein eigenes, umvernetztes Netz liefert): dieses Netz; dann bezieht sich `{output}` auf dessen Dreiecke. meshcut überträgt die Karte über den nächsten Dreiecksschwerpunkt und nennt die **Trefferquote** (Flächenanteil, dessen Gegenstück näher als 1 % der Diagonale liegt). Unter 95 % lehnt meshcut ab.
- meshcut prüft jede Karte (`validate_labels`: Länge, ganze Zahlen, keine negativen Werte) und schreibt die Teile so, dass `join` das Original bitgleich ergibt.

## Offen
Das Hüllskript `geosam2_huelle.py` ist nicht beigelegt: In welcher Form `inference.py` die Etiketten je Fläche ablegt (exportiertes Netz mit Farben oder eigene Datei), lässt sich ohne GPU-Lauf nicht sicher sagen. Prüfschritt: einmal Schritt 1 bis 3 auf einem GPU-Rechner laufen lassen und den Inhalt von `exp/inference_results/<name>/` ansehen.
