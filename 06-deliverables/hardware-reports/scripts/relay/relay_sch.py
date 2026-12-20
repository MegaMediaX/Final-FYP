"""Relay schematic wiring diagram (PDF + PNG).  Usage: python relay_sch.py <output folder> [...]"""
import sys, os, shutil
import fitz
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

NAME = "relay schematic wiring diagram"
W, H = 1800, 1270
NAVY, BOX, EDGE = HexColor("#00008B"), HexColor("#FFFFE0"), HexColor("#8B0000")
GREY, BLUE, BLACK = HexColor("#444444"), HexColor("#1F4E9C"), HexColor("#000000")
R12, R5 = HexColor("#D00000"), HexColor("#E06C10")

def build(pdf):
    c = canvas.Canvas(pdf, pagesize=(W, H))

    def text(x, y, s, size=12, col=GREY, bold=False, align="l"):
        c.setFillColor(col)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[align](x, H - y, s)

    def line(pts, col, w=2):
        c.setStrokeColor(col); c.setLineWidth(w)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            c.line(x1, H - y1, x2, H - y2)

    def dot(x, y, col):
        c.setFillColor(col); c.circle(x, H - y, 4, stroke=0, fill=1)

    def box(x1, y1, x2, y2):
        c.setStrokeColor(EDGE); c.setFillColor(BOX); c.setLineWidth(2)
        c.rect(x1, H - y2, x2 - x1, y2 - y1, stroke=1, fill=1)

    text(910, 52, "FYP mushroom chamber - relay schematic wiring diagram (sensor ESP32 + camera ESP32 + 8-channel relay board)", 22, NAVY, True, "c")
    text(910, 79, "Rev D, 19 Dec 2026. CH2 = pump (5 V), CH3 = chamber fans, CH5 = LED strips, CH6 = heating, CH7 = cooling.", 13, align="c")

    box(92, 153, 351, 282)
    text(222, 121, "relay coil supply", 11, align="c"); text(222, 142, "PSU3  5 V buck converter", 17, NAVY, True, "c")
    box(92, 344, 351, 896)
    text(222, 312, "sensor ESP32", 11, align="c"); text(222, 333, "U1  NodeMCU-32S", 17, NAVY, True, "c")
    box(92, 946, 351, 1069)
    text(222, 916, "camera board", 11, align="c"); text(222, 937, "U2  camera ESP32", 17, NAVY, True, "c")
    box(642, 161, 1069, 1069)
    text(856, 128, "opto-isolated, SRD-05VDC-SL-C relays, trigger jumpers on High", 11, align="c")
    text(856, 150, "K1  8-channel 5 V relay module", 17, NAVY, True, "c")

    line([(351, 199), (642, 199)], R5); text(496, 191, "5 V coil supply", 11, align="c")
    text(344, 203, "+5 V", 12, NAVY, align="r"); text(648, 203, "DC+", 12, NAVY)
    text(344, 249, "GND", 12, NAVY, align="r"); text(648, 249, "DC-", 12, NAVY)
    line([(351, 245), (642, 245)], BLACK)
    line([(351, 375), (488, 375)], BLACK); line([(488, 245), (488, 1039), (351, 1039)], BLACK)
    dot(488, 245, BLACK); dot(488, 375, BLACK)
    text(498, 313, "common GND", 10)
    text(344, 379, "GND", 12, NAVY, align="r"); text(344, 1043, "GND", 12, NAVY, align="r")

    ys = [428, 505, 581, 657, 734, 810, 887, 963]
    inputs = {1: ("GPIO18", "humidifier"), 2: ("GPIO19", "pump"), 3: ("GPIO23", "chamber fans"),
              4: ("GPIO25", "hot-side fans"), 6: ("GPIO14", "heating"), 7: ("GPIO13", "cooling")}
    for n, y in enumerate(ys, 1):
        text(648, y + 4, "IN%d" % n, 12, NAVY)
        text(856, y + 4, "relay CH%d" % n + (" (not connected)" if n == 8 else ""), 11, align="c")
        if n in inputs:
            pin, label = inputs[n]
            line([(351, y), (642, y)], BLUE); text(344, y + 4, pin, 12, NAVY, align="r")
            text(527, y - 6, label, 11, align="c")
    line([(351, 986), (580, 986), (580, 734), (642, 734)], BLUE)
    text(344, 990, "GPIO27", 12, NAVY, align="r"); text(527, 728, "LED strips", 11, align="c")

    loads = ["+ to humidifier (5 V)",
             "+ to water pump SHX-150 (5 V)",
             "+ to chamber fans: intake + exhaust (12 V)",
             "+ to cooler hot-side fans: 4 x 80 mm (12 V, about 0.8 A)",
             "+ to imaging LED strips (12 V)",
             "TEC C+D, heating, reversed: NO6 to black, red to 0 V (12 V, about 7.8 A)",
             "+ to TEC A+B, cooling (12 V, about 7.8 A)",
             "spare"]
    five = (1, 2)
    for n, y in enumerate(ys, 1):
        no, com = y - 12, y + 12
        col = R5 if n in five else R12
        text(1062, no + 4, "NO%d" % n, 12, NAVY, align="r"); text(1062, com + 4, "COM%d" % n, 12, NAVY, align="r")
        if n < 8:
            line([(1069, no), (1222, no)], col)
            line([(1069, com), (1138, com)], col, 3)
        text(1230, no + 4, loads[n - 1], 11, NAVY if n < 8 else GREY)

    line([(1208, 351), (1138, 351), (1138, ys[1] + 12)], R5, 3)
    dot(1138, ys[0] + 12, R5); dot(1138, ys[1] + 12, R5)
    box(1208, 329, 1466, 374); text(1337, 357, "+5 V  (5 V COM group)", 12, NAVY, True, "c")
    text(1208, 391, "Load - wires go to the 0 V of their own supply.", 11)

    line([(1138, ys[2] + 12), (1138, 1093)], R12, 3)
    line([(1138, 1093), (1208, 1093)], R12, 6)
    for y in ys[2:7]:
        dot(1138, y + 12, R12)
    text(1150, ys[6] + 36, "12 V COM group (CH3-CH7)", 11, R12, True)
    text(1150, 1010, "the 12 V feed carries all 12 V loads,", 11, R12)
    text(1150, 1027, "so use 2.5 mm2 or thicker wire", 11, R12)
    box(1208, 1070, 1466, 1115); text(1337, 1098, "+12 V main supply", 12, NAVY, True, "c")

    text(92, 1160, "NOTES", 13, NAVY, True)
    notes = [
        "1. Jumpers on High: a relay is ON when its IN pin is HIGH (3.3 V). A short blip of about 2 s is still seen when the supply comes on.",
        "2. DC+ comes from the 5 V buck (about 72 mA per coil). DC- and both ESP32 GNDs are joined. IN5 is driven by the camera board.",
        "3. Two separate COM groups: CH1-CH2 on +5 V, CH3-CH7 on +12 V. Never join them. Loads use COM and NO. NC terminals not used.",
        "4. 12 V link order on the board: supply into COM5, then COM6, COM7, COM4, COM3. Wires that cross without a dot are not connected.",
    ]
    for i, s in enumerate(notes):
        text(92, 1183 + 23 * i, s, 12)
    c.showPage(); c.save()

if __name__ == "__main__":
    outs = sys.argv[1:] or ["."]
    first = os.path.join(outs[0], NAME + ".pdf")
    build(first)
    fitz.open(first)[0].get_pixmap().save(os.path.join(outs[0], NAME + ".png"))
    for d in outs[1:]:
        for ext in (".pdf", ".png"):
            shutil.copy2(os.path.join(outs[0], NAME + ext), os.path.join(d, NAME + ext))
    print("written to", outs)
