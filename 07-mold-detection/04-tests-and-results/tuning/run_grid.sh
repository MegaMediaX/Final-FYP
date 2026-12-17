#!/bin/bash
# usage: run_grid.sh GRIDFILE ONLY  (each line: label s_min f_G k_w A_min g_on)
cd /home/marven/Documents/Final-FYP/07-mold-detection/03-code; source .venv/bin/activate
export TUNE_DIR=/tmp/claude-1000/s/339009969825/scratchpad/tune
while read -r l; do [ -z "$l" ] && continue; python ../04-tests-and-results/tuning/tune_cam1.py $l ${2:+--only $2} 2>&1 | tail -1; done < $1
