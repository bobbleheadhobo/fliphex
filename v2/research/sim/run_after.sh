#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f study_magnets.py > /dev/null; do sleep 10; done
OMP_NUM_THREADS=1 python3 -u study_flip.py > study_flip.log 2>&1
