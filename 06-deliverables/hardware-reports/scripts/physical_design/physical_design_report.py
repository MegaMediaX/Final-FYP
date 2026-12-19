import sys
from docx import Document
from docx.shared import Pt, Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
OUT, D = sys.argv[1], sys.argv[2]
doc = Document()
s = doc.sections[0]; s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(1.8)
doc.styles["Normal"].font.name = "Calibri"; doc.styles["Normal"].font.size = Pt(10.5)
def shade(cell, hx):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hx); tcPr.append(sh)
def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"
    for i, h in enumerate(headers):
        cl = t.rows[0].cells[i]; cl.text = ""; r = cl.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(9.5); shade(cl, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(9.5)
    if widths:
        t.autofit = False
        for gc, w in zip(t._tbl.tblGrid.findall(qn('w:gridCol')), widths): gc.set(qn('w:w'), str(int(w * 567)))
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    doc.add_paragraph()
def h(t, l=1): doc.add_heading(t, l)
def p(t, italic=False):
    para = doc.add_paragraph(); r = para.add_run(t); r.italic = italic
def b(t): doc.add_paragraph(t, style="List Bullet")
_cnt=[0]
def nreset(): _cnt[0]=0
def n(t):
    _cnt[0]+=1; para=doc.add_paragraph(f"{_cnt[0]}. {t}"); para.paragraph_format.left_indent=Cm(0.6)



def placeholder(text, height_cm=4.0):
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"
    cl = t.rows[0].cells[0]; cl.text = ""; shade(cl, "F2F2F2")
    para = cl.paragraphs[0]; para.alignment = 1
    r = para.add_run("[PLACEHOLDER] " + text); r.italic = True; r.font.size = Pt(9.5)
    t.rows[0].height = Cm(height_cm)
    doc.add_paragraph()

doc.add_heading("FYP Mushroom Chamber - Physical Design Report", 0)
p("Mushroom chamber project, physical design. 18 December 2026: as-built description of the parts of the build that do not belong to a single subsystem report, starting with the base board that carries the chamber, "
  "the electric box, the power supply and the batteries.", italic=True)

h("1. Base board purpose")
p("The base board holds the whole system on one rigid surface, so the chamber, the electric box, the power supply and the batteries stay "
  "in fixed positions, the wiring between them stays short, and the system can be moved as one unit.")

h("2. Base board design data")
table(["Item", "Value"], [
    ["Base board", "Wood, 76 cm long x 62 cm wide, larger than the chamber"],
    ["Top cover", "Green carpet, fitted over the board before anything else was fixed"],
    ["Stiffening frame", "Wooden battens under the board in a double-H shape: two long battens joined by two crossbars"],
    ["Chamber", "Fixed on the board"],
    ["Electric box", "Fixed on the board, beside the chamber"],
    ["Power supply", "Inside the electric box"],
    ["Batteries", "Placed beside the electric box"],
], [4.5, 12.5])

h("3. Base board assembly")
n("The wooden board was cut to 76 cm x 62 cm, larger than the chamber so there is room for the electric box and the batteries.")
n("The double-H frame of wooden battens was fixed under the board.")
n("The whole top of the board was covered with green carpet.")
n("The chamber was fixed on the board.")
n("The electric box was fixed on the board beside the chamber.")
n("The power supply was fitted inside the electric box, and the batteries were placed beside the electric box.")

h("4. Electric box contents")
p("The electric box holds all the electronics in one closed enclosure on the base board. The power supply was first planned beside the box, "
  "but it fits inside, so it was moved into the box. This keeps the mains and 12 V wiring enclosed and the outside of the build tidy.")
table(["Item inside the electric box", "Qty", "Role"], [
    ["Power supply (12 V)", "1", "Main 12 V supply for the system"],
    ["ESP32 boards", "2", "Sensor board (sensors and relays) and camera board (camera controller)"],
    ["Buck converter", "1", "Steps 12 V down for the low-voltage electronics"],
    ["Breadboard", "1", "Signal and low-current connections between the boards"],
    ["Relay module", "1", "Switches the 12 V loads (humidifier, fans, cooler and LED light)"],
], [5.5, 1.5, 10])
p("Relay wiring inside the box: to avoid a separate supply wire to every relay, the COM terminals of the relays that switch 12 V loads are "
  "linked together with jumper wires and fed from the 12 V supply once, and the COM terminals of the relays that switch 5 V loads are linked "
  "the same way and fed from the 5 V supply once. The 12 V group and the 5 V group are kept separate and never joined. This keeps the "
  "wiring in the box short, tidy and easy to check.")
b("The first jumper of each group carries the current of every load after it, so the 12 V jumpers use wire at least as thick as the "
  "supply wire, with screw terminals tightened firmly (no breadboard or twisted joints).")
p("The batteries stay outside the box, beside it, so they are easy to reach and charge and their heat stays out of the box.")

h("5. Double-H stiffening frame")
p("A single H (two long battens and one crossbar) leaves long unsupported spans, so the board could bend under the chamber, the full water "
  "tank and the batteries. The double H has two crossbars between the long battens. The two links share the load and split the span, so "
  "the board stays flat when it is loaded or carried.")

doc.add_picture(D + "/chamber on base board picture.jpg", width=Cm(11))
p("Figure 1. The chamber on the green-carpet base board, with the electric box beside it.", italic=True)

h("6. Conclusion")
p("The chamber, the electric box (with the power supply, the two ESP32 boards, the buck converter, the breadboard and the relay module inside) "
  "and the batteries share one carpeted wooden base board, 76 cm x 62 cm, stiffened "
  "underneath by a double-H wooden frame. This keeps the system rigid, keeps the power wiring short and lets the system be moved as one unit.")
doc.save(OUT); print("wrote", OUT)
