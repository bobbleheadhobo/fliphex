#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f "study_flip.py pair_3x1_CD75" > /dev/null; do sleep 15; done
OMP_NUM_THREADS=1 python3 -u study_flip.py pair_2x1_CD54 > study_flip3.log 2>&1
