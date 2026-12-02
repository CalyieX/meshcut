# Ergebnis des pmp-Fuellers (02.12.2026): NICHT freigegeben

Kriterium war vor dem Umbau festgelegt (00-research.md). Auf der blinden Menge (18 Faelle) ist es nicht erfuellt:

| | 0.3.1 | pmp-Umbau |
|---|---|---|
| ok und gut | 4 | 4 |
| geometrisch gut (unabhaengig vom Urteil) | 7 | 6 |
| verschwiegene Fehler | 0 | 2 (horse 1 %, ogre 1 %: Lage gut, Normalen 40 und 61 Grad) |
| abgelehnt | 1 | 2 (neu: horse 3 %) |

Entwicklungsmenge (11 Modelle) war dagegen besser: geometrisch gut 11 -> 17 von 27, 0 verschwiegene; Kugelkappen 0,040/0,095/0,206 -> 0,0015/0,0075/0,022.
Das hat sich nicht auf neue, feiner aufgeloeste Modelle uebertragen. Code und Tests (775 bestanden vor den letzten Test-Nachtraegen) liegen auf dem Zweig `fueller-pmp`.

Naechster Versuch braucht: Ursache der zwei verschwiegenen Faelle und der Ablehnung belegen; danach eine NEUE blinde Menge (diese ist verbraucht).
