"""Cooler (TEC) and battery-backup power path schematic wiring diagram (same style as the fans / humidifier schematics).
Usage: python cooler_sch.py <output.pdf>   (PNG: pdftoppm -png -r 108 -singlefile)"""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
W, H = 1200, 985
OUT = sys.argv[1]
c = canvas.Canvas(OUT, pagesize=(W, H)); c.setTitle("cooler schematic wiring diagram")
TXT, NOTE = HexColor("#00008B"), HexColor("#444444")
BOXF, BOXS = HexColor("#FFFFE0"), HexColor("#8B0000")
P5, P12, GND, SIG, P33, CAPC = (HexColor(x) for x in ("#E07020", "#CC0000", "#000000", "#2E75B6", "#7030A0", "#2E7D32"))
DARK = HexColor("#333333")
def Y(y): return H - y
def text(x, y, s, size=8, col=TXT, al="l", font="Helvetica"):
    c.setFont(font, size); c.setFillColor(col)
    {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[al](x, Y(y), s)
def box(x1, y1, x2, y2, title="", sub="", dash=False):
    c.setStrokeColor(BOXS); c.setFillColor(BOXF); c.setLineWidth(1.3)
    if dash: c.setDash(5, 3); c.setFillColor(white)
    c.rect(x1, Y(y2), x2 - x1, y2 - y1, stroke=1, fill=1); c.setDash()
    if title: text((x1 + x2) / 2, y1 - 8, title, 10.5, TXT, "c", "Helvetica-Bold")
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
def hop_line(x1, x2, y, hx, col, w=1.6):      # horizontal wire that hops over a vertical wire at hx
    line([(x1, y), (hx - 6, y)], col, w); line([(hx + 6, y), (x2, y)], col, w)
    c.setStrokeColor(col); c.setLineWidth(w); p = c.beginPath(); p.arc(hx - 6, Y(y) - 6, hx + 6, Y(y) + 6, 0, 180); c.drawPath(p)
def dot(x, y, col): c.setFillColor(col); c.circle(x, Y(y), 2.8, stroke=0, fill=1)
def hfuse(x, y, col, lab, sub=""):
    c.setStrokeColor(col); c.setFillColor(white); c.setLineWidth(1.3); c.rect(x - 14, Y(y + 5), 28, 10, stroke=1, fill=1)
    text(x, y - 9, lab, 7, TXT, "c", "Helvetica-Bold")
    if sub: text(x, y + 16, sub, 6.5, NOTE, "c")
def hdiode(x, y, lab, sub=""):            # anode left, cathode (bar) right
    c.setFillColor(DARK); p = c.beginPath()
    p.moveTo(x - 7, Y(y - 7)); p.lineTo(x - 7, Y(y + 7)); p.lineTo(x + 6, Y(y)); p.close(); c.drawPath(p, stroke=0, fill=1)
    line([(x + 7, y - 8), (x + 7, y + 8)], DARK, 2)
    text(x, y - 12, lab, 7, TXT, "c", "Helvetica-Bold")
    if sub: text(x, y + 19, sub, 6.5, NOTE, "c")
def cap(x, y1, y2, col):
    m = (y1 + y2) / 2
    line([(x, y1), (x, m - 4)], col, 1.2); line([(x, m + 4), (x, y2)], col, 1.2)
    line([(x - 12, m - 4), (x + 12, m - 4)], col, 2.2)
    c.setStrokeColor(col); c.setLineWidth(2.2); p = c.beginPath(); p.moveTo(x - 12, Y(m + 7)); p.curveTo(x - 4, Y(m + 3), x + 4, Y(m + 3), x + 12, Y(m + 7)); c.drawPath(p)
    text(x - 24, m - 10, "+", 10, col, "l", "Helvetica-Bold")
def gnd_sym(x, y):
    line([(x, y), (x, y + 10)], GND, 1.4)
    for i, hw in enumerate((10, 6, 2)): line([(x - hw, y + 10 + i * 4), (x + hw, y + 10 + i * 4)], GND, 1.4)

text(W / 2, 34, "FYP mushroom chamber - Peltier cooler / heater and battery-backup schematic wiring diagram (relay CH4-CH6, 4 x TEC1-12705)", 15, TXT, "c", "Helvetica-Bold")
text(W / 2, 52, "Rev E, 19 Dec 2026: TEC half 2 (CH6) polarity reversed = heater. Short manual runs passed 16 Dec; automatic not yet tested. Code: heat_cool_control_code.", 8.5, NOTE, "c")

# ---------------- U1 ----------------
box(60, 110, 220, 340, "U1  NodeMCU-32S", "sensor ESP32 (USB to laptop, COM5)")
g25 = pin(220, 175, "GPIO25", "r"); g13 = pin(220, 235, "GPIO13", "r"); g14 = pin(220, 295, "GPIO14", "r"); ug = pin(220, 320, "GND", "r")
for i, t in enumerate(["Control temperature:", "DHT22 air (GPIO27),", "DS18B20 average (GPIO33)", "as backup"]):
    text(140, 140 + i * 11, t, 6.8, NOTE, "c")
text(60, 358, "Other relay pins held LOW at boot:", 7, NOTE); text(60, 370, "GPIO18, 19, 23", 7, NOTE)

# ---------------- K1 ----------------
box(330, 110, 490, 340, "K1  relay module, CH4-CH6", "SRD-05VDC-SL-C, 10 A per channel, trigger HIGH")
i4 = pin(330, 175, "IN4", "l"); i5 = pin(330, 235, "IN5", "l"); i6 = pin(330, 295, "IN6", "l")
line([g25, i4], SIG); line([g13, i5], SIG); line([g14, i6], SIG)
text(275, 170, "cooler fans", 6.5, NOTE, "c"); text(275, 230, "TEC half 1", 6.5, NOTE, "c"); text(275, 290, "TEC half 2", 6.5, NOTE, "c")
no4 = pin(490, 150, "NO4", "r"); com4 = pin(490, 175, "COM4", "r")
no5 = pin(490, 210, "NO5", "r"); com5 = pin(490, 235, "COM5", "r")
no6 = pin(490, 270, "NO6", "r"); com6 = pin(490, 295, "COM6", "r")
text(410, 325, "NC4-NC6 not used", 6.5, NOTE, "c")
kdp = pin(370, 340, "DC+", "d"); kdm = pin(450, 340, "DC-", "d")

# ---------------- PSU1 buck ----------------
box(330, 410, 490, 470)
text(410, 445, "PSU1  12 V to 5 V buck", 8.5, TXT, "c", "Helvetica-Bold"); text(410, 458, "relay coils, 5.00 V", 7, NOTE, "c")
b5 = pin(370, 410, "+5 V", "u"); bg = pin(450, 410, "GND", "u")
line([kdp, b5], P5); line([kdm, bg], GND)
bgl = pin(330, 440, "GND", "l"); bin_ = pin(490, 440, "IN+", "r")
line([ug, (280, 320), (280, 440), bgl], GND); dot(280, 440, GND); gnd_sym(280, 440)
text(286, 478, "common ground = bus -", 6.5, NOTE)

# ---------------- 12 V bus + ----------------
BX = 660
line([(BX, 175), (BX, 645)], P12, 3.2)
text(BX + 6, 380, "12 V BUS +", 8, P12, "l", "Helvetica-Bold"); text(BX + 6, 392, "4 mm2", 7, NOTE)
for (y, com, lab, sub) in [(175, com4, "F3  2 A", "hot-side fans"), (235, com5, "F4  10 A", "TEC half 1"), (295, com6, "F5  10 A", "TEC half 2")]:
    line([(BX, y), com], P12, 2.4 if "10" in lab else 1.6); dot(BX, y, P12); hfuse(590, y, P12, lab, sub)
line([(BX, 440), bin_], P12); dot(BX, 440, P12); hfuse(590, 440, P12, "F6  3 A", "buck input")

# ---------------- loads ----------------
# hot-side fans
line([no4, (744, 150)], P12)
box(744, 125, 900, 185)
text(822, 148, "M4-M7  hot-side fans", 8.5, TXT, "c", "Helvetica-Bold"); text(822, 161, "4 x 80 mm, 12 V, about 0.8 A total", 6.8, NOTE, "c")
text(822, 174, "1N4007 across each fan (planned)", 6.5, NOTE, "c")
text(748, 145, "+", 9, P12, "l", "Helvetica-Bold")
fm = pin(900, 165, "-", "r"); line([fm, (1160, 165)], GND); dot(1160, 165, GND)
# TEC halves
for (y0, no, title, mods, cur) in [(195, no5, "CH5 - COOLING (A+B)", ("A", "B"), "about 7-8 A"), (255, no6, "CH6 - HEATING (C+D)", ("C", "D"), "about 7-8 A")]:
    hop_line(no[0], 744, no[1], BX, P12, 2.4)
    box(744, y0, 1000, y0 + 52)
    heat = mods[0] == "C"
    text(750, no[1] + 3, "-" if heat else "+", 9, P12, "l", "Helvetica-Bold")
    text(770, y0 + 14, title, 8.5, TXT, "l", "Helvetica-Bold")
    text(770, y0 + 27, "2 x TEC1-12705, REVERSED" if heat else "2 x TEC1-12705 in parallel", 6.8, P12 if heat else NOTE)
    text(770, y0 + 40, cur + " at 12 V (estimate)", 6.8, NOTE)
    for k, m in enumerate(mods):
        mx = 905 + k * 45
        c.setStrokeColor(DARK); c.setFillColor(HexColor("#DDEBF7")); c.setLineWidth(1); c.rect(mx - 17, Y(y0 + 44), 34, 34, stroke=1, fill=1)
        text(mx, y0 + 30, m, 10, TXT, "c", "Helvetica-Bold")
    tm = pin(1000, y0 + 40, "+ red" if heat else "-", "r"); line([tm, (1160, y0 + 40)], GND, 4); dot(1160, y0 + 40, GND)
text(1080, 230, "short, thick returns", 6.8, NOTE, "c"); text(1080, 290, "2.5 mm2, screw terminals", 6.8, NOTE, "c")
text(872, 330, "A, B: red = +. C, D wired the other way (black to NO6, red to bus -), so they heat the inside plate. CH5 and CH6 are never ON together.", 6.8, NOTE, "c")

# ---------------- bus - ----------------
GY = 830
line([(1160, 165), (1160, GY), (176, GY)], GND, 3.2)
text(1150, 700, "BUS -", 8, GND, "r", "Helvetica-Bold"); text(1150, 712, "(= pack -)", 7, NOTE, "r")

# ---------------- PSU2 ----------------
box(200, 505, 330, 585)
text(265, 532, "PSU2  12 V, 20 A", 8.5, TXT, "c", "Helvetica-Bold"); text(265, 545, "mains supply,", 6.8, NOTE, "c"); text(265, 556, "set to 13.6 V", 6.8, NOTE, "c")
pp = pin(330, 525, "+", "r"); pm = pin(200, 565, "-", "l")
line([pp, (BX, 525)], P12, 2.4); dot(BX, 525, P12)
hfuse(400, 525, P12, "F1  20 A", "supply +")
hdiode(560, 525, "D1  Schottky", "MBR3045PT class")
line([pm, (176, GY)], GND, 2.4)

# ---------------- battery pack, LVC, charger ----------------
box(200, 625, 330, 705)
text(265, 648, "BT1  battery pack", 8.5, TXT, "c", "Helvetica-Bold"); text(265, 661, "2 x 12 V, 20 Ah", 6.8, NOTE, "c"); text(265, 672, "in parallel (40 Ah)", 6.8, NOTE, "c")
bp = pin(330, 645, "+", "r"); bm = pin(330, 690, "-", "r")
hfuse(380, 645, P12, "F2  30 A", "pack +")
box(420, 620, 520, 685)
text(470, 643, "LVC1", 8.5, TXT, "c", "Helvetica-Bold"); text(470, 655, "low-voltage cut-off", 6.5, NOTE, "c"); text(470, 666, "11.5 V, >= 30 A", 6.5, NOTE, "c")
li = pin(420, 640, "IN+", "l"); lo = pin(520, 640, "OUT+", "r"); lg = pin(470, 685, "GND", "d")
line([bp, (354, 640), li], P12, 2.4)
line([lo, (BX, 640), (BX, 645)], P12, 2.4); dot(BX, 640, P12)
hdiode(595, 640, "D2  Schottky", "MBR3045PT class")
line([lg, (470, GY)], GND); dot(470, GY, GND)
line([bm, (354, GY)], GND, 3.2); dot(354, GY, GND)
# charger
box(200, 755, 330, 800)
text(265, 778, "CHG1  PWM charger", 8.5, TXT, "c", "Helvetica-Bold"); text(265, 790, "from mains, on pack terminals", 6.5, NOTE, "c")
cp = pin(230, 755, "+", "u"); cm = pin(300, 755, "-", "u")
bpc = pin(230, 705, "", "d"); bmc = pin(300, 705, "", "d")
line([cp, bpc], P12); line([cm, bmc], GND)
dot(176, GY, GND)
text(520, 600, "Bus about 13.0 V on mains (13.6 V minus the diode drop)", 6.8, NOTE, "c")

# ---------------- C1 ----------------
line([(BX, 600), (740, 600)], P12); dot(BX, 600, P12)
cap(740, 600, GY, CAPC); dot(740, GY, GND)
text(762, 700, "C1  2200 uF, 25 V", 7, TXT, "l", "Helvetica-Bold"); text(762, 712, "at the cooler", 6.5, NOTE)

# ---------------- data table ----------------
rows = [("Item", "Value"), ("Relays", "CH4 fans GPIO25 | CH5 TEC A+B GPIO13 | CH6 TEC C+D GPIO14"),
        ("Fuses", "F3 2 A, F4 10 A, F5 10 A, F1 20 A, F2 30 A, F6 3 A"),
        ("Cooler current", "14-16 A at 12 V (estimate, to be measured)"),
        ("Cooling", "CH5: ON above 25.0 C, OFF at 18.0 C (tavg)"),
        ("Heating", "CH6: ON below 18.0 C, OFF at 20.0 C; max 5 min ON, 3 min rest"),
        ("Timing", "fans lead 10 s, run on 60 s; 10 min wait between cool and heat"),
        ("Manual", "C1/C0 cool, HT1/HT0 heat, CF, CA (cool), CB (heat)"),
        ("Battery runtime", "about 1-2 h with the cooler (estimate)")]
tx, ty = 790, 370
text(tx, ty, "Cooler channel data", 9, TXT, "l", "Helvetica-Bold")
for r, (a, b) in enumerate(rows):
    f = "Helvetica-Bold" if r == 0 else "Helvetica"
    text(tx, ty + 18 + r * 14, a, 7.2, NOTE if r == 0 else TXT, "l", f)
    text(tx + 72, ty + 18 + r * 14, b, 7.2, NOTE if r == 0 else TXT, "l", f)

# ---------------- heating mode note ----------------
box(790, 545, 1130, 672, dash=True)
for i, t in enumerate(["HEATING MODE (from 19 Dec 2026)",
                       "TEC half 2 (C+D) polarity reversed: it pumps heat INTO the box.",
                       "Gives about 110-140 W, 2-10x what the bare box needs.",
                       "Limits: PP about 100 C, kit housing 60 C, mushrooms 30 C.",
                       "Stuck ON, bare box: air 40-50 C, plate 80-110 C -> damage.",
                       "So the code: 5 min max ON, OFF at 20 C, ALERT above 27 C.",
                       "CH5 and CH6 interlocked; 10 min wait between modes.",
                       "See the cooler report, section 10 (heat-limit study)."]):
    text(800, 562 + i * 13, t, 7.5 if i else 8, TXT if i == 0 else NOTE, "l", "Helvetica-Bold" if i == 0 else "Helvetica")

notes = ["NOTES",
 "1. Each relay channel is rated 10 A, so the four TEC1-12705 modules are split into two halves (A+B on CH5 = cooling, C+D on CH6 = heating, polarity reversed), each with its own 10 A fuse.",
 "2. The relay contacts (COM-NO) break the + side. NO is used, so every TEC and fan is OFF if the ESP32, the code or the 5 V coil supply fails. Fuses sit on the + wire, close to the bus.",
 "3. TEC returns (A, B black; C, D red) go straight to bus - / pack - with short 2.5 mm2 wire on screw terminals: no breadboard, dupont or twisted joints (16 Dec incident). Voltage drop pack - to TEC - under 0.1 V while running.",
 "4. A TEC relay may close only while the hot-side fans (CH4) run, in cooling and in heating. The fans start 10 s first and run on 60 s after; CH5 and CH6 are interlocked in the code.",
 "5. Power path: PSU2 at 13.6 V -> F1 -> D1 and pack + -> F2 -> LVC1 -> D2 meet on bus +; the higher source carries the load. D1/D2 need a heatsink (about 8-10 W each at 15 A). One common bus -.",
 "6. Fit all fuses before any automatic or unattended run. Measure the real cooler current at 12 V and the battery runtime before the fuse and wire sizes are final."]
for i, t in enumerate(notes): text(60, 872 + i * 14, t, 7.8 if i else 9, NOTE if i else TXT, "l", "Helvetica-Bold" if i == 0 else "Helvetica")
c.save(); print("wrote", OUT)
