"""Humidifier schematic wiring diagram (same layout style as the pump schematic).
Usage: python humidifier_sch.py <output.pdf>   (PNG: pdftoppm -png -r 108 -singlefile)"""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
W, H = 1200, 870
OUT = sys.argv[1]
c = canvas.Canvas(OUT, pagesize=(W, H)); c.setTitle("humidifier schematic wiring diagram")
TXT, NOTE = HexColor("#00008B"), HexColor("#444444")
BOXF, BOXS = HexColor("#FFFFE0"), HexColor("#8B0000")
P5, P12, GND, SIG, P33, CAPC = (HexColor(x) for x in ("#E07020", "#CC0000", "#000000", "#2E75B6", "#7030A0", "#2E7D32"))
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
    if side == "d":
        c.line(x, Y(y), x, Y(y + ln)); text(x, y - 5, name, 7.5, TXT, "c"); return (x, y + ln)
    if side == "u":
        c.line(x, Y(y - ln), x, Y(y)); text(x, y + 12, name, 7.5, TXT, "c"); return (x, y - ln)
def line(pts, col, w=1.6):
    c.setStrokeColor(col); c.setLineWidth(w); p = c.beginPath(); p.moveTo(pts[0][0], Y(pts[0][1]))
    for x, y in pts[1:]: p.lineTo(x, Y(y))
    c.drawPath(p, stroke=1, fill=0)
def dot(x, y, col): c.setFillColor(col); c.circle(x, Y(y), 2.6, stroke=0, fill=1)
def fuse(x, y, col):
    c.setStrokeColor(col); c.setFillColor(white); c.setLineWidth(1.3); c.rect(x - 5, Y(y + 14), 10, 28, stroke=1, fill=1)
def cap(x, y1, y2, col):
    m = (y1 + y2) / 2
    line([(x, y1), (x, m - 4)], col, 1.2); line([(x, m + 4), (x, y2)], col, 1.2)
    line([(x - 12, m - 4), (x + 12, m - 4)], col, 2.2)
    c.setStrokeColor(col); c.setLineWidth(2.2); p = c.beginPath(); p.moveTo(x - 12, Y(m + 7)); p.curveTo(x - 4, Y(m + 3), x + 4, Y(m + 3), x + 12, Y(m + 7)); c.drawPath(p)
    text(x - 24, m - 10, "+", 10, col, "l", "Helvetica-Bold")

text(W / 2, 34, "FYP mushroom chamber - humidifier schematic wiring diagram (sensor ESP32 + DHT22 + relay CH1 + USB humidifier)", 15, TXT, "c", "Helvetica-Bold")
text(W / 2, 52, "Rev A, 17 Dec 2026. Wiring for the humidifier test (step 3, PENDING). Code: sensorcode\\humidifier_control_code.", 8.5, NOTE, "c")

