# Fremdmodelle: Messergebnis (bench/real_bench.py)

```
Fremdmodelle: 18 Faelle (6 Modelle x 3 Fleckgroessen)
  'ok' gemeldet und wirklich gut: 4 von 18 = 22 % (95 %-Intervall 9-45 %), Ziel >= 85 %
  nur auf GEKRUEMMTEN Flaechen (Fleck nicht eben): ok und gut 4 von 18 = 22 % (Intervall 9-45 %) - die ehrliche Hauptzahl
  davon 'ok' gemeldet insgesamt: 4; unsicher/nicht ok/abgelehnt: 14
  verschwiegene Fehler ('ok', aber nicht gut): 0
  bestanden (gut oder gemeldet): 18 von 18 = 100 % (Intervall 82-100 %)
```

| Modell | Fleck | Dreiecke | Urteil | Abweichung | Normale | gut | Grund |
|---|---|---|---|---|---|---|---|
| armadillo | 1 % | 99976 | ok | 0.012 | 24.2 | ja |  |
| armadillo | 3 % | 99976 | abgelehnt | - | - | - | Selbstpruefung fehlgeschlagen: die Fuellung liegt teilweise falsch herum oder ueberlappt sich (C:\Us |
| armadillo | 6 % | 99976 | nicht ok | 0.0342 | 106.9 | nein | die Oberflaeche knickt an der Fuellung stark ab (im Mittel 80 Grad); das Loch ist gross (6 % der Oberflaeche)  |
| beast | 1 % | 64618 | unsicher | 0.0147 | 70.0 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 39 Grad); das Netz hat Kanten, an denen mehr als |
| beast | 3 % | 64618 | nicht ok | 0.0223 | 103.7 | nein | die Oberflaeche knickt an der Fuellung stark ab (im Mittel 82 Grad); das Loch ist gross (4 % der Oberflaeche)  |
| beast | 6 % | 64618 | unsicher | 0.0427 | 68.2 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 41 Grad); das Entfernen hinterlaesst 2 getrennte |
| beetle-alt | 1 % | 38656 | ok | 0.0026 | 3.2 | ja |  |
| beetle-alt | 3 % | 38656 | ok | 0.0026 | 5.6 | ja |  |
| beetle-alt | 6 % | 38656 | unsicher | 0.0072 | 9.4 | ja | das Loch ist gross (4 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| horse | 1 % | 96966 | nicht ok | 0.018 | 101.1 | nein | die Oberflaeche knickt an der Fuellung stark ab (im Mittel 75 Grad) |
| horse | 3 % | 96966 | nicht ok | 0.0203 | 96.2 | nein | die Oberflaeche knickt an der Fuellung stark ab (im Mittel 86 Grad); das Entfernen hinterlaesst 2 getrennte Lo |
| horse | 6 % | 96966 | unsicher | 0.0283 | 39.8 | nein | das Entfernen hinterlaesst 2 getrennte Loecher, die einzeln gefuellt werden; das Loch ist gross (6 % der Oberf |
| max-planck | 1 % | 99991 | ok | 0.005 | 6.5 | ja |  |
| max-planck | 3 % | 99991 | unsicher | 0.0141 | 16.4 | ja | das Loch ist gross (3 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| max-planck | 6 % | 99991 | unsicher | 0.0179 | 26.1 | ja | das Loch ist gross (6 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| ogre | 1 % | 124008 | unsicher | 0.0028 | 94.9 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 54 Grad) |
| ogre | 3 % | 124008 | nicht ok | 0.0029 | 114.7 | nein | die Oberflaeche knickt an der Fuellung stark ab (im Mittel 82 Grad) |
| ogre | 6 % | 124008 | unsicher | 0.0306 | 73.1 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 34 Grad); das Loch ist gross (10 % der Oberflaec |
