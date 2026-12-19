"""Water level float switch schematic wiring diagram (same style as the other schematics).
Usage: python water_level_sch.py <output.pdf>   (PNG: pdftoppm -png -r 108 -singlefile)"""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
W, H = 1200, 700
OUT = sys.argv[1]
c = canvas.Canvas(OUT, pagesize=(W, H)); c.setTitle("water level schematic wiring diagram")
TXT, NOTE = HexColor("#00008B"), HexColor("#444444")
BOXF, BOXS = HexColor("#FFFFE0"), HexColor("#8B0000")
GND, SIG, P33, RES = (HexColor(x) for x in ("#000000", "#2E75B6", "#7030A0", "#2E7D32"))
def Y(y): return H - y
def text(x, y, s, size=8, col=TXT, al="l", font="Helvetica"):
    c.setFont(font, size); c.setFillColor(col)
    {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[al](x, Y(y), s)
def box(x1, y1, x2, y2, title, sub=""):
    c.setStrokeColor(BOXS); c.setFillColor(BOXF); c.setLineWidth(1.3)
    c.rect(x1, Y(y2), x2 - x1, y2 - y1, stroke=1, fill=1)
    text((x1 + x2) / 2, y1 - 8, title, 10.5, TXT, "c", "Helvetica-Bold")
    if sub: text((x1 + x2) / 2, y1 - 22, sub, 7.5, NOTE, "c")
def pin(x, y, name, side, ln=24):
    c.setStrokeColor(BOXS); c.setLineWidth(0.8)
    if side == "r":
        c.line(x, Y(y), x + ln, Y(y)); text(x - 4, y + 3, name, 7.5, TXT, "r"); return (x + ln, y)
    if side == "l":
        c.line(x - ln, Y(y), x, Y(y)); text(x + 4, y + 3, name, 7.5, TXT); return (x - ln, y)
def line(pts, col, w=1.6):
    c.setStrokeColor(col); c.setLineWidth(w); p = c.beginPath(); p.moveTo(pts[0][0], Y(pts[0][1]))
    for x, y in pts[1:]: p.lineTo(x, Y(y))
    c.drawPath(p, stroke=1, fill=0)
def dot(x, y, col): c.setFillColor(col); c.circle(x, Y(y), 2.8, stroke=0, fill=1)

text(W / 2, 34, "FYP mushroom chamber - water level schematic wiring diagram (sensor ESP32 + float switch)", 15, TXT, "c", "Helvetica-Bold")
text(W / 2, 52, "Rev A, 18 Dec 2026. As tested on 18 Dec (PASS). Code: water_level_calibration (test), WATER LEVEL MODULE in the main sketch.", 8.5, NOTE, "c")
box(80, 150, 300, 470, "U1  NodeMCU-32S", "sensor ESP32")
u33 = pin(300, 220, "3V3", "r"); u36 = pin(300, 320, "GPIO36 (SVP)", "r"); ug = pin(300, 420, "GND", "r")
text(190, 300, "ADC1, input only,", 7.5, NOTE, "c"); text(190, 312, "no internal pull-up", 7.5, NOTE, "c")
text(190, 340, "12-bit: 0 = open, 4095 = closed", 7.5, NOTE, "c")
# float switch
box(620, 150, 840, 300, "S1  float level switch", "150 mm, M10, reed switch, 0.5 A max")
sa = pin(620, 200, "wire 1", "l"); sb = pin(620, 260, "wire 2", "l")
c.setStrokeColor(TXT); c.setLineWidth(1.6)
c.line(700, Y(230), 740, Y(215)); dot(700, 230, TXT); dot(760, 230, TXT)
text(730, 252, "reed contact", 7.5, NOTE, "c"); text(730, 275, "mounted NO (float flipped): closed = water OK", 7, NOTE, "c")
line([u33, (450, 220), (450, 200), sa], P33); text(420, 196, "+3.3 V", 7.5, NOTE)
line([sb, (520, 260), (520, 320), u36], SIG); text(420, 316, "switch output", 7.5, NOTE)
# resistor
dot(520, 320, SIG)
line([(520, 320), (520, 350)], SIG, 1.4)
c.setStrokeColor(RES); c.setFillColor(white); c.setLineWidth(1.4); c.rect(510, Y(410), 20, 60, stroke=1, fill=1)
text(540, 375, "R1  560 Ohm pull-down", 7.5, NOTE); text(540, 387, "6 mA when the switch is closed", 7, NOTE)
line([(520, 410), (520, 420), ug], GND); dot(520, 420, GND)
rows = [("Item", "Value"), ("Input", "GPIO36 (SVP), analogRead 32 samples"), ("Closed", "raw about 4095 (3.3 V)"),
        ("Open", "raw about 0 (0 V)"), ("Threshold", "2000, 3 equal reads (debounce)"), ("Fail-safe", "broken wire reads LOW = alert")]
tx, ty = 880, 380
text(tx, ty, "Water level channel data", 9, TXT, "l", "Helvetica-Bold")
for r, (a, b) in enumerate(rows):
    f = "Helvetica-Bold" if r == 0 else "Helvetica"
    text(tx, ty + 18 + r * 15, a, 7.5, NOTE if r == 0 else TXT, "l", f); text(tx + 70, ty + 18 + r * 15, b, 7.5, NOTE if r == 0 else TXT, "l", f)
notes = ["NOTES",
 "1. Solder or screw the two float wires to the pins. Thin stranded wire in breadboard holes gave no contact on 18 Dec (the fault found in the test).",
 "2. The float is mounted upside down (NO), so the switch is closed only when the water is high enough. A broken wire then reads LOW and raises the alert.",
 "3. The switch acts about 3 mm above the bottom stop of the float. Fit the float so this point is above the pump inlet.",
 "4. GPIO36 is on ADC1, so it can still be read while Wi-Fi is on."]
for i, t in enumerate(notes): text(80, 560 + i * 16, t, 8.5 if i else 9, NOTE if i else TXT, "l", "Helvetica-Bold" if i == 0 else "Helvetica")
c.save(); print("wrote", OUT)
