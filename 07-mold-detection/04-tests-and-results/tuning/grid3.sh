#!/bin/bash
source /home/marven/Documents/Final-FYP/07-mold-detection/03-code/.venv/bin/activate
cd /home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/tuning
run(){ echo "$(date +%T) start $1" >> progress3.log; python tune_v2b_cam1.py "$@" 2>&1 | grep RESULT >> tune-runs.log; }
run g800 0.10 0.15 4 600 800
run A1200 0.10 0.15 4 1200 400
run k6g800A1200 0.10 0.15 6 1200 800
run s08 0.08 0.15 4 600 400
echo done >> progress3.log
