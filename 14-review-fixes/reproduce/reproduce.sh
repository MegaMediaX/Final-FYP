#!/usr/bin/env bash
# One-command reproduction (review M5, L7). Writes only to a scratch folder.
# Usage: bash reproduce.sh {tests-fast|tests-mold|rescore|analysis|hashes|data|all}
#   tests-fast : 06 integration (48), 08 (85), 09 (200), 10 (102), 11 (127); about 15 s
#   tests-mold : 07 03-code suite (338, about 8-10 min); NOT part of "all"
#   rescore    : re-score the frozen photo check into scratch, compare per-photo CSV sha256
#   analysis   : regenerate the scene-level analysis in scratch, compare json sha256
#   hashes     : frozen config / code sha256
#   data       : verify the M18K sample against MANIFEST.tsv sha256
set -u
export PYTHONDONTWRITEBYTECODE=1
R="$(cd "$(dirname "$0")/../.." && pwd)"
M="$R/07-mold-detection"; PY7="$M/03-code/.venv/bin/python"
SCR="${REPRO_SCRATCH:-${TMPDIR:-/tmp}/fyp-repro-$$}"; mkdir -p "$SCR"
fail=0
ok(){ echo "PASS  $1"; }
bad(){ echo "FAIL  $1"; fail=1; }
t(){ local name=$1 dir=$2 py=$3 n=$4 flag=${5:-}; local out
  out=$(cd "$dir" && $py $flag -m pytest -q -p no:cacheprovider 2>&1 | tail -1)
  if echo "$out" | grep -q "^$n passed"; then ok "$name: $out"; else bad "$name: expected $n passed, got: $out"; fi; }
tests_fast(){
  t 06-integration "$M/06-integration" "$PY7" 48
  t 08-control-sim "$R/08-control-sim" "$R/08-control-sim/.venv/bin/python" 85 -I
  t 09-model-patched "$R/09-firmware-review/model-patched" "$R/09-firmware-review/.venv/bin/python" 200 -I
  t 10-data-logging "$R/10-data-logging" "$R/10-data-logging/.venv/bin/python" 102
  t 11-wifi-design "$R/11-wifi-design" "$R/11-wifi-design/.venv/bin/python" 127; }
rescore(){
  if "$PY7" "$R/14-review-fixes/reproduce/rescore_photocheck.py" "$SCR/rescore" >/dev/null 2>&1
  then ok "photo-check re-score: per-photo-held.csv and per-photo-dev.csv byte-identical"
  else bad "photo-check re-score differs (see $SCR/rescore/rescore-report.json)"; fi; }
analysis(){
  mkdir -p "$SCR/14-review-fixes/analysis"; ln -sfn "$M" "$SCR/07-mold-detection"
  cp "$R/14-review-fixes/analysis/scene_analysis.py" "$SCR/14-review-fixes/analysis/"
  "$PY7" -I "$SCR/14-review-fixes/analysis/scene_analysis.py" >/dev/null 2>&1
  local got exp
  got=$(sha256sum "$SCR/14-review-fixes/analysis/scene-analysis.json" 2>/dev/null | cut -d' ' -f1)
  exp=$(sha256sum "$R/14-review-fixes/analysis/scene-analysis.json" | cut -d' ' -f1)
  if [ -n "$got" ] && [ "$got" = "$exp" ]; then ok "scene analysis json identical ($got)"; else bad "scene analysis json differs"; fi; }
hashes(){
  while read -r h f; do
    if [ "$(sha256sum "$M/03-code/$f" | cut -d' ' -f1)" = "$h" ]; then ok "hash $f"; else bad "hash $f"; fi
  done <<'H'
584ccbf76931177933a25e7285cc3e383cf5c36b1e611dfd618d0b6fe0367393 configs/photocheck-v1.yaml
bd4647bb71204afdbd8131e875151a5ab9cef037b26cc97f4a1bff6e1f5d2a0d configs/tuned-cam1.yaml
cd25bbc04c2e9c94e9b652461cc518b635cfe80c4fa43f83e3d2687e3a507756 molddet2/photocheck.py
6afe293c214b170f0795226c22dd739f5dd2907c004784c27dd639ef851e8647 molddet2/photocheck.yaml
c19526dfc043ea515bdccd20c7505c9ce50ef1c7672740094c8edc83d912b7e5 photocheck_eval.py
H
}
data(){
  local d="$M/01-sample-data/downloads/m18k-growth-sample" n=0 b=0 f sz h
  while IFS=$'\t' read -r f sz h; do n=$((n+1)); [ "$(sha256sum "$d/$f" | cut -d' ' -f1)" = "$h" ] || b=$((b+1)); done < "$d/MANIFEST.tsv"
  if [ $b -eq 0 ]; then ok "M18K sample: $n files match MANIFEST.tsv"; else bad "M18K sample: $b of $n files differ"; fi; }
case "${1:-all}" in
  tests-fast) tests_fast;; tests-mold) t 07-mold-03-code "$M/03-code" "$PY7" 338;;
  rescore) rescore;; analysis) analysis;; hashes) hashes;; data) data;;
  all) hashes; data; tests_fast; rescore; analysis;;
  *) echo "usage: $0 {tests-fast|tests-mold|rescore|analysis|hashes|data|all}"; exit 2;;
esac
echo "scratch: $SCR"; exit $fail
