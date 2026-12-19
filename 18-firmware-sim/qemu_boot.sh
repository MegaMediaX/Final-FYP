#!/bin/bash
# usage: qemu_boot.sh <merged.bin> <label> [seconds]
# Boots a COPY of a compiled merged image (padded to 4 MB) in Espressif's QEMU, UART0 to a log file.
Q=/home/marven/Documents/Final-FYP/18-firmware-sim/tools/qemu/qemu/bin/qemu-system-xtensa
cd /home/marven/Documents/Final-FYP/18-firmware-sim || exit 1
mkdir -p logs/qemu build/qemu
img=build/qemu/$2.bin
python3 -I -c "import sys; d=open(sys.argv[1],'rb').read(); open(sys.argv[2],'wb').write(d+b'\xff'*(4*1024*1024-len(d)))" "$1" "$img"
timeout "${3:-20}" "$Q" -nographic -machine esp32 -m 4M -nic none -drive file="$img",if=mtd,format=raw \
  -serial file:"logs/qemu/$2.uart0.log" -monitor none > "logs/qemu/$2.stdout" 2>&1
echo "exit=$?" >> "logs/qemu/$2.stdout"
