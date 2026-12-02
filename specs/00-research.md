# Lochfüllen auf gekrümmten Flächen: Vorbild und Bestand (02.12.2026)

## Vorbild
- pmp-library, https://github.com/pmp-library/pmp-library, Stand 6221d8f, **MIT** (passt zu meshcut, ebenfalls MIT).
  `src/pmp/algorithms/hole_filling.cpp` + `fairing.cpp` + `laplace.cpp` + `differential_geometry.cpp`.
- Technik: (1) Triangulierung per dynamischer Programmierung, zuerst kleinster maximaler Diederwinkel, dann Fläche (Liepa 2003);
  (2) isotropes Remeshing nur der neuen Flächen (10 Runden: lange Kanten teilen, kurze zusammenziehen, Valenz-Flips, Relaxation), Kappen flippen;
  (3) Glätten durch Minimieren der Krümmung: Bi-Laplace mit Kotangens-Gewichten und Voronoi-Masse, alle alten Punkte fest.
- Weg: Originalcode unverändert nach `third_party/pmp/`, dann Schritt für Schritt nach Python/numpy portieren (meshcut hat nur numpy als Abhängigkeit, C++ kommt nicht in Frage).
- Verworfen: CGAL und MeshFix (GPL), MeshLib (nicht frei für kommerziell), trimesh/VTK (füllen nur flach).
- Ursache der heutigen Schwäche gegenüber dem Vorbild: Triangulierung nach Fläche statt Diederwinkel, kein Remeshing (dünne Splitter), Glättung als Membran mit Einheitsgewichten.

## Bestand vor dem Umbau (muss danach noch gehen)
- Stand 0.3.1 (71b2776): komplette Testsuite grün in CI; synthetischer Prüfstand `bench/edit_bench.py` 35/35.
- Fremdmodelle (11, Entwicklungsmenge): 10/33 ok und gut, gekrümmt 4/27, 0 verschwiegene Fehler, 33/33 bestanden.
- remove / swap / edit, ebene Löcher bytegleich über den alten Weg, UV/Normalen/Material der neuen Flächen, geschlossene Netze bleiben geschlossen.

## Blinde Prüfmenge (vor dem Umbau eingefroren)
`python bench/real_bench.py --set held`: armadillo, beast, beetle-alt, horse, max-planck, ogre; Flecken 1/3/6 %, Startwerte ab 5000.
Nie zur Entwicklung benutzt: je einmal mit 0.3.1 (Ausgangswert) und einmal mit dem fertigen Umbau.
Erfolg: mehr „ok und gut“ auf gekrümmten Flecken als 0.3.1, 0 verschwiegene Fehler, Entwicklungsmenge nicht schlechter. Schwellen bleiben unverändert.

Nachtrag vor dem Ansehen der ersten Ergebnisse: Zweite Messgröße ist der Anteil „gut“ auf gekrümmten Flecken **unabhängig vom Urteil** (reine Füllqualität).
Grund: die eingefrorene Urteilsregel „Loch ab 2 % in gewölbter Umgebung“ meldet große Löcher immer „unsicher“ und deckelt damit die erste Größe.
