#!/bin/bash
# stage 1: one-at-a-time sweeps around defaults (CAM1 only)
source /home/marven/Documents/Final-FYP/07-mold-detection/03-code/.venv/bin/activate
cd /home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/tuning
L=/home/marven/Documents/Final-FYP/07-mold-detection/04-tests-and-results/tuning/tune-runs.log
run(){ echo "$(date +%T) start $1" >> progress.log; python tune_v2b_cam1.py "$@" 2>&1 | grep RESULT >> $L; }
run s15 0.15 0.15 4 600 400
run s20 0.20 0.15 4 600 400
run k3 0.10 0.15 3 600 400
run a300g200 0.10 0.15 4 300 200
run s15k3 0.15 0.15 3 600 400
run f10 0.10 0.10 4 600 400
run f20 0.10 0.20 4 600 400
run s15a300g200 0.15 0.15 4 300 200
echo done >> progress.log
