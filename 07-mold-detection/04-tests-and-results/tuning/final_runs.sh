#!/bin/bash
source /home/marven/Documents/Final-FYP/07-mold-detection/03-code/.venv/bin/activate
cd /home/marven/Documents/Final-FYP/07-mold-detection/03-code
H=bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d
R=../04-tests-and-results
P=$R/tuning/progress-final.log
ev(){ # cams runs-suffix events-name
  echo "$(date +%T) start $1 $2" >> $P
  python evaluate2.py --config configs/tuned-cam1.yaml --frozen-hash $H --cams $1 --runs $R/synthetic-v2b-run$2 --events-name "$3" \
     --engine-args "--fresh --no-images" --report $R/synthetic-v2b-harness-report-$1$2.md --json $R/synthetic-v2b-results-$1$2.json >> $P 2>&1
}
ev CAM1 "" ""
ev CAM1 -nocasing events_no_casing.csv
echo "CAM1 done; CAM2 starts (config frozen, hash $H)" >> $P
ev CAM2 "" ""
ev CAM2 -nocasing events_no_casing.csv
echo done >> $P
