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



doc.add_heading("FYP Sensor Board - Water Pump: Wiring, Code and Test Report", 0)
p("Mushroom chamber project, sensor controller part, actuator stage step 4. Wired, programmed and tested on 15 December 2026 "
  "on the sensor ESP32 through relay channel 3. Result: PASS.", italic=True)

h("1. Purpose")
p("The water pump wets the casing layer when the two soil moisture probes report that it is too dry. "
  "The sensor ESP32 switches the pump through relay channel 3 in short timed pulses, so the casing is watered a little at a time "
  "and the water has time to soak in before the next reading. This step checks the pump wiring, the flyback diode and the pulse code.")

h("2. Components used")
table(["Ref", "Component", "Role", "Supply"], [
    ["U1", "NodeMCU-32S (ESP32-D0WD-V3), sensor board", "Controller, USB to laptop (COM5)", "5 V from USB, 3.3 V logic"],
    ["K1", "8-channel relay module, channel 3 (SRD-05VDC-SL-C), jumper S3 = Com-High", "Switches the pump + wire", "5 V coil supply"],
    ["M4", "SHX-150 brushless submersible DC pump", "Waters the casing", "DC 4.5-12 V, 0.5-5 W; run at 5 V"],
    ["PSU2", "5 V DC bench supply (separate from the ESP32)", "Pump power", "5 V"],
    ["D1", "1N4007 rectifier diode (1 A, 1000 V)", "Flyback diode across the pump", "-"],
    ["-", "Mini breadboard and jumper wires", "Joins the pump, D1, NO3 and PSU2", "-"],
], [1.2, 6.6, 4.8, 4.4])
p("Pump label data (SHX-150): DC 4.5-12 V, 0.5-5 W, maximum head 60-300 cm, maximum flow 100-350 L/h. "
  "The inlet is the large round opening; the barbed nozzle is the outlet. The body is submersible, so it runs under water. "
  "At 5 V it gives the lowest flow (about 100 L/h) and draws roughly 0.1-0.4 A, which suits short watering pulses in an 80 L chamber.")

h("3. Wiring")
table(["From", "To", "Function"], [
    ["U1 GPIO23", "K1 IN3", "Pump command (HIGH = ON)"],
    ["U1 5V (VIN) / GND", "K1 DC+ / DC-", "Relay coil supply (bench test)"],
    ["PSU2 +5 V", "K1 COM3", "Pump supply into the relay contact"],
    ["K1 NO3", "Breadboard column A", "Switched +5 V"],
    ["Pump red (+)", "Breadboard column A", "Pump positive"],
    ["Pump black (-)", "Breadboard column B", "Pump negative"],
    ["PSU2 0 V (-)", "Breadboard column B", "Return"],
    ["D1 stripe (cathode)", "Column A (+)", "Flyback diode, reverse biased while pumping"],
    ["D1 plain end (anode)", "Column B (-)", ""],
], [4.6, 4.6, 7.8])
p("Why these choices:")
b("The relay breaks the + side of the pump and uses NO (normally open), so the pump stays OFF if the ESP32 or the coil supply fails.")
b("The pump has its own 5 V supply. The ESP32 5V pin cannot feed a motor safely: the start-up current would pull down the controller supply and could reset it.")
b("A DC motor produces a voltage spike when its current is switched off. D1 across the pump gives that current a path, which protects the relay contacts from arcing. "
  "Reversed, D1 would short the supply, so its stripe must be on the + wire.")
b("For the chamber a 2 A fuse (F4) is added in the +5 V line, and the relay coil supply moves to the 5 V buck converter.")
doc.add_picture(D + "/pump schematic wiring diagram.png", width=Cm(17))
p("Figure 1. Pump schematic wiring diagram (file: pump schematic wiring diagram.pdf).", italic=True)
doc.add_picture(D + "/pump diode breadboard wiring.png", width=Cm(15))
p("Figure 2. Breadboard layout of the pump, flyback diode, relay NO3 and the 5 V supply.", italic=True)

h("4. Code")
p("Project code: claude_output\\sensorcode\\automatic_control_code\\automatic_control_code.ino (same file as the relay step, updated). "
  "The pump part works as follows:")
nreset()
n("Automatic mode: when the average soil moisture falls below 60 %, startPump() switches relay 3 ON for one pulse of PUMP_PULSE_MS = 5000 ms (5 s).")
n("After a pulse the pump waits at least PUMP_LOCKOUT_MS = 10 min before the next one, so the water can soak into the casing before the probes are read again.")
n("The pulse is timed in ctrlUpdate() with millis(), so the rest of the program (sensors, other relays) keeps running during the pulse.")
n("If the soil probes read ERR the pump is not started (fail-safe).")
n("Manual test commands from the Serial Monitor: P = one 5 s pulse, P<n> = pulse of n seconds (1-30), P0 = stop the pump at once, A = back to automatic.")
p("Change made in this step: at the team's request the pulse length was raised from 2 s to 5 s, and the P<n> and P0 commands were added for testing.")