# U1 sensor ESP32
box(70, 150, 250, 470, "U1  NodeMCU-32S", "sensor ESP32 (USB to laptop, COM5)")
u18 = pin(250, 320, "GPIO18", "r"); ugnd = pin(250, 420, "GND", "r")
u33 = pin(110, 470, "3V3", "d"); u27 = pin(160, 470, "GPIO27", "d"); ug2 = pin(210, 470, "GND", "d")
text(160, 220, "Other relay and sensor", 7.5, NOTE, "c"); text(160, 232, "pins not shown", 7.5, NOTE, "c")
text(160, 252, "(GPIO19, 23, 25, 13, 14 held LOW)", 7, NOTE, "c")
# S1 DHT22
box(70, 570, 250, 670, "", "")
text(160, 690, "S1  DHT22 / AM2302 module", 10.5, TXT, "c", "Helvetica-Bold")
text(160, 704, "air RH and temperature, pull-up on the module", 7.5, NOTE, "c")
s1 = [pin(110, 570, "+", "u"), pin(160, 570, "OUT", "u"), pin(210, 570, "-", "u")]
line([u33, s1[0]], P33); line([u27, s1[1]], SIG); line([ug2, s1[2]], GND)
text(225, 528, "keep out of direct mist", 7, NOTE)
text(160, 650, "3.3 V, read every 5 s", 7, NOTE, "c")
# K1 relay
box(420, 150, 600, 470, "K1  relay module, channel 1", "SRD-05VDC-SL-C, trigger jumper on HIGH")
kin = pin(420, 320, "IN1", "l")
kdp = pin(470, 470, "DC+", "d"); kdm = pin(550, 470, "DC-", "d")
line([u18, kin], SIG); text(335, 315, "humidifier command (HIGH = ON)", 7, NOTE, "c")
kno = pin(600, 300, "NO1", "r"); kcom = pin(600, 340, "COM1", "r"); knc = pin(600, 380, "NC1", "r")
text(628, 383, "not used", 6.5, NOTE)
# PSU1 buck
box(420, 590, 600, 720, "", "")
text(510, 750, "PSU1  12 V to 5 V buck converter", 10.5, TXT, "c", "Helvetica-Bold")
text(510, 764, "set to 5.00 V with no load", 7.5, NOTE, "c")
bp_t = pin(470, 590, "+5 V", "u"); bg_t = pin(550, 590, "GND", "u")
bgl = pin(420, 660, "GND", "l")
bp = pin(600, 620, "+5 V", "r"); bg = pin(600, 680, "GND", "r")
text(510, 650, "IN: 12 V bus", 7, NOTE, "c"); text(510, 662, "(3 A input fuse, hardware.md)", 6.5, NOTE, "c")
line([bp_t, kdp], P5); line([bg_t, kdm], GND)
text(478, 532, "5 V coil supply", 7, NOTE)
line([ugnd, (340, 420), (340, 660), bgl], GND); text(346, 545, "common ground", 7, NOTE)
# + path: buck +5 V -> F1 -> COM1
line([bp, (700, 620), (700, 340), kcom], P5)
fuse(700, 470, P5)
text(716, 462, "F1  2 A fuse", 7, NOTE); text(716, 473, "(to be fitted: not in the", 6.5, NOTE); text(716, 483, "17 Dec bench test)", 6.5, NOTE)
# NO1 -> humidifier +
xr, xm = 810, 900
line([kno, (xr, 300), (xr, 430), (xm - 60, 430)], P12); text(705, 295, "switched +5 V", 7, NOTE, "c")
box(xm - 60, 400, xm + 60, 540, "M1  USB humidifier", "float type, ultrasonic atomizer")
text(xm - 54, 433, "+ VBUS (red)", 7.5, TXT); text(xm - 54, 523, "- GND (black)", 7.5, TXT)
text(xm, 465, "5 V, about 0.3-0.5 A", 7, NOTE, "c"); text(xm, 477, "mists when powered", 7, NOTE, "c")
line([(xm - 60, 520), (xr, 520), (xr, 680), bg], GND)
# C1 across the humidifier
xc = 1010
dot(xr, 360, P12); line([(xr, 360), (xc, 360)], P12, 1.2)
dot(xr, 610, GND); line([(xr, 610), (xc, 610)], GND, 1.2)
cap(xc, 360, 610, CAPC)
text(xc + 18, 476, "C1  100 uF, 16 V", 7, NOTE); text(xc + 18, 487, "electrolytic, + leg to + wire", 6.5, NOTE)
text(xc + 18, 497, "(to be fitted, at the device)", 6.5, NOTE)
# data table
rows = [("Item", "Value"), ("Relay channel", "CH1, IN1 = GPIO18"), ("Sensor", "DHT22 on GPIO27"),
        ("Supply", "5 V from the buck, 2 A fuse"), ("ON / OFF", "RH < 85 % / RH >= 90 % (30 s min)"),
        ("Safety", "OFF at RH 95 %, sensor ERR, 15 min max-on"), ("Manual", "H1 / H0, A = auto, HR = clear fault")]
tx, ty = 840, 640
text(tx, ty, "Humidifier channel data", 9, TXT, "l", "Helvetica-Bold")
for r, (a, b) in enumerate(rows):
    f = "Helvetica-Bold" if r == 0 else "Helvetica"
    text(tx, ty + 18 + r * 15, a, 7.5, NOTE if r == 0 else TXT, "l", f)
    text(tx + 80, ty + 18 + r * 15, b, 7.5, NOTE if r == 0 else TXT, "l", f)
notes = ["NOTES",
 "1. The relay contact (COM1-NO1) breaks the + side of the humidifier. NO is used, so the humidifier is OFF if the ESP32, the code or the 5 V coil supply fails.",
 "2. No flyback diode: the humidifier has its own driver board behind the USB input and is not a bare motor or coil. C1 smooths the inrush when the relay closes.",
 "3. The ESP32 runs from USB during testing (VIN empty: never USB and VIN together). Its GND is joined to the buck GND, and the relay coils take 5 V from the buck.",
 "4. Keep the DHT22 away from the direct mist (opposite side of the box, mid-height), and keep every wire joint above the water and out of the mist.",
 "5. F1 and C1 are not fitted in the 17 Dec bench test. Both must be fitted before any automatic or unattended run."]
for i, t in enumerate(notes): text(70, 790 + i * 14, t, 8 if i else 9, NOTE if i else TXT, "l", "Helvetica-Bold" if i == 0 else "Helvetica")
c.save(); print("wrote", OUT)
