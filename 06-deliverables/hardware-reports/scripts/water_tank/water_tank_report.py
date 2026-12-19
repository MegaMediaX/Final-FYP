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

doc.add_heading("FYP Mushroom Chamber - Water Tank Report", 0)
p("Mushroom chamber project, humidification and watering subsystem. Updated 18 December 2026 with the as-built details: pump position "
  "and watering tube.", italic=True)

h("Summary")
p("The water tank is made from 2 mm clear acrylic board, cut in the maintenance laboratory and sealed at every joint with high-quality "
  "silicone. Its outside size is 38 cm x 16 cm with a height of 27.5 cm, and it sits inside the chamber. The humidifier draws water directly "
  "from the tank. A pump placed in the middle of the tank's wide side facing the mushrooms feeds a tube drilled with holes that waters the "
  "mushrooms, and a float water level sensor warns the controller when the water is low. The tank is open at the top, so its maximum geometric capacity is about 16.0 L. The stress analysis (section 3) shows that the 2 mm walls hold the 15 L "
  "needed for the growing cycle with a safety factor of 4.8.")

h("1. Design data")
table(["Item", "Value"], [
    ["Purpose", "Store water for the humidifier and for watering the mushrooms"],
    ["Material", "Clear acrylic board, 2 mm (0.2 cm) thick"],
    ["Outside size", "38 cm x 16 cm, height 27.5 cm"],
    ["Top", "Open (no acrylic lid), as built"],
    ["Joints", "Bonded with hot glue and sealed with high-quality silicone against leaks"],
    ["Position", "Inside the chamber, with 1 cm clearance on each side as a fit allowance"],
    ["Pump", "In the middle of the wide side facing the mushrooms"],
    ["Watering line", "Tube from the pump outlet, capped at the end, with small holes drilled along it (sprinkler)"],
], [4.5, 12.5])

h("2. Internal dimensions and capacity")
p("The four walls and the bottom are 2 mm acrylic. The length and the width have an acrylic wall at both ends, so 0.4 cm is subtracted. "
  "The height has acrylic only at the bottom because the top is open, so 0.2 cm is subtracted.")
table(["Dimension", "Calculation", "Internal value"], [
    ["Length", "38 - 0.4", "37.6 cm"],
    ["Width", "16 - 0.4", "15.6 cm"],
    ["Height (open top)", "27.5 - 0.2", "27.3 cm"],
], [5.5, 5.5, 6])
p("Internal floor area = 37.6 x 15.6 = 586.56 cm^2")
p("Maximum geometric volume = 37.6 x 15.6 x 27.3 = 16,013.09 cm^3 = about 16.0 L")
p("This is the volume up to the rim. It does not subtract the pump, the water level sensor or the fittings, and it is not a fill "
  "quantity: the working water level must stay below the rim. (With an acrylic lid the inside height would be 27.1 cm and the capacity 15.90 L.)", italic=True)

h("3. Stress analysis of the tank walls")
p("Purpose: check that the 2 mm acrylic walls and their glued joints can hold the 15 L of water that the growing cycle needs.")
h("3.1 Design load: 15 L of water", 2)
p("Water depth for 15 L: h = 15,000 cm3 / (37.6 cm x 15.6 cm) = 25.6 cm (the tank is 27.3 cm deep inside, so 1.7 cm stays free below the rim).")
p("Water pressure grows linearly with depth: p = rho x g x h. At the bottom: p_max = 1000 x 9.81 x 0.256 = 2,509 Pa (2.5 kPa).")
p("Total force on one long wall: F = 1/2 x rho x g x h^2 x L = 0.5 x 1000 x 9.81 x 0.256^2 x 0.376 = 121 N; on one short wall (L = 0.156 m): 50 N. "
  "The bottom panel rests on the chamber floor, so its load goes straight into the floor with almost no bending.")
h("3.2 Method and assumptions", 2)
b("Each wall is a thin rectangular plate under a linearly varying (triangular) water pressure, analysed with Kirchhoff plate theory (Levy series "
  "solution, 31 terms). Script: scripts\\water_tank\\tank_stress_levy.py.")
