#!/bin/bash
source /home/marven/Documents/Final-FYP/07-mold-detection/03-code/.venv/bin/activate
cd /home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/tuning
L=tune-runs.log
run(){ echo "$(date +%T) start $1" >> progress2.log; python tune_v2b_cam1.py "$@" 2>&1 | grep RESULT >> $L; }
run s12 0.12 0.15 4 600 400
run s25 0.25 0.15 4 600 400
run s20k6 0.20 0.15 6 600 400
run s20g800 0.20 0.15 4 600 800
run s20A1200 0.20 0.15 4 1200 400
run s20k6g800 0.20 0.15 6 600 800
run s20k6g800A1200 0.20 0.15 6 1200 800
run s15k6g800 0.15 0.15 6 600 800
echo done >> progress2.log
