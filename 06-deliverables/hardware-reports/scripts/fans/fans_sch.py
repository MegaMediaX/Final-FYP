"""Chamber fans schematic wiring diagram (same layout style as the pump schematic).
Usage: python humidifier_sch.py <output.pdf>   (PNG: pdftoppm -png -r 108 -singlefile)"""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
W, H = 1200, 900
OUT = sys.argv[1]
c = canvas.Canvas(OUT, pagesize=(W, H)); c.setTitle("fans schematic wiring diagram")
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

def diode(x, y1, y2, col):           # cathode (bar) at the top = + side
    line([(x, y1), (x, y2)], col, 1.2); m = (y1 + y2) / 2
    c.setFillColor(HexColor("#333333")); p = c.beginPath()
    p.moveTo(x - 7, Y(m + 6)); p.lineTo(x + 7, Y(m + 6)); p.lineTo(x, Y(m - 6)); p.close(); c.drawPath(p, stroke=0, fill=1)
    line([(x - 8, m - 7), (x + 8, m - 7)], HexColor("#333333"), 2)

text(W / 2, 34, "FYP mushroom chamber - chamber fans schematic wiring diagram (sensor ESP32 + relay CH2 + intake and exhaust fans)", 15, TXT, "c", "Helvetica-Bold")
text(W / 2, 52, "Rev A, 17 Dec 2026. Wiring for the fan test (step 2, PENDING). Code: sensorcode\\fan_control_code.", 8.5, NOTE, "c")
# U1
box(70, 150, 250, 470, "U1  NodeMCU-32S", "sensor ESP32 (USB to laptop, COM5)")
u19 = pin(250, 320, "GPIO19", "r"); ugnd = pin(250, 420, "GND", "r")
for i, t in enumerate(["Sensors used by the fan code", "(already tested, wiring unchanged):", "DHT22 DATA -> GPIO27", "MH-Z14A TXD -> GPIO16, RXD -> GPIO17",
                       "", "Other relay pins held LOW:", "GPIO18, 23, 25, 13, 14"]):
    text(160, 200 + i * 13, t, 7, NOTE, "c")
# K1
box(420, 150, 600, 470, "K1  relay module, channel 2", "SRD-05VDC-SL-C, trigger jumper on HIGH")
kin = pin(420, 320, "IN2", "l"); kdp = pin(470, 470, "DC+", "d"); kdm = pin(550, 470, "DC-", "d")
line([u19, kin], SIG); text(335, 315, "fan command (HIGH = ON)", 7, NOTE, "c")
kno = pin(600, 300, "NO2", "r"); kcom = pin(600, 340, "COM2", "r"); knc = pin(600, 380, "NC2", "r")
text(628, 383, "not used", 6.5, NOTE)
# PSU1 buck (relay coils)
box(420, 590, 600, 720, "", "")
text(510, 750, "PSU1  12 V to 5 V buck converter", 10.5, TXT, "c", "Helvetica-Bold")
text(510, 764, "relay coil supply, set to 5.00 V", 7.5, NOTE, "c")
bp_t = pin(470, 590, "+5 V", "u"); bg_t = pin(550, 590, "GND", "u"); bgl = pin(420, 660, "GND", "l")
text(510, 650, "IN: 12 V bus", 7, NOTE, "c"); text(510, 662, "(3 A input fuse, hardware.md)", 6.5, NOTE, "c")
line([bp_t, kdp], P5); line([bg_t, kdm], GND); text(478, 532, "5 V coil supply", 7, NOTE)
line([ugnd, (340, 420), (340, 660), bgl], GND); text(346, 545, "common ground", 7, NOTE)
# PSU2 12 V supply
box(680, 700, 900, 780, "", "")
text(790, 800, "PSU2  12 V supply (main bus)", 10.5, TXT, "c", "Helvetica-Bold")
text(790, 814, "20 A, set to 13.5-13.8 V; battery backup via diodes", 7.5, NOTE, "c")
p12 = pin(700, 700, "+12 V", "u"); g12 = pin(860, 700, "GND", "u")
line([p12, (700, 340), kcom], P12)
fuse(700, 500, P12)
text(692, 492, "F2  2 A fuse", 7, NOTE, "r"); text(692, 503, "(chamber fans)", 6.5, NOTE, "r")
# NO2 -> + bus
line([kno, (740, 300), (740, 380), (1130, 380)], P12); text(690, 295, "switched +12 V", 7, NOTE, "c")
fans = [(780, "M2  intake fan"), (960, "M3  exhaust fan")]
for x0, name in fans:
    box(x0, 430, x0 + 120, 540, "", "")
    text(x0 + 60, 475, name, 9.5, TXT, "c", "Helvetica-Bold"); text(x0 + 60, 489, "12 V, about 0.21 A", 7, NOTE, "c")
    pp = pin(x0 + 30, 430, "+ red", "u"); pm = pin(x0 + 90, 540, "- black", "d")
    line([pp, (x0 + 30, 380)], P12); dot(x0 + 30, 380, P12)
    line([pm, (x0 + 90, 620)], GND); dot(x0 + 90, 620, GND)
    text(x0 + 60, 520, "tach wire (if any): not used", 6, NOTE, "c")
