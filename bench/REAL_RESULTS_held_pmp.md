# Fremdmodelle: Messergebnis (bench/real_bench.py)

```
Fremdmodelle: 18 Faelle (6 Modelle x 3 Fleckgroessen)
  'ok' gemeldet und wirklich gut: 4 von 18 = 22 % (95 %-Intervall 9-45 %), Ziel >= 85 %
  nur auf GEKRUEMMTEN Flaechen (Fleck nicht eben): ok und gut 4 von 18 = 22 % (Intervall 9-45 %) - die ehrliche Hauptzahl
  davon 'ok' gemeldet insgesamt: 6; unsicher/nicht ok/abgelehnt: 12
  verschwiegene Fehler ('ok', aber nicht gut): 2
  bestanden (gut oder gemeldet): 16 von 18 = 89 % (Intervall 67-97 %)
```

| Modell | Fleck | Dreiecke | Urteil | Abweichung | Normale | gut | Grund |
|---|---|---|---|---|---|---|---|
| armadillo | 1 % | 99976 | ok | 0.0033 | 10.6 | ja |  |
| armadillo | 3 % | 99976 | abgelehnt | - | - | - | Das Loch ist zu verwickelt, um es sauber zu schliessen (Rand mit 251 Punkten, weder eben noch sternf |
| armadillo | 6 % | 99976 | unsicher | 0.0219 | 24.6 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 2 % der Modellgroesse auseinander; das Loch ist  |
| beast | 1 % | 64618 | unsicher | 0.0134 | 42.5 | nein | das Netz hat Kanten, an denen mehr als zwei Flaechen zusammentreffen |
| beast | 3 % | 64618 | unsicher | 0.0157 | 30.6 | nein | die Mitte der Fuellung ist unsicher: zwei Schaetzungen liegen 2 % der Modellgroesse auseinander; das Loch ist  |
| beast | 6 % | 64618 | unsicher | 0.0427 | 39.3 | nein | das Entfernen hinterlaesst 2 getrennte Loecher, die einzeln gefuellt werden; die Mitte der Fuellung ist unsich |
| beetle-alt | 1 % | 38656 | ok | 0.0086 | 8.4 | ja |  |
| beetle-alt | 3 % | 38656 | ok | 0.0016 | 3.8 | ja |  |
| beetle-alt | 6 % | 38656 | unsicher | 0.0216 | 23.5 | nein | das Loch ist gross (4 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt; die |
| horse | 1 % | 96966 | ok | 0.0128 | 39.8 | nein |  |
| horse | 3 % | 96966 | abgelehnt | - | - | - | Das Loch ist zu verwickelt, um es sauber zu schliessen (Rand mit 75 Punkten, weder eben noch sternfo |
| horse | 6 % | 96966 | unsicher | 0.0225 | 28.2 | nein | das Entfernen hinterlaesst 2 getrennte Loecher, die einzeln gefuellt werden; das Loch ist gross (6 % der Oberf |
| max-planck | 1 % | 99991 | ok | 0.0047 | 4.6 | ja |  |
| max-planck | 3 % | 99991 | unsicher | 0.0103 | 9.6 | ja | das Loch ist gross (3 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| max-planck | 6 % | 99991 | unsicher | 0.0111 | 12.0 | ja | das Loch ist gross (6 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
| ogre | 1 % | 124008 | ok | 0.0027 | 61.4 | nein |  |
| ogre | 3 % | 124008 | unsicher | 0.0028 | 78.0 | nein | die Oberflaeche knickt an der Fuellung sichtbar ab (im Mittel 29 Grad) |
| ogre | 6 % | 124008 | unsicher | 0.0269 | 37.8 | nein | das Loch ist gross (10 % der Oberflaeche) und die Umgebung gewoelbt: die Mitte der Fuellung ist geschaetzt |
