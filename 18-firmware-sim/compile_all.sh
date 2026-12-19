#!/bin/bash
# usage: compile_all.sh <envfile> <label> [srcroot]
cd /home/marven/Documents/Final-FYP/18-firmware-sim; . "$1"; L=$2; ROOT=${3:-src}
OUT=logs/compile-$L; mkdir -p $OUT
arduino-cli version > $OUT/versions.txt; arduino-cli core list >> $OUT/versions.txt; arduino-cli lib list >> $OUT/versions.txt
echo "sketch|fqbn|result|warnings|flash|ram" > $OUT/summary.psv
for ino in $(find $ROOT -name "*.ino" | sort); do
  d=$(dirname $ino); n=$(basename $d)
  if grep -q "esp_camera.h" $ino; then F=esp32:esp32:esp32cam; else F=esp32:esp32:nodemcu-32s; fi
  log=$OUT/$n.log
  arduino-cli compile --fqbn $F --warnings all --build-path build/$L/$n $d > $log 2>&1; rc=$?
  w=$(grep -c "warning:" $log); fl=$(grep -o "Sketch uses [0-9]* bytes ([0-9]*%)" $log | head -1); ram=$(grep -o "Global variables use [0-9]* bytes ([0-9]*%)" $log | head -1)
  echo "$d|$F|$([ $rc = 0 ] && echo OK || echo FAIL)|$w|$fl|$ram" >> $OUT/summary.psv
done