b("Edges: the two vertical edges and the bottom edge are joined with hot glue and silicone and are taken as simply supported (free to rotate). "
  "This is on the safe side, because the glue gives some extra restraint. The top edge is free, because the tank is open.")
b("Acrylic (PMMA): E = 3.1 GPa, Poisson's ratio 0.37, tensile strength about 70 MPa.")
b("Bending stress: sigma = 6 M / t^2 with t = 2 mm. Safety factor: SF = tensile strength / maximum stress.")
b("Small-deflection (linear) theory gives an upper bound. A thin wall that bends more than its own thickness also stretches like a membrane, which "
  "carries part of the load, so the real stress and bulge are lower than the calculated values.")
h("3.3 Results", 2)
table(["Wall", "Max stress at 15 L (25.6 cm)", "Safety factor (70 MPa)", "Result"], [
    ["Long wall (37.6 x 25.6 cm)", "14.5 MPa (upper bound)", "4.8", "PASS"],
    ["Short wall (15.6 x 25.6 cm)", "4.6 MPa", "15", "PASS"],
], [4.6, 4.6, 3.6, 4.2])
p("For comparison, completely full to the rim (16.0 L, 27.3 cm) the long wall reaches 16.3 MPa (SF 4.3), so even an accidental overfill does not "
  "break the tank.")
h("3.4 Glued joints", 2)
p("The joints are bonded with hot glue and sealed with silicone. On a long wall, the 121 N is carried by about 89 cm of joint (bottom edge plus the "
  "two side edges up to the water level), about 136 N per metre. With a glue and silicone bead about 5 mm wide this is about 27 kPa, while hot glue and "
  "silicone sealant hold about 1-2 MPa, so the joints have a safety factor of more than 30, as long as the bead is continuous.")
h("3.5 Fill test", 2)
p("The tank was filled with water by the team and held it with no leak and no failure, which confirms the calculation.")
h("3.6 Conclusion and service notes", 2)
p("The 2 mm acrylic tank holds the 15 L design capacity with a safety factor of 4.8 on the most loaded wall (calculated on the safe side) and passed "
  "the fill test. The thin long walls bend visibly under load, which is normal for 2 mm acrylic.")
b("Acrylic under constant load creeps slowly. For a permanent product kept full for years, thicker acrylic (4-5 mm) would be used; for this "
  "prototype and its growing cycles the 2 mm tank is adequate. Check the long walls and the joints once a week for any bulge growth, white hairline "
  "marks (crazing) or leaks.")
b("Clean the tank with water and mild soap only. Alcohol and solvents attack acrylic and cause crazing.")

h("4. Acrylic panel cutting and glued joints")
p("The acrylic boards were measured and cut in the maintenance laboratory using an acrylic cutting tool, with the laboratory's safety "
  "measures: eye protection, the material clamped before cutting, and hands kept clear of the cutting edge. The joints of the assembled "
  "tank were bonded with hot glue and sealed with high-quality silicone to prevent water leaks.")
doc.add_picture(D + "/water tank cutting picture.jpg", width=Cm(6))
p("Figure 1. Acrylic board cutting in the maintenance laboratory.", italic=True)
t = doc.add_table(rows=1, cols=2)
t.rows[0].cells[0].paragraphs[0].add_run().add_picture(D + "/water tank measuring picture 1.jpg", width=Cm(8.2))
t.rows[0].cells[1].paragraphs[0].add_run().add_picture(D + "/water tank measuring picture 2.jpg", width=Cm(4.6))
p("Figures 2 and 3. Acrylic panels measured with a ruler during fabrication.", italic=True)
doc.add_picture(D + "/water tank in chamber picture.jpg", width=Cm(12))
p("Figure 4. The finished tank inside the chamber, with the silicone joints, and the pump held where it will be placed.", italic=True)

