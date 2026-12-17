#!/bin/bash
# One-shot v3 scoring. No tuning. Frozen config hash enforced by evaluate2 --frozen-hash.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /home/marven/Documents/Final-FYP/07-mold-detection/03-code
source .venv/bin/activate
H=bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d
R=../04-tests-and-results
echo "$(date +%T) start main (casing events)"
python evaluate2.py --v3 --config configs/tuned-cam1.yaml --frozen-hash $H --data $R/synthetic-v3-data --runs $R/synthetic-v3-run \
  --cams CAM3,CAM4,CAM5 --jobs 14 --engine-args "--fresh --no-images" --json $R/synthetic-v3-results.json
echo "$(date +%T) main finished rc=$?"
python evaluate2.py --v3 --config configs/tuned-cam1.yaml --frozen-hash $H --data $R/synthetic-v3-data --runs $R/synthetic-v3-run-nocasing \
  --cams CAM3,CAM4,CAM5 --only nomold --events-name events_no_casing.csv --jobs 14 --engine-args "--fresh --no-images" --json $R/synthetic-v3-results-nocasing.json
echo "$(date +%T) nocasing finished rc=$?"
