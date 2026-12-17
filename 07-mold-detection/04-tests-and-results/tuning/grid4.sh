#!/bin/bash
source /home/marven/Documents/Final-FYP/07-mold-detection/03-code/.venv/bin/activate
cd /home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/tuning
run(){ echo "$(date +%T) start $1" >> progress4.log; python tune_v2b_cam1.py "$@" 2>&1 | grep RESULT >> tune-runs.log; }
run s08g800 0.08 0.15 4 600 800
run s06g800 0.06 0.15 4 600 800
run s08g800k3 0.08 0.15 3 600 800
run s08g800A300 0.08 0.15 4 300 800
run s05g800 0.05 0.15 4 600 800
echo done >> progress4.log
