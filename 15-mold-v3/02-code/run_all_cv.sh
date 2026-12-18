#!/usr/bin/env bash
cd ~/Documents/Final-FYP/15-mold-v3
for c in C1 C2 C3 C4 C5 C6 C7 C8; do .venv/bin/python -I 02-code/train_cv.py $c > 03-results/cv-$c.log 2>&1; done; echo ALLDONE > 03-results/cv-done.flag