line([(860, 620), (1130, 620)], GND); line([g12, (860, 620)], GND); dot(860, 620, GND)
for xd, lab in [(930, "D2"), (1130, "D3")]:
    if xd != 1130: dot(xd, 380, P12); dot(xd, 620, GND)
    diode(xd, 380, 620, CAPC)
    text(xd + 10, 600, lab, 7.5, TXT, "l", "Helvetica-Bold")
text(1035, 650, "D2, D3  1N4007 across each fan, stripe (bar) to +", 7, NOTE, "c")
text(1035, 661, "C (optional): 100 uF, 25 V across the fan pair", 7, NOTE, "c")
# data table
rows = [("Item", "Value"), ("Relay channel", "CH2, IN2 = GPIO19"), ("Supply", "12 V bus, 2 A fuse"),
        ("Current", "about 0.42 A for both fans"), ("CO2", "> 1000 ppm: 30 s ON / 120 s pause, until < 800"),
        ("Temp / RH", "> 26 C or > 95 %: continuous"), ("Manual", "F1 / F0, A = auto")]
tx, ty = 70, 610
text(tx, ty, "Fan channel data", 9, TXT, "l", "Helvetica-Bold")
for r, (a, b) in enumerate(rows):
    f = "Helvetica-Bold" if r == 0 else "Helvetica"
    text(tx, ty + 18 + r * 15, a, 7.5, NOTE if r == 0 else TXT, "l", f)
    text(tx + 70, ty + 18 + r * 15, b, 7.5, NOTE if r == 0 else TXT, "l", f)
notes = ["NOTES",
 "1. The relay contact (COM2-NO2) breaks the + side of both fans. NO is used, so the fans are OFF if the ESP32, the code or the 5 V coil supply fails.",
 "2. The two fans are in parallel on one channel. D2 and D3 clamp the voltage spike when the relay opens: stripe (cathode) on the + wire. Reversed, a diode shorts the 12 V supply.",
 "3. 12 V GND, buck GND and ESP32 GND are one common ground. The ESP32 runs from USB during testing (never USB and VIN together).",
 "4. Point the intake fan in and the exhaust fan out, on opposite sides of the box, and keep both away from the DHT22 so the airflow does not skew the RH reading.",
 "5. F2 must be fitted before any automatic or unattended run. Keep the TEC (CH5, CH6) wiring disconnected during this test."]
for i, t in enumerate(notes): text(70, 832 + i * 13, t, 8 if i else 9, NOTE if i else TXT, "l", "Helvetica-Bold" if i == 0 else "Helvetica")
c.save(); print("wrote", OUT)
