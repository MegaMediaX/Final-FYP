"""Camera board schematic wiring diagram (same layout style as the pump schematic).
Usage: python camera_sch.py <output.pdf>   (PNG: pdftoppm -png -r 108 -singlefile)"""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
W, H = 1200, 980
OUT = sys.argv[1]
c = canvas.Canvas(OUT, pagesize=(W, H)); c.setTitle("camera schematic wiring diagram")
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

def hfuse(x, y, col, label):
    c.setStrokeColor(col); c.setFillColor(white); c.setLineWidth(1.3); c.rect(x - 14, Y(y + 5), 28, 10, stroke=1, fill=1)
    text(x, y - 9, label, 6.8, NOTE, "c")

text(W / 2, 34, "FYP mushroom chamber - camera board schematic wiring diagram (camera ESP32 + 2 ESP32-CAM + DS3231)", 15, TXT, "c", "Helvetica-Bold")
text(W / 2, 52, "Rev C, 17 Dec 2026. Cameras on the 12 V to 5 V buck; imaging light on relay CH7 (IN7 = GPIO27). Code: camerascode v2.1. Camera 1 and 2 link tests PASSED.", 8.5, NOTE, "c")

# U1 camera board
box(70, 140, 250, 700, "U1  NodeMCU-32S", "camera ESP32 (USB to laptop only)")
u16 = pin(250, 170, "GPIO16 RX2", "r"); u17 = pin(250, 200, "GPIO17 TX2", "r")
u25 = pin(250, 330, "GPIO25 RX1", "r"); u26 = pin(250, 360, "GPIO26 TX1", "r")
u21 = pin(250, 470, "GPIO21 SDA", "r"); u22 = pin(250, 495, "GPIO22 SCL", "r")
u33 = pin(250, 520, "3V3", "r"); ug = pin(250, 545, "GND", "r")
u27 = pin(250, 640, "GPIO27", "r")
for i, t in enumerate(["Powered from the laptop USB.", "VIN / 5V pin NOT connected.", "Never USB and VIN together."]):
    text(160, 230 + i * 13, t, 7, NOTE, "c")

# cameras
def camera(y0, name, sub, rx, tx):
    box(480, y0, 640, y0 + 120, name, sub)
    a = pin(480, y0 + 30, "U0T (IO1)", "l"); b = pin(480, y0 + 60, "U0R (IO3)", "l")
    p5 = pin(640, y0 + 30, "5V", "r"); g = pin(640, y0 + 90, "GND", "r")
    text(560, y0 + 108, "IO0 open (GND only to flash)", 6.5, NOTE, "c")
    line([rx, a], SIG); line([tx, b], SIG)
    return p5, g
c1p, c1g = camera(140, "U2  ESP32-CAM  CAM1", "short end wall A", u16, u17)
c2p, c2g = camera(300, "U3  ESP32-CAM  CAM2", "short end wall B (opposite)", u25, u26)
text(365, 165, "CAM1 data", 6.5, NOTE, "c"); text(365, 325, "CAM2 data", 6.5, NOTE, "c")

# DS3231
box(480, 450, 640, 570, "U4  DS3231 RTC", "CR2032 backup cell")
d_sda = pin(480, 470, "SDA", "l"); d_scl = pin(480, 495, "SCL", "l"); d_vcc = pin(480, 520, "VCC", "l"); d_g = pin(480, 545, "GND", "l")
d_g2 = pin(640, 545, "GND", "r")
line([u21, d_sda], P33); line([u22, d_scl], P33); line([u33, d_vcc], P33); line([ug, d_g], GND)

# 5 V and GND rails from the buck
RX5, RXG = 800, 860
for (p5, g, fy, lab) in [(c1p, c1g, 170, "F1  1 A"), (c2p, c2g, 330, "F2  1 A")]:
    line([p5, (RX5, p5[1])], P5); hfuse(735, p5[1], P5, lab); dot(RX5, p5[1], P5)
    line([g, (RXG, g[1])], GND); dot(RXG, g[1], GND)
    cap(690, p5[1] + 8, g[1] - 8, CAPC); dot(690, p5[1], P5); dot(690, g[1], GND)
    line([(690, p5[1]), (690, p5[1] + 8)], CAPC, 1.2); line([(690, g[1] - 8), (690, g[1])], CAPC, 1.2)
    text(704, p5[1] + 36, "470 uF 10 V", 6.5, NOTE); text(704, p5[1] + 46, "+ 100 nF", 6.5, NOTE)
