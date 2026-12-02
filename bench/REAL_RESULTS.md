# Fremdmodelle: Messergebnis (bench/real_bench.py)

```
Fremdmodelle: 33 Faelle (11 Modelle x 3 Fleckgroessen)
  'ok' gemeldet und wirklich gut: 10 von 33 = 30 % (95 %-Intervall 17-47 %), Ziel >= 85 %
  nur auf GEKRUEMMTEN Flaechen (Fleck nicht eben): ok und gut 4 von 27 = 15 % (Intervall 6-32 %) - die ehrliche Hauptzahl
  davon 'ok' gemeldet insgesamt: 10; unsicher/nicht ok/abgelehnt: 23
  verschwiegene Fehler ('ok', aber nicht gut): 0
  bestanden (gut oder gemeldet): 33 von 33 = 100 % (Intervall 90-100 %)
```

| Modell | Fleck | Dreiecke | Urteil | Abweichung | Normale | gut | Grund |
|---|---|---|---|---|---|---|---|
| alligator | 1 % | 5981 | ok | 0.0 | 0.0 | ja |  |
| alligator | 3 % | 5981 | ok | 0.0 | 0.0 | ja |  |
| alligator | 6 % | 5981 | ok | 0.0 | 0.0 | ja |  |
| beetle | 1 % | 2053 | unsicher | 0.0081 | 3.3 | ja | das Loch ist gross (8 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt; das |
| beetle | 3 % | 2053 | unsicher | 0.0037 | 18.8 | ja | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 25 Grad); das Loch ist gross (2 % der Oberflaech |
| beetle | 6 % | 2053 | unsicher | 0.008 | 24.0 | ja | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 32 Grad); das Loch ist gross (6 % der Oberflaech |
| cheburashka | 1 % | 13334 | ok | 0.0012 | 4.0 | ja |  |
| cheburashka | 3 % | 13334 | unsicher | 0.0125 | 22.2 | ja | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 3 % der Modellgroesse auseinander; das Loch ist  |
| cheburashka | 6 % | 13334 | unsicher | 0.0263 | 22.3 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 5 % der Modellgroesse auseinander; das Loch ist  |
| cow | 1 % | 5804 | unsicher | 0.0042 | 12.0 | ja | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 30 Grad) |
| cow | 3 % | 5804 | unsicher | 0.0145 | 49.2 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 39 Grad); das Entfernen hinterlaesst 2 getrennte |
| cow | 6 % | 5804 | unsicher | 0.0257 | 31.1 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 30 Grad); das Entfernen hinterlaesst 2 getrennte |
| fandisk | 1 % | 12946 | ok | 0.0117 | 12.8 | ja |  |
| fandisk | 3 % | 12946 | unsicher | 0.021 | 30.3 | nein | das Loch ist gross (3 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| fandisk | 6 % | 12946 | unsicher | 0.0339 | 26.1 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 4 % der Modellgroesse auseinander; das Loch ist  |
| homer | 1 % | 12000 | ok | 0.0073 | 24.5 | ja |  |
| homer | 3 % | 12000 | unsicher | 0.006 | 5.1 | ja | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 2 % der Modellgroesse auseinander; das Loch ist  |
| homer | 6 % | 12000 | unsicher | 0.0249 | 33.5 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 3 % der Modellgroesse auseinander; das Loch ist  |
| rocker-arm | 1 % | 20088 | unsicher | 0.0089 | 11.4 | ja | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 2 % der Modellgroesse auseinander |
| rocker-arm | 3 % | 20088 | unsicher | 0.0207 | 32.6 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 31 Grad); das Loch ist gross (2 % der Oberflaech |
| rocker-arm | 6 % | 20088 | unsicher | 0.0355 | 28.2 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 3 % der Modellgroesse auseinander; das Loch ist  |
| spot | 1 % | 5856 | ok | 0.0039 | 9.8 | ja |  |
| spot | 3 % | 5856 | unsicher | 0.0078 | 6.8 | ja | das Loch ist gross (2 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| spot | 6 % | 5856 | unsicher | 0.0155 | 7.2 | ja | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 2 % der Modellgroesse auseinander; das Loch ist  |
| suzanne | 1 % | 968 | unsicher | 0.0052 | 7.9 | ja | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 27 Grad); die Fuellung ist flach, die Flaeche dr |
| suzanne | 3 % | 968 | unsicher | 0.0184 | 23.5 | ja | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 39 Grad); das Loch ist gross (3 % der Oberflaech |
| suzanne | 6 % | 968 | unsicher | 0.0642 | 18.5 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 30 Grad); die Mitte der Fuellung ist unsicher: z |
| teapot | 1 % | 6320 | unsicher | 0.0026 | 2.9 | ja | das Loch ist gross (2 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| teapot | 3 % | 6320 | unsicher | 0.0101 | 22.3 | ja | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 28 Grad) |
| teapot | 6 % | 6320 | unsicher | 0.0237 | 10.6 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 3 % der Modellgroesse auseinander |
| woody | 1 % | 1267 | ok | 0.0 | 0.0 | ja |  |
| woody | 3 % | 1267 | ok | 0.0 | 0.0 | ja |  |
| woody | 6 % | 1267 | ok | 0.0 | 0.0 | ja |  |
