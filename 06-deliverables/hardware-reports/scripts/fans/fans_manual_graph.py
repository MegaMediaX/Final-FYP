"""CO2 graph of the 17 Dec 2026 1-minute manual fan test (data from the serial log)."""
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
OUT = sys.argv[1]
before = [911, 911, 904]
on = [880, 863, 853, 841, 832, 828, 823, 814, 813, 810, 802, 797]
after = [796]
pts = [(-15 + 5 * i, v) for i, v in enumerate(before)] + [(5 + 5 * i, v) for i, v in enumerate(on)] + [(65, after[0])]
W, H = 900, 420; L, R, T, B = 80, 40, 60, 70
x0, x1, y0, y1 = -20, 70, 760, 940
c = canvas.Canvas(OUT, pagesize=(W, H)); c.setTitle("fans manual test graph")
def X(x): return L + (x - x0) / (x1 - x0) * (W - L - R)
def Yv(y): return B + (y - y0) / (y1 - y0) * (H - T - B)
INK, GRID, NOTE = HexColor("#1f4e79"), HexColor("#dddddd"), HexColor("#444444")
c.setFillColor(HexColor("#dbe9f6")); c.rect(X(0), Yv(y0), X(60) - X(0), Yv(y1) - Yv(y0), stroke=0, fill=1)
c.setFont("Helvetica", 9)
for y in range(760, 941, 20):
    c.setStrokeColor(GRID); c.setLineWidth(0.5); c.line(X(x0), Yv(y), X(x1), Yv(y))
    c.setFillColor(NOTE); c.drawRightString(X(x0) - 6, Yv(y) - 3, str(y))
for x in range(-20, 71, 10):
    c.setFillColor(NOTE); c.drawCentredString(X(x), Yv(y0) - 14, str(x))
c.setStrokeColor(NOTE); c.setLineWidth(0.8); c.line(X(x0), Yv(y0), X(x1), Yv(y0)); c.line(X(x0), Yv(y0), X(x0), Yv(y1))
c.setStrokeColor(HexColor("#548235")); c.setDash(4, 3); c.line(X(x0), Yv(800), X(x1), Yv(800)); c.setDash()
c.setFillColor(HexColor("#548235")); c.drawString(X(x0) + 6, Yv(800) + 4, "800 ppm (fan demand OFF below this)")
c.setStrokeColor(INK); c.setLineWidth(1.8); p = c.beginPath(); p.moveTo(X(pts[0][0]), Yv(pts[0][1]))
for x, y in pts[1:]: p.lineTo(X(x), Yv(y))
c.drawPath(p)
c.setFillColor(INK)
for x, y in pts: c.circle(X(x), Yv(y), 2.6, stroke=0, fill=1)
c.setFont("Helvetica", 8.5); c.setFillColor(NOTE)
c.drawString(X(pts[0][0]) - 4, Yv(911) + 8, "911 ppm"); c.drawString(X(65) - 10, Yv(796) - 14, "796 ppm")
c.setFillColor(HexColor("#2e5c8a")); c.drawCentredString(X(30), Yv(y1) - 14, "Fans ON (F1), 60 s")
c.setFont("Helvetica-Bold", 12); c.setFillColor(HexColor("#00008B"))
c.drawCentredString(W / 2, H - 28, "Manual fan test, 17 Dec 2026: chamber CO2 before, during and after 60 s of fans ON (relay CH2)")
c.setFont("Helvetica", 9.5); c.setFillColor(NOTE)
c.drawCentredString((X(x0) + X(x1)) / 2, 22, "Time from F1 (s)"); c.saveState(); c.translate(22, (Yv(y0) + Yv(y1)) / 2); c.rotate(90)
c.drawCentredString(0, 0, "CO2 (ppm), MH-Z14A, every 5 s"); c.restoreState()
c.save(); print("wrote", OUT)
