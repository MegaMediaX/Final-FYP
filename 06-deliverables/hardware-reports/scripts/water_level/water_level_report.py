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
TBD = "To fill after bench test"



doc.add_heading("FYP Sensor Board - Water Level Float Switch: Wiring, Code and Test Report", 0)
p("Mushroom chamber project, sensor controller part. DRAFT, 18 December 2026: sensor identified, fault found and fixed, "
  "switching levels measured on the bench (PASS). Fail-safe mounting chosen; re-check after flipping the float and the in-tank test "
  "are pending.", italic=True)

h("1. Purpose")
p("The water level sensor tells the sensor ESP32 when the water tank that feeds the pump and the humidifier is running low, so the "
  "controller can raise a water_low alert and stop the loads from running dry. This step identifies the sensor, wires it to the ESP32, "
  "measures its output and sets the values used by the control code.")

h("2. How it works")
p("The float switch has a hollow plastic float with a ring magnet inside it, sliding on a hollow stem. Inside the stem there is a reed switch: "
  "two thin magnetic metal blades sealed in a small glass tube. When the float, and so the magnet, is next to the reed switch, the blades are "
  "magnetised, pull together and close the circuit. When the float moves away, the blades spring apart and the circuit opens. The water lifts "
  "or lowers the float, so the switch gives a simple OK / LOW signal at one fixed level.")
p("How the ESP32 reads it: the switch connects 3.3 V to GPIO36, and a 560 Ohm resistor pulls GPIO36 to GND. Switch closed: GPIO36 is at "
  "3.3 V and the 12-bit ADC reads about 4095. Switch open: the resistor pulls the pin to 0 V and the ADC reads about 0. The code averages "
  "32 ADC samples, compares the result with a threshold of 2000, and only accepts a change after 3 equal readings in a row (debounce), so a "
  "splash or ripple does not cause a false alarm.")
h("3. Components used")
table(["Ref", "Component", "Role", "Notes"], [
    ["U1", "NodeMCU-32S (ESP32-D0WD-V3), sensor board", "Reads the switch on GPIO36 (SVP)", "GPIO36 is input only, ADC1, no internal pull-up"],
    ["S1", "Plastic Float Level Switch, 150 mm, M10 thread", "Water level switch", "Reed switch, ON/OFF; 10 W, 0.5 A, 110 V DC max; contact <= 100 mOhm"],
    ["R1", "560 Ohm resistor", "Pull-down from GPIO36 to GND", "Gives a defined 0 V when the switch is open"],
], [1.2, 5.6, 4.6, 5.6])
p("Sensor type: the datasheet shows a magnet in the float closing a reed switch inside the stem. It has two states only, so it "
  "gives no variable resistance. As shipped it is normally closed (NC): closed with the float down (water low), open with the float up. "
  "Turning the float upside down on the stem makes it normally open (NO). The first plan treated it as a 100-150 Ohm resistive "
  "sender; the datasheet corrected that.")

h("4. Wiring")
table(["From", "To", "Function"], [
    ["U1 3V3", "S1 wire 1", "Switch supply"],
    ["S1 wire 2", "U1 GPIO36 (SVP)", "Switch output"],
    ["U1 GPIO36", "R1 560 Ohm, then U1 GND", "Pull-down"],
], [4.6, 5.6, 6.8])
b("Current when closed: 3.3 V / 560 Ohm = about 6 mA, far below the 0.5 A switch rating.")
b("The two float wires must be soldered or screwed to the pins (or to header pins). Thin stranded wire in breadboard holes "
  "did not make a reliable contact (section 7).")
b("GPIO36 is on ADC1, so it can still be read when Wi-Fi is on (needed later for the IoT dashboard).")
doc.add_picture(D + "/water level schematic wiring diagram.png", width=Cm(16))
p("Figure 1. Water level schematic wiring diagram (file: water level schematic wiring diagram.pdf).", italic=True)
placeholder("Figure 2. Float switch wiring photo (water level wiring picture.jpg).")

h("5. Code")
p("Calibration sketch: claude_output\\sensorcode\\water_level_calibration\\water_level_calibration.ino (read only; holds all six relay "
  "inputs GPIO18, 19, 23, 25, 13, 14 LOW). It averages 32 ADC samples (12-bit, 11 dB) and prints one line every 0.5 s, for example "
  "LVL,raw=4095,mv=3155,...,state=SHORT. For a switch, SHORT just means closed and OPEN means open; the rFloat value does not apply.")
p("Control code (iot\\blynk_sensor_board, WATER LEVEL MODULE, rewritten 18 Dec for a switch):")
table(["Setting", "Value", "Reason"], [
    ["Threshold", "raw > 2000 = switch closed", "Measured levels are 0 and 4095; 2000 is the midpoint"],
    ["Mounting", "Float flipped (NO): closed = water OK", "Fail-safe: a broken or unplugged wire reads water LOW, not OK"],
    ["Debounce", "3 equal reads in a row, read every 0.5 s", "About 1.5 s before the state changes; ignores splashes"],
    ["Output", "waterPercent 100 = OK, 0 = LOW", "Sent to Blynk V3; water_low alert after 1 min LOW"],
], [3.4, 6.0, 7.6])

