# Disziplin S – Teile-Segmentierung: eingefrorene Regeln (13.12.2026, vor Schritt 1)

Grundlage: Plan `C:\Users\borro\specs\meshcut-ki-niveau-plan-2026-12-08.md`, Abschnitt 1.1/1.2. Prüfstand `bench/ki/run_seg.py`, Auswertung `bench/ki/report.py seg`.
Kein Ergebnis der blinden Menge liegt bei diesem Commit vor. Die blinde Menge wird genau einmal benutzt.

## Menge
- **S-eigen blind:** 100 zusammengesetzte Netze `sb_000…sb_099` (`bench/ki/composites_blind.json`), je in zwei Fassungen: `sep` (getrennte Hüllen) und `mrg` (mit manifold3d zu einer wasserdichten Hülle vereinigt; Zuordnung je Dreieck aus manifold3d `run_original_id`). Teile aus `P-blind` (60 Modelle), Startwerte ab 90000.
- Prüfsumme der blinden Liste (Name + SHA-256 beider Dateien, `common.list_hash`): `39ab1e489e17867d26072b522ee791933401415450d75a7271313156809cc118`
- Teile-Menge `P-blind` (corpus_manifest.json): `d08ea52922f57164b58267c97b37b0a741f8cfbec4465d5f42c7f8fcc71e4019`
- Entwicklung: `sd_000…sd_019` aus `P-dev` (Prüfsumme `b216fda2679c363b30f0ebf2f5900d8acd83e33ff667a32d85d77c4809a633b3`). Kein Thing liegt in beiden Mengen (Aufteilung per SHA-256 der Thing-Kennung).
- **S-fremd (PartObjaverse-Tiny, CC BY-NC): nicht verwendet** (Rechtsfrage offen, Plan 1.5). Statt 60 + 40 also 100 S-eigen; Stichprobengröße wie im Plan.

## Maße
- Hauptmaß: klassenagnostisches, flächengewichtetes mIoU, Mittel aus beiden Richtungen (`metrics.seg_scores`). Nebenmaße: Rand-Index-Fehler (flächengewichtet), Teilezahl-Verhältnis.
- Keine Orakel-Auswahl; die Teilezahl wird keinem Verfahren vorgegeben. Jedes Verfahren läuft mit genau einer Einstellung (seiner Vorgabe).
- Ein abgelehntes Netz zählt mit mIoU 0.

## Verfahren
- Kontrollen: `alles_ein_teil`, `jedes_dreieck`, `komponenten`, `referenz`, `boese_vertauscht` (Referenzetiketten über die Dreiecke gemischt).
- Gegner ohne Modell: `komponenten`, `kmeans` (k=2, Vorgabe 0.3.1), `alles_ein_teil`. Modell-Gegner: keiner lauffähig (GeoSAM2 ohne Automatik-Modus, Find3D braucht Textabfragen, SAMPart3D braucht GPU, CGAL-SDF fehlt in der pip-Bindung; `bench/ki/VERSUCHE.md`). PartField/P3-SAM: Lizenz, nicht ausgeführt.
- meshcut S-A: `meshcut segment` mit seiner Vorgabe (`segment_mesh(mesh)`), Codestand des zu prüfenden Commits. S-B (mit Modell-Adapter): **nicht gemessen**, solange kein Modell lauffähig ist.

## Regel (je Fassung `sep` und `mrg` getrennt)
- Bester Gegner = Gegner mit dem höchsten mittleren mIoU auf der blinden Menge (eine Wahl je Fassung, nicht je Netz).
- Gepaarte Differenz mIoU(meshcut) − mIoU(bester Gegner) je Netz, 95-%-Intervall per Bootstrap über Netze (10 000 Ziehungen, Startwert 12345).
- **Gleichwertig:** Untergrenze ≥ −0,05. **Besser:** Untergrenze > 0. Sonst **verloren**.
- **Gültigkeit:** Referenz-mIoU = 1, `alles_ein_teil` ≤ 0,8, `boese_vertauscht` < Referenz − 0,3. Sonst Messung ungültig.
- **H1:** `segment` → `split` → `join` über Dateien ergibt je Netz die Dreiecksfolge bitgleich (`sequence_hash`, float64). Ein Verstoß = durchgefallen.
- **Aussage-Grenze:** Ohne lauffähigen Modell-Gegner lautet das Ergebnis gegen KI-Segmentierer „nicht gemessen“. Werte aus fremden Papern werden nicht als eigener Vergleich berichtet.

## Entwicklungsmessung vor dem Einfrieren (0.3.1, 20 Netze)
Streuung der gepaarten Differenz je Netz 0,146 (Plan nahm 0,15 an) → 100 Netze bleiben.