line([d_g2, (RXG, 545)], GND); dot(RXG, 545, GND)
text(740, 560, "common ground", 7, NOTE, "c")

box(760, 720, 960, 820, "", "")
text(860, 845, "PSU1  12 V to 5 V buck converter (shared)", 10, TXT, "c", "Helvetica-Bold")
text(860, 858, "set to 5.00 V; 1000 uF on output; 3 A fuse on 12 V input", 7.5, NOTE, "c")
b5 = pin(RX5, 720, "+5 V", "u"); bg = pin(RXG, 720, "GND", "u")
text(860, 770, "IN: 12 V bus", 7, NOTE, "c")
line([(RX5, 170), b5], P5); line([(RXG, 230), bg], GND)
line([(RX5, 600), (1000, 600)], P5); dot(RX5, 600, P5)
text(1010, 596, "to relay coils, pump (CH3),", 7, NOTE); text(1010, 608, "humidifier (CH1), sensor ESP32", 7, NOTE)

# imaging light: relay module + 2 LED strips
box(480, 610, 640, 700, "K1  relay board, channel 7", "8-ch SRD-05VDC board, trigger on HIGH")
kin = pin(480, 640, "IN7", "l"); kvcc = pin(480, 670, "DC+", "l")
kg = pin(640, 680, "DC-", "r"); kcom = pin(540, 700, "COM7", "d"); kno = pin(600, 700, "NO7", "d")
line([u27, kin], SIG); text(365, 636, "light command", 6.5, NOTE, "c")
line([kvcc, (420, 670), (420, 585), (RX5, 585)], P5); dot(RX5, 585, P5)
text(430, 581, "+5 V from buck (relay board coil supply, already wired)", 6.5, NOTE)
line([kg, (RXG, 680)], GND); dot(RXG, 680, GND)
box(300, 790, 700, 850, "", "")
text(500, 812, "LS1, LS2  two 12 V LED strips in parallel (imaging light)", 8.5, TXT, "c", "Helvetica-Bold")
text(500, 826, "each + through about 22 ohm; ON only during a capture", 7, NOTE, "c")
lp = pin(600, 790, "LED+", "u"); lm = pin(680, 850, "LED-", "d")
line([kno, lp], P12, 1.4)
line([kcom, (540, 760), (200, 760), (200, 880)], P12); hfuse(200, 820, P12, "F3  1 A"); text(195, 892, "+12 V bus", 7, TXT, "c")
line([lm, (680, 890), (1000, 890)], GND, 1.4); text(1005, 893, "to 12 V GND (common with the buck GND)", 7, NOTE)
notes = ["NOTES",
 "1. The cameras take 5 V from the shared buck. Peak about 0.3 A each at capture; budget about 0.7 A for both. The buck also feeds the relay coils, pump, humidifier and CO2 sensor.",
 "2. F1 / F2 (1 A) protect the thin camera wires. The 470 uF + 100 nF at each camera's 5V pin stop brown-out resets when the pump or humidifier switches.",
 "3. The camera ESP32 is on laptop USB. Its VIN is not connected to the buck. Buck GND, camera GNDs, DS3231 GND and U1 GND are one common ground (needed for the UART links).",
 "4. All links are 3.3 V logic on both sides: no level shifter. Link cables to each camera: twisted pair with a ground, 1.5 m at most.",
 "5. K1 is CH7 of the sensor relay board (trigger jumper HIGH): GPIO27 HIGH = light ON, LOW at boot = OFF. The relay board GND must be common with the camera NodeMCU GND."]
for i, t in enumerate(notes): text(70, 912 + i * 12.5, t, 7.6 if i else 9, NOTE if i else TXT, "l", "Helvetica-Bold" if i == 0 else "Helvetica")
c.save(); print("wrote", OUT)
