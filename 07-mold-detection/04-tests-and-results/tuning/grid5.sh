#!/bin/bash
source /home/marven/Documents/Final-FYP/07-mold-detection/03-code/.venv/bin/activate
cd /home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/tuning
run(){ echo "$(date +%T) start $1" >> progress5.log; python tune_v2b_cam1.py "$@" 2>&1 | grep RESULT >> tune-runs.log; }
run s08g200 0.08 0.15 4 600 200
run s08g300 0.08 0.15 4 600 300
run s08A300 0.08 0.15 4 300 400
run s08k3 0.08 0.15 3 600 400
run s07 0.07 0.15 4 600 400
echo done >> progress5.log