h("5. Pump and watering tube")
p("The pump is placed in the middle of the tank's wide side that faces the mushrooms. A tube from the pump runs over the mushroom bed. "
  "The end of the tube is capped and small holes are drilled along it, so it works like a sprinkler: when the pump runs, water sprays out "
  "along the whole tube and waters the mushrooms evenly. Placing the pump in the middle of the wide side keeps the tube run short and the same on both sides.")
b("The pump must always be under water: the water level sensor (float switch) tells the controller when the water is low so the pump and the humidifier are not run dry.")

h("6. How the pump and watering work")
p("The pump is a small submersible DC pump (SHX-150 type, 60-300 cm head) powered at 12 V from the main 12 V supply (changed from 5 V on 18 December 2026). Its DC motor spins an "
  "impeller that pushes water out of the outlet into the watering tube. The end of the tube is capped and small holes are drilled "
  "along it, so it works like a sprinkler: the pump pressure pushes the water out through the small holes as fine jets, and the mushroom bed is "
  "wetted evenly along the whole tube instead of being flooded at one point.")
p("Switching: the pump is on relay channel 3, driven by GPIO23 of the sensor ESP32 (HIGH = ON). The relay COM is on the 12 V jumper group of the relay board, and the contact breaks the + wire of the pump. "
  "A 1N4007 diode across the pump (stripe on the + side) takes the motor's back-voltage when the relay opens and protects the contact.")
p("What decides when it runs: two resistive soil moisture probes (fork type) in the bed, each read through an LM393 module (analog outputs on "
  "GPIO34 and GPIO35). The two fork legs are electrodes: water in the substrate between them lowers the resistance, so the module's output voltage "
  "falls (dry = 3.3 V, raw 4095; wetter = lower). The ESP32 powers both modules from GPIO26 only during a reading (to slow corrosion of the legs), "
  "waits 150 ms, averages 10 ADC samples per probe and converts them to percent with each probe's calibration (dry 4095 = 0 %, wet 1331 and "
  "1734 = 100 %). When the average soil moisture is below 60 %, the pump gets one 5 s pulse, then waits at least 10 min so the water can soak in "
  "before the next pulse can start. Full details are in the soil moisture sensor report.")
p("Serial Monitor (115200 baud): the CTRL line shows pump=1 during a pulse and pump=0 otherwise; the ALL line shows soil1, soil2 and their "
  "average soil (%). Manual commands: P = one 5 s pulse, P<n> = a pulse of n seconds (1-30), P0 = pump off now, A = back to automatic.")
p("Test: on 15 December 2026 (actuator step 4) the pump ran on a 5 s pulse from relay CH3 and the water flowed. PASS. The wiring diagram and "
  "the full test of the pump are in the pump report.")
p("Water level sensor: a float switch in the tank, read by the sensor ESP32 on GPIO36 (SVP). It was wired, tested and fixed on 18 December "
  "2026 (PASS). How it works, its wiring diagram, code, Serial Monitor output and tests are in the water level report.")

h("7. Roles during operation")
table(["Component", "Role in the system"], [
    ["Water tank", "Stores the water used by the humidifier and the watering tube"],
    ["Humidifier", "Draws water directly from the tank to raise the humidity"],
    ["Water pump", "In the middle of the wide side facing the mushrooms; pushes water into the drilled tube"],
    ["Sprinkler tube", "Capped tube with small holes; sprays the water over the mushroom bed"],
    ["Water level sensor (float switch)", "Warns when the water level in the tank is low"],
], [4.5, 12.5])

h("8. Conclusion")
p("The tank is 38 cm x 16 cm x 27.5 cm outside, made of 2 mm acrylic and sealed with silicone, with a maximum capacity of about 16.0 L to "
  "the rim, and holds the 15 L needed for the growing cycle with a safety factor of 4.8 (section 3). It feeds the humidifier directly and, through the pump and the drilled tube, waters the mushrooms. The silicone joints should be "
  "checked visually and watched for leaks during the first filling and the first days of operation.")
doc.save(OUT); print("wrote", OUT)