p("Serial Monitor output of the calibration sketch (115200 baud, every 0.5 s), as recorded on 18 December 2026:")
p("LVL,raw=4095,mv=3155,rFloat=...,min=4095,max=4095,state=SHORT   (switch closed)\nLVL,raw=0,mv=142,rFloat=...,min=0,max=0,state=OPEN   (switch open)", italic=True)
b("raw: averaged ADC value (0-4095); mv: the same value in millivolts; min and max: lowest and highest raw value in the last window.")
b("state: SHORT means the switch is closed and OPEN means it is open. rFloat was written for a resistive sensor and does not apply to a switch.")
h("6. Test procedure"); nreset()
n("Upload water_level_calibration to the sensor board (relays held OFF). Open the serial output at 115200 baud.")
n("Jumper test: float removed, connect 3V3 straight to SVP. Expect raw about 4095.")
n("Multimeter test on the float alone (continuity / 200 Ohm), sensor upright: one end stop should beep (about 0 Ohm), the other read OL.")
n("Wire the float as in section 4. With the sensor upright, hold the float down 15 s, up 15 s, then move it up and down. Record the log.")
n("After flipping the float for fail-safe mounting, repeat step 4: float up should now read 4095 and float down 0.")

h("7. Results, 18 December 2026")
p("Bench tests on the build PC over COM5 (CH340), local time. Log: claude_output\\sensorcode\\water_level_calibration\\lvl_log_18dec.txt.")
table(["Test", "Set-up", "Result"], [
    ["1 (14:40, 90 s)", "Float wired through the breadboard", "raw 0 on all 180 readings, any float position. FAIL"],
    ["Jumper", "3V3 straight to SVP", "raw 4095, 3155 mV, steady (40 readings). Board, pin and code OK"],
    ["Multimeter", "Float alone, continuity", "Beeps (about 0 Ohm). Switch OK"],
    ["2 (15:12, 60 s)", "Breadboard, wires re-seated", "0 most of the time; 3 short closures (2687-4095) only while moving. FAIL"],
    ["3 (15:18, 60 s)", "Breadboard", "0; flicker 44-1035 while moving, never 4095. FAIL"],
    ["4 (15:19, 60 s)", "Breadboard, held upright", "0 for the whole run. FAIL"],
    ["5 (15:28, 60 s)", "Float wires straight to 3V3 and SVP", "Float down: 4095 steady 16 s. Float up: 0 steady 21 s. 7 clean changes, no in-between values. PASS"],
], [3.0, 5.0, 9.0])
p("Calibration values: switch closed = raw 4095 (about 3155 mV); switch open = raw 0 (about 142 mV, the ADC floor). "
  "Threshold 2000, debounce 3 reads.")
h("7.1 Switching point (3 mm dead zone)", 2)
p("The switch does not change state with the float resting exactly on its bottom stop. The float has to rise about 3 mm above the "
  "bottom stop before the reed switch operates (observed by the team on 18 Dec). Resting on the stop, the reading stayed in one state, "
  "and this, together with the loose breadboard contact, explains why tests 1 to 4 showed no change when the float was held at the bottom.")
b("For the tests: lift the float at least 3 mm off the bottom stop (or move it the full travel) to see the change.")
b("For the tank: set the sensor height so that the switching point, about 3 mm above the bottom stop, sits where 'low water' should "
  "be declared, with enough water left above the pump and humidifier inlets.")
b("After flipping the float, re-check where the switching point now lies.")
doc.add_picture(D + "/water level serial monitor.png", width=Cm(16))
p("Figure 3. Serial Monitor output during test 5 (18 December 2026): raw switching cleanly between 4095 (switch closed) and 0 (switch open). Values from the recorded log lvl_log_18dec.txt; the rFloat field is left out.", italic=True)

h("8. Trials and troubleshooting")
table(["#", "Problem", "Cause", "Fix / result"], [
    ["1", "Calibration read raw 0 (OPEN) on 17 and 18 Dec", "Float wires loose in the breadboard holes", "Wires connected straight to the pins: clean readings"],
    ["2", "Expected a 100-150 Ohm resistive sender", "Sensor is an ON/OFF reed float switch (datasheet)", "Code changed from a % scale to a threshold + debounce"],
    ["3", "No change with the float at the bottom", "Switch operates about 3 mm above the bottom stop", "Move the float past that point; allow for it when mounting"],
    ["4", "Flicker values 44-3711 while moving", "Contact making and breaking during the 32-sample average", "Gone with direct wiring; debounce added in the code"],
    ["5", "NC mounting fails unsafe", "Open wire reads the same as 'water OK'", "Float flipped (NO): open = water LOW (team decision, 18 Dec)"],
], [0.8, 4.6, 5.4, 6.2])

h("9. Next steps")
b("Flip the float on the stem and repeat test 5 (float up = 4095, float down = 0); note the new switching point.")
b("Mount the sensor in the water tank at the chosen low-water height; run an in-tank test by draining the tank.")
b("Re-upload the main sensor code (the calibration sketch is on the board now) with the new water module, and link water LOW to "
  "stopping the pump and the humidifier.")
doc.save(OUT); print("wrote", OUT)
