# Disziplin C – Ebenenschnitt und Dübel: eingefrorene Regeln (13.12.2026, vor Schritt 1)

Grundlage: Plan Abschnitt 1.1/1.4. Prüfstand `bench/ki/run_cut.py`, Auswertung `bench/ki/report.py cut`. Kein Ergebnis der blinden Menge liegt vor.

## C1 Robustheit des Schnitts
- **Menge C-blind:** 100 Netze aus `corpus_manifest.json` (Thingi10K PD/CC0/CC BY, Keenan Crane CC0; geschlossen, mannigfaltig, eine Hülle, 2 000–100 000 Dreiecke). Prüfsumme der Liste: `3994ae871ecdff1f4368961d84b5c36bae89af6389a6b4c4d5d0d4f4be8348a2`. Entwicklung C-dev (20): `f07f29dc44772b1a0ef9c3c194f9698e85e354d95518182eb8a080bf7897fce7`.
- Je Netz drei Ebenen aus Startwert 80000 + Index (Normale zufällig, durch den Schwerpunkt ± 25 % der Ausdehnung). Die **letzten 30** Netze der Liste bekommen ein kleines Loch (1-Ring eines Eckpunkts, Abstand zu allen drei Ebenen ≥ 10 % der Diagonale, Startwert 80500 + Index) = 90 Schnitte an offenen Netzen.
- **Erfolg je Schnitt:** zwei Teile geliefert UND offene Kanten aller Teile zusammen ≤ offene Kanten der Eingabe (geschlossenes Netz: beide Teile wasserdicht; Netz mit Loch: nur das alte Loch bleibt offen) UND |Σ Volumen der Teile − Volumen| ≤ 1e-9 relativ (vorzeichenbehaftet, Teile als OBJ/float64). Für meshcut zusätzlich: `join` ergibt die Dreiecksfolge bitgleich UND ein offenes Teil wird in der Ausgabe gemeldet.
- Gegner: trimesh `slice_plane(cap=True)` (beide Seiten), manifold3d `split_by_plane` (Mesh64). PrusaSlicer `--cut Z`: nicht gemessen (nicht installiert, AGPL; nur Nebenvergleich im Plan).
- **Regel:** bester Gegner = höchste Erfolgsquote auf der blinden Menge. Gepaarte Differenz je Schnitt, 95-%-Intervall per Bootstrap über Netze; McNemar exakt dazu. **Gleichwertig:** Untergrenze ≥ −0,05. **Besser:** Untergrenze > 0. Getrennt berichtet: geschlossen / mit Loch.
- **H1:** in 100 % der gelieferten Schnitte `join` bitgleich.

## C2 Dübel (geometrische Abnahme, kein Gegner)
30 Schnitte (die ersten 10 Netze von C-blind × 3 Ebenen) mit `--dowels` in der Vorgabe. Je Schnitt:
1. Lochachsen beider Hälften aus derselben 2D-Liste: Abstand ≤ 1e-6 mm.
2. Gemessenes Spiel = eingestelltes Spiel ± 0,01 mm, radial **und** in der Tiefe.
3. Mindestabstand Lochwand–Außenhaut eingehalten, sonst Loch weggelassen und gemeldet.
4. Teile mit Löchern wasserdicht; `join` der Teile ergibt das Original bitgleich.
5. Jedes Maß in der Ausgabe mit „je Seite“ bzw. „gesamt“.
Ein verletztes Kriterium = durchgefallen. C3 (Probedruck): ohne Drucker „am Druck ungeprüft“.
