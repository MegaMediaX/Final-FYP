#!/usr/bin/env bash
cd ~/Documents/Final-FYP/15-mold-v3
until ! pgrep -f "pip install -q torch" >/dev/null && ! pgrep -f fetch_mendeley >/dev/null && ! pgrep -f "agaricus.rar" >/dev/null; do sleep 15; done
echo READY; ls -la 01-data/raw/*/ | grep -E "zip|rar"
