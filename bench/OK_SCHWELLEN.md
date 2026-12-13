# Schwellen des Urteils (eingefroren 17.11.2026, vor der ersten Messung)

Urteil = letzte Ausgabezeile von `remove`/`swap`: `verdict: ok | unsicher - Grund | nicht ok - Grund`. Exit-Code 2 bei "nicht ok" (Datei wird trotzdem geschrieben).

nicht ok:  neue offene Kanten (nachher > vorher) | Knickwinkel am Fuellrand im Mittel > 60 Grad (JUMP_BAD)
unsicher:  Knick > 25 Grad (JUMP_UNSURE) | Volumen > 20 % anders (VOLUME_BIG) | entfernte Flaeche > 30 % der Gesamtflaeche (BIG_HOLE) |
           >= 2 getrennte Loecher (MANY_HOLES) | flache Fuellung auf Woelbung (uneven/bent, ohne ruhiges Volumen) | keine Form passt (BAD_SHAPE) |
           Material-Tippfehler | Farben/Material/UV gehen im Zielformat verloren | Kanten mit mehr als zwei Flaechen (nicht mannigfaltig)
ok:        sonst.

Messlatte: bench/edit_bench.py (35 Faelle) darf hoechstens 2 Fehlalarme (unsicher/nicht ok) liefern; die absichtlich schlechten Faelle muessen "unsicher" oder "nicht ok" sein.
Aenderungen an den Schwellen nach der Messung stehen unten mit Datum und Grund.

## Fremdmodelle (eingefroren 17.11.2026, vor dem ersten Lauf von bench/real_bench.py)
11 echte Modelle (alligator, beetle, cheburashka, cow, fandisk, homer, rocker-arm, spot, suzanne, teapot, woody; Quelle alecjacobson/common-3d-test-models), je ein Fleck von 1 %, 3 %, 6 % der Dreiecke = 33 Faelle.
gut = Abweichung <= 2 % der Diagonale UND mittlerer Normalenwinkel <= 30 Grad UND nicht mehr offene Kanten als das Original.
bestanden = gut ODER Urteil unsicher/nicht ok; ein verschwiegener Fehler ('ok', aber nicht gut) faellt durch. Ziel: >= 85 % 'ok' und wirklich gut, 0 verschwiegene Fehler.
Wilson-Intervall 95 % wird mit ausgegeben. Zu erwarten (vor dem Lauf, nicht nachtraeglich angepasst): grosse Flecken auf stark gekruemmten Modellen werden nicht gut -> sollen 'unsicher' sein.

## Nachtrag 17.11.2026, NACH dem ersten Fremdmodell-Lauf (ehrlich: die Regel ist aus Messwerten abgeleitet)
Befund vor jeder Aenderung (alter Fueller, Fleck am offenen Rand ausgeschlossen): 9 von 33 = 27 % 'ok und gut', 3 verschwiegene Fehler, 91 % bestanden (REAL_RESULTS_vor_glaettung.md).
Ein neuer Fueller fuer nicht ebene Rand-Loecher ab 12 Randpunkten (Dreiecke kleinster Flaeche, Liepa-Verfeinerung, Glaettung mit Anschluss an den ersten Nachbarring) schliesst alle Loecher,
liess aber 7 verschwiegene Fehler stehen (REAL_RESULTS_glaettung_v1.md). Deshalb eine zusaetzliche Regel (LARGE_HOLE/BENT_NOTE): ein Loch ab 2 % der Oberflaeche, dessen Umgebung
(Rand + erster Ring) um mehr als 2 % des Durchmessers von der Randebene abweicht und das nicht mit einer belegten Kugel-/Paraboloidflaeche gefuellt wurde, ist 'unsicher'.
Kalibriert an alligator, beetle, cheburashka, cow, fandisk, homer (Schwellen 0,02/0,02 liegen zwischen den guten und den verschwiegenen Faellen dort);
geprueft an den uebrigen fuenf (rocker-arm, spot, suzanne, teapot, woody), die dabei nicht angepasst wurden. Ergebnis steht in REAL_RESULTS.md.

## Nachtrag 13.12.2026 (KI-Niveau-Plan Schritt 1): Detail unter dem Loch (DETAIL_UNSURE = 40 Grad, DETAIL_LAYERS = 3)
Anlass: specs/02-m1-diagnose.md - horse 1 % und ogre 1 % waren mit dem Fueller aus `fueller-pmp` verschwiegene Fehler ('ok', nicht gut), weil unter dem Loch
Relief lag, das keine glatte Fuellung kennen kann. Neue Regel: 'unsicher', wenn im Band um das Loch (Rand + zwei Ringe behaltener Flaechen) der flaechengewichtete
mittlere Winkel zwischen den Flaechennormalen und einer quadratischen Hoehenflaeche durch die Bandpunkte groesser als 40 Grad ist (`_band_detail`).
Das Mass aendert keine Geometrie, nur das Urteil.
Festgelegt mit bench/ki/kalibrier_detail.py an den 33 Entwicklungsfaellen (0.3.1) und der verbrauchten Fremdmenge (0.3.1 und pmp; Rohdaten
meshcut-ki-niveau-runs/kalibrier_c3d.json): die beiden verschwiegenen Fehler liegen bei 72 Grad (horse 1 %) und 100 Grad (ogre 1 %); der hoechste Fall
'ok und gut' bei 32,6 Grad (spot 1 %, dann fandisk 1 % mit 30,6). 40 Grad trennt beide Gruppen: kein verschwiegener Fehler bleibt, kein 'ok und gut' wird unsicher.
Bei 25 Grad wuerden zwei gute Faelle unsicher, bei 20 Grad drei.
Korrektur vor dem Commit: ein erster Lauf hatte die Flecken mit falschen Startwerten nachgebaut (ohne den Versatz 1000 aus real_bench.run_case) und
deshalb 20 Grad nahegelegt; aufgefallen, weil bench/ki/bestand.py fuer cheburashka/fandisk/spot 1 % andere Werte zeigte. Nur der korrigierte Lauf zaehlt.
Ehrlich: die Grenze ist aus diesen Messwerten abgeleitet; die Pruefung gegen ungesehene Faelle ist die blinde Menge F-blind (bench/BLIND_FUELLER.md).
Befund am Rand: eine einzelne offene ebene Platte mit Loch in der Mitte bricht schon in 0.3.1 laut mit 'Selbstpruefung fehlgeschlagen' ab (kein stiller Fehler, nicht Thema dieses Schritts).
