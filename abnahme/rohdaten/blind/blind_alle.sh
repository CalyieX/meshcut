#!/usr/bin/env bash
# Blinde Laeufe aller Disziplinen, genau einmal, vom Schnappschuss des Endstands (git archive des Commits).
# Aufruf: bash blind_alle.sh <commit>
set -u
C=$1
R=C:/Users/borro/meshcut-ki-niveau-runs
S=$R/snap-blind-$C
PY=C:/Users/borro/AppData/Local/Programs/Python/Python312/python.exe
mkdir -p $S && (cd C:/Users/borro/meshcut-ki-niveau && git archive $C) | tar -x -C $S
B=$R/blind
mkdir -p $B
cd $S
echo "start $(date -Is) commit $C" >> $B/ablauf.log
export MESHCUT_FILLER_CMD="\"$R/venv-gegner/Scripts/python.exe\" \"$S/docs/filler_cgal.py\" {input} {output}"
(
# F: F-A (eingebaut) mit allen Gegnern und Bezug 0.3.1, dann F-B (CGAL-Adapter ueber meshcut)
$PY bench/ki/run_fill.py --set F-blind --out $B/fill_blind_fa.json --methods meshcut_neu,meshcut_031,trimesh,open3d,pymeshlab,pymeshfix,cgal --workers 3 > $B/fill_blind_fa.log 2>&1; rc=$?
echo "F-A fertig $(date -Is) exit $rc" >> $B/ablauf.log
$PY bench/ki/run_fill.py --set F-blind --out $B/fill_blind_fb.json --methods meshcut_neu --neu-opts '{"filler": "command"}' --workers 3 > $B/fill_blind_fb.log 2>&1; rc=$?
echo "F-B fertig $(date -Is) exit $rc" >> $B/ablauf.log
) &
# S
$PY bench/ki/run_seg.py --set blind --out $B/seg_blind.json > $B/seg_blind.log 2>&1; rc=$?
echo "S fertig $(date -Is) exit $rc" >> $B/ablauf.log
# C1
$PY bench/ki/run_cut.py --set C-blind --code $S --out $B/cut_blind.json > $B/cut_blind.log 2>&1; rc=$?
echo "C1 fertig $(date -Is) exit $rc" >> $B/ablauf.log
# C2
$PY bench/ki/run_dowels.py --set C-blind --code $S --out $B/dowels_blind.json > $B/dowels_blind.log 2>&1; rc=$?
echo "C2 fertig $(date -Is) exit $rc" >> $B/ablauf.log
wait
echo "ende $(date -Is)" >> $B/ablauf.log