h("5. Test procedure"); nreset()
n("Wire the pump, D1, relay channel 3 and PSU2 as in section 3, with PSU2 OFF. Check D1: stripe on the + column.")
n("Place the pump fully under water with a hose on the barbed outlet; keep all joints and the electronics dry.")
n("Plug U1 into the laptop, open the Serial Monitor at 115200 baud and send H0 to put the board in MANUAL mode (no automatic pulse).")
n("Switch PSU2 ON. Send three P pulses about 10 s apart and watch the hose.")
n("Upload the updated code (5 s pulse, P<n> command), switch to MANUAL again and send P5 and P10. Repeat the P5 / P10 run once.")

h("6. Results (15 December 2026)")
table(["Check", "Result"], [
    ["Manual mode", "H0 answered MODE,MANUAL,cmd=H0; CTRL line pump=0. PASS"],
    ["3 x P (2 s, first code)", "MODE,MANUAL,cmd=P each time; CTRL showed pump=1 during the pulse, then pump=0. PASS"],
    ["Upload of the updated code", "OK: 280 496 bytes written (157 594 compressed), hash verified"],
    ["Automatic pulse after reset", "Board started in AUTO with soil = 0 % (probes in air) and ran one 5 s pulse by itself: CTRL,mode=AUTO,...,pump=1. PASS"],
    ["P5 (5 s)", "pump=1 for one 5 s summary period, then pump=0. PASS"],
    ["P10 (10 s)", "pump=1 for two 5 s summary periods, then pump=0. PASS"],
    ["Repeat P5 + P10", "Same result. PASS"],
    ["Water flow", "Water came out of the hose on the pulses, confirmed by the team. PASS"],
    ["Sensors during the test", "Kept reading normally (air 14.1-14.2 °C, 53-54 % RH, CO2 662-730 ppm), so the pump does not disturb them"],
], [5.0, 12.0])
doc.add_picture(D + "/pump picture.jpg", width=Cm(8))
p("Figure 3. Pump test set-up on 15 December 2026: relay module (top), mini breadboard with D1, pump, and the jumpers to NO3 / COM3 and the 5 V supply.", italic=True)
doc.add_picture(D + "/pump test picture.jpg", width=Cm(9))
p("Figure 4. Pump running test on 15 December 2026: pump submerged in a water container with the outlet hose, relay module with channel LED, and the 5 V metal-case supply (right). Wire joints kept above the water.", italic=True)
p("Conclusion: the ESP32 switches the pump correctly through relay channel 3, both from the automatic soil rule and from the manual commands, "
  "and the pump moves water at 5 V. The flyback diode is fitted. After the test the board was left in MANUAL mode with the pump OFF.")

h("7. Trials and troubleshooting")
table(["#", "Problem", "Cause", "Fix / result"], [
    ["1", "Unsure whether to run the pump at 5 V or 12 V", "Label gives a 4.5-12 V range",
     "5 V chosen: lowest flow and current, enough for short watering pulses"],
    ["2", "Idea to power the pump from the ESP32 5V pin", "Only one supply on the bench",
     "Rejected: motor start current can reset the ESP32. A separate 5 V supply was used"],
    ["3", "No diode at first; a tilt switch (SW-520D) was mistaken for one, and a resistor was suggested instead", "Part not in stock",
     "A resistor cannot replace a flyback diode. 1N4007 diodes were bought and fitted, stripe on +"],
    ["4", "Pulse of 2 s judged too short to see the flow clearly", "Initial setting PUMP_PULSE_MS = 2000",
     "Raised to 5 s; P<n> (1-30 s) and P0 added; re-uploaded and retested"],
    ["5", "Board pulses the pump by itself after reset", "Starts in AUTO; soil probes in air read 0 %",
     "Expected behaviour. Send H0 (MANUAL) before powering the pump during bench work"],
], [0.8, 4.4, 5.0, 6.8])

h("8. Next steps")
b("Fit F4 (2 A fuse) in the +5 V line and feed the relay coils from the 5 V buck converter before the chamber build.")
b("Tune the 60 % soil threshold and the 5 s pulse in the real casing layer (water per pulse vs. moisture rise).")
b("Step 2 (fans), step 3 (humidifier) and step 5 (cooler) when the team is ready.")
doc.save(OUT); print("wrote", OUT)
