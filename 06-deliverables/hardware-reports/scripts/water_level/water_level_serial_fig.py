"""Draws the Serial Monitor figure for the water level report from the test-5 values (18 Dec 2026)."""
import sys
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]
lines = ["=== FYP sensor board: water level calibration (read-only, all relays OFF) ===",
         "Float at the bottom 20 s, then at the top 20 s, then in between.",
         "LVL,raw=4095,mv=3155,...,min=4095,max=4095,state=SHORT    <- float DOWN, switch closed",
         "LVL,raw=4095,mv=3155,...,min=4095,max=4095,state=SHORT",
         "LVL,raw=4095,mv=3155,...,min=4095,max=4095,state=SHORT",
         "LVL,raw=0,mv=142,...,min=0,max=0,state=OPEN                <- float UP, switch open",
         "LVL,raw=0,mv=142,...,min=0,max=0,state=OPEN",
         "LVL,raw=0,mv=142,...,min=0,max=0,state=OPEN",
         "LVL,raw=4095,mv=3155,...,min=4095,max=4095,state=SHORT    <- float DOWN again: clean change, no bounce"]
try: f = ImageFont.truetype("DejaVuSansMono.ttf", 18)
except OSError: f = ImageFont.load_default()
W, lh = 1250, 28
im = Image.new("RGB", (W, 60 + lh * len(lines) + 20), "#1e1e1e"); d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 40], fill="#333333"); d.text((14, 10), "Serial Monitor  -  COM5  -  115200 baud", font=f, fill="#dddddd")
for i, t in enumerate(lines):
    d.text((14, 56 + i * lh), t, font=f, fill="#9cdcfe" if t.startswith("LVL") else "#d4d4d4")
im.save(OUT); print("wrote", OUT)
