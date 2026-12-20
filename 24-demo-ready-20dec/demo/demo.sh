#!/usr/bin/env bash
# Mold-check demo.  Usage:
#   ./demo.sh replay                       stored public photos, no camera          http://127.0.0.1:8766
#   ./demo.sh webcam [N]                   capture 60 healthy webcam photos, train, run live   port 8766
#   ./demo.sh chamber-photos PORT          take a chamber photo pair about every minute (leave running; Ctrl+C stops) PHOTO_WAIT=10 for faster
#   ./demo.sh chamber-train CAM1|CAM2 [PHOTO-FOLDER]   build banks/CAMx.pt from healthy photos (needs 30)
#   ./demo.sh chamber-run   CAM1|CAM2      watch today's photo folder and score new photos   CAM1: 8766, CAM2: 8767
# REHEARSAL=1 with chamber-train / chamber-run allows fewer than 30 photos (bank named REHEARSAL-CAMx.pt).
# WATCH=folder changes the folder chamber-run watches.  DEMO_PORT=n changes the port.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
v3=/home/marven/Documents/Final-FYP/15-mold-v3
py=$v3/.venv/bin/python
demo=$v3/09-demo-tuesday
export HF_HUB_OFFLINE=1
photos=$here/photos
banks=$here/banks
run() { "$py" -I -B "$demo/$@"; }
train() {  # keep each session's old data aside, never delete it
  [ -d "$demo/data/healthy" ] && mv "$demo/data/healthy" "$demo/data/healthy.$(date +%m%d-%H%M%S)"
  return 0
}
camera() { case "${1:-}" in CAM1|CAM2) echo "$1" ;; *) echo "Say which camera: CAM1 or CAM2" >&2; exit 2 ;; esac; }
bankfile() { if [ "${REHEARSAL:-0}" = 1 ]; then echo "$banks/REHEARSAL-$1.pt"; else echo "$banks/$1.pt"; fi; }
build() {  # build CAMx FOLDER
  local cam=$1 src=$2 n min=30 set
  n=$(find "$src" -maxdepth 1 -name "${cam}_*.jpg" | wc -l)
  if [ "${REHEARSAL:-0}" = 1 ]; then
    min=4; echo "REHEARSAL: $n photos. The threshold comes from very few, near-identical photos. Not a result."
  fi
  [ "$n" -ge "$min" ] || { echo "$n $cam photos in $src; need at least $min."; exit 1; }
  set=$banks/healthy-$cam-$(date +%m%d-%H%M%S)
  # same re-encoding as the live path, so the bank and the scored photos are processed alike
  run capture.py --folder "$src" --prefix "$cam" --include-existing --count "$n" --out "$set" --interval 0.05
  run build_bank.py "$set" --out "$(bankfile "$cam")" --min-photos "$min"
}
latest_day() { ls -d "$photos"/20*/ 2>/dev/null | tail -1; }
case "${1:-}" in
  replay) run live_demo.py --replay --port "${DEMO_PORT:-8766}" ;;
  webcam) train; run capture.py --webcam "${2:-0}" --count 60; run build_bank.py
    run live_demo.py --webcam "${2:-0}" --port "${DEMO_PORT:-8766}" ;;
  chamber-photos) port=${2:?give the port, e.g. /dev/ttyUSB0}
    while true; do python3 "$here/../firmware/camera-board/save_photos.py" "$port" --now --once --out "$photos" || true; sleep "${PHOTO_WAIT:-50}"; done ;;
  chamber-train) cam=$(camera "${2:-}"); src=${3:-$(latest_day)}
    [ -d "$src" ] || { echo "No photos yet. Run chamber-photos first."; exit 1; }
    build "$cam" "$src" ;;
  chamber-run) cam=$(camera "${2:-}"); bank=${BANK:-$(bankfile "$cam")}
    [ -f "$bank" ] || { echo "No $bank. Run: ./demo.sh chamber-train $cam"; exit 1; }
    p=8766; [ "$cam" = CAM2 ] && p=8767
    run live_demo.py --folder "${WATCH:-$photos/$(date +%F)}" --prefix "$cam" --bank "$bank" --port "${DEMO_PORT:-$p}" ;;
  *) sed -n 2,10p "$0"; exit 2 ;;
esac
