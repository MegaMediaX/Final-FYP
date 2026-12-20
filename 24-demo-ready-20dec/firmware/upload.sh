#!/usr/bin/env bash
# Compile and upload one board.  Usage: ./upload.sh relay|sensor|camera [PORT]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tools=/home/marven/Documents/Final-FYP/18-firmware-sim/tools
export ARDUINO_DIRECTORIES_DATA=$tools/data-2.0.17 ARDUINO_DIRECTORIES_USER=$tools/user ARDUINO_DIRECTORIES_DOWNLOADS=$tools/downloads
case "${1:-}" in
  relay) sketch=$here/sensor-board/relay_sequence_test; echo "Turn the 12 V supply OFF before this upload (relay pins float)." ;;
  sensor) sketch=$here/final/sensor_board_final; echo "Turn the 12 V supply OFF before this upload (relay pins float)." ;;
  camera) sketch=$here/final/camera_board_final ;;
  *) echo "usage: $0 relay|sensor|camera [PORT]"; exit 2 ;;
esac
port=${2:-$(ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -1 || true)}
[ -n "$port" ] || { echo "No board found. Plug one board in by USB."; exit 1; }
[ -w "$port" ] || { echo "No permission for $port. Run once:  sudo setfacl -m u:$USER:rw $port"; exit 1; }
read -r -p "Upload the $1 board on $port? Type yes: " ok; [ "$ok" = yes ] || exit 1
"$tools/bin/arduino-cli" compile --upload -p "$port" --fqbn esp32:esp32:nodemcu-32s "$sketch"
