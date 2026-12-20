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


doc.add_heading("FYP Sensor Board - Humidifier: Wiring, Code and Test Report", 0)
p("Mushroom chamber project, sensor controller part, actuator stage step 3. DRAFT, 17 December 2026: wiring and code prepared; "
  "manual relay tests on 17 December 2026 PASSED (H1 for 10 s and for 60 s). The new humidifier code is not yet compiled or uploaded; "
  "its closed-box automatic test is pending. Result: manual PASS, automatic PENDING.", italic=True)

h("1. Purpose")
p("The humidifier keeps the chamber air at 85-90 % relative humidity (RH), the range Agaricus bisporus needs for pinning and fruiting. "
  "The sensor ESP32 reads the air humidity from the DHT22 and switches the humidifier through relay channel 1: misting starts when the "
  "air is too dry and stops when the target is reached. This step checks the humidifier wiring, the relay switching and the closed-loop "
  "control code with its safety limits.")

h("2. How it works")
p("The humidifier is an ultrasonic atomizer. A piezoelectric ceramic disc in its base vibrates at an ultrasonic frequency when it is powered. The "
  "vibration throws tiny water droplets (a few micrometres) off the water surface, which leave as a cold visible mist. The droplets evaporate in "
  "the chamber air, so the relative humidity rises. The unit floats on the water, so the disc stays at the right depth as the level falls. It "
  "does not heat the water, so it adds no heat load to the chamber, and it starts misting as soon as 5 V is applied.")
b("Relay switching: when GPIO18 goes HIGH, the opto-coupler on the relay input lights, the transistor drives the 5 V coil of "
  "relay channel 1, and the contact moves from NC to NO. COM is fed with 5 V from the buck converter, so closing COM-NO powers the humidifier. When GPIO18 goes LOW the spring "
  "opens the contact again. The ESP32 only drives a few milliamps into the opto input; the load current flows only through the relay contact.")
p("How the ESP32 reads the humidity that decides when the humidifier runs:")
b("DHT22 (air temperature and humidity, GPIO27): inside the module a capacitive humidity element (a polymer film that takes up water, "
  "so its capacitance changes with RH) and an NTC thermistor are measured by a small chip that sends the result digitally. The ESP32 uses a "
  "single-wire protocol: it pulls the data line LOW to ask for a reading, then the sensor answers with 40 bits (16 bits RH, 16 bits "
  "temperature, 8-bit checksum), each bit coded by the length of a HIGH pulse. The Adafruit DHT library decodes the bits and checks the "
  "checksum. The sensor needs at least 2 s between readings; the code reads it every 5 s. Range 0-100 % RH (+/- 2-5 %), -40 to 80 C (+/- 0.5 C).")
p("Control in short: below 85 % RH the humidifier turns ON, at 90 % it turns OFF. The 5 % gap (hysteresis) stops the relay from chattering "
  "around one value. Safety limits (hard OFF at 95 %, 15 min maximum ON, fault after 3 trips) are in section 5.")
h("3. Components used")
table(["Ref", "Component", "Role", "Supply"], [
    ["U1", "NodeMCU-32S (ESP32-D0WD-V3), sensor board", "Controller, USB to laptop (COM5)", "5 V from USB, 3.3 V logic"],
    ["K1", "8-channel relay module, channel 1 (SRD-05VDC-SL-C), trigger jumper on HIGH", "Switches the humidifier + wire", "5 V coil supply from the buck"],
    ["S1", "DHT22 / AM2302 module (tested 10 Dec 2026)", "Air RH and temperature for the control", "3.3 V from U1"],
    ["M1", "USB float humidifier (ultrasonic atomizer, starts misting when powered)", "Raises the chamber RH", "5 V, about 0.3-0.5 A"],
    ["PSU1", "12 V to 5 V buck converter (set to 5.00 V no load)", "Humidifier and relay coil supply", "12 V in, 5 V out"],
    ["F1", "2 A blade fuse in an inline holder", "Protects the humidifier line", "To be fitted"],
    ["C1", "100 uF, 16 V electrolytic capacitor", "Local buffer across the humidifier input", "To be fitted"],
], [1.2, 6.6, 4.8, 4.4])
p("Supply check: the humidifier is a USB device, so it needs 5 V. At about 0.3-0.5 A it draws 1.5-2.5 W from the buck, well inside "
  "the relay contact rating (10 A) and the buck budget (the pump now runs from 12 V, not from the buck). It must not be fed from "
  "the ESP32 5V pin: the atomizer start current could pull down the controller supply.")
p("Humidifier data to record at the bench test: label voltage and current, measured current with a meter, mist output, "
  "and whether it has a built-in auto-off timer. " + TBD + ".", italic=True)

h("4. Wiring")
table(["From", "To", "Function"], [
    ["U1 GPIO18", "K1 IN1", "Humidifier command (HIGH = ON)"],
    ["Buck +5 V / GND", "K1 DC+ / DC-", "Relay coil supply"],
    ["Buck +5 V", "F1 (2 A), then K1 COM1", "Humidifier supply into the relay contact"],
    ["K1 NO1", "Humidifier + (USB VBUS, red)", "Switched +5 V"],
    ["Humidifier - (USB GND, black)", "Buck GND (- strip)", "Return"],
    ["C1 + / -", "Humidifier + / -, at the device", "Local buffer, + leg to the + wire"],
    ["S1 + / OUT / -", "U1 3V3 / GPIO27 / GND", "DHT22, unchanged from its own test"],
    ["U1 GND", "Buck GND", "Common ground"],
], [4.6, 4.6, 7.8])
p("Why these choices:")
b("The relay breaks the + side and uses NO (normally open), so the humidifier stays OFF if the ESP32, the code or the coil supply fails.")
b("The fuse goes on the + wire, close to the buck, and is rated below the wire. A short in the wet part of the chamber then opens F1 instead of the buck or the wiring.")
b("No flyback diode: the humidifier is not a bare motor or coil. It has its own driver board behind the USB input, so switching it does not "
  "produce the inductive spike that the pump needed a 1N4007 for. C1 smooths the inrush when the relay closes and keeps the 5 V rail steady.")
b("Keep the DHT22 out of the direct mist (opposite side of the box, mid-height). Mist on the sensor reads 99-100 % and stops the humidifier too early.")
b("A USB-A female socket on the NO1 / GND wires lets the humidifier plug in without cutting its cable (suggested 11 Dec).")
doc.add_picture(D + "/humidifier schematic wiring diagram.png", width=Cm(17))
p("Figure 1. Humidifier schematic wiring diagram (file: humidifier schematic wiring diagram.pdf).", italic=True)

h("5. Code")
p("Project code: claude_output\\sensorcode\\humidifier_control_code\\humidifier_control_code.ino (board NodeMCU-32S, esp32 core 2.0.17, "
  "library: DHT sensor library by Adafruit). It is a step-3 test sketch: the DHT22 module is copied unchanged from automatic_control_code, "
  "and a new HUMIDIFIER CONTROL MODULE is added. After the bench test this module replaces the humidifier part of automatic_control_code.")
table(["Setting", "Value", "Reason"], [
    ["ON threshold", "RH below 85 %", "Lower end of the target range"],
    ["OFF threshold", "RH 90 % or more", "Upper end of the target range (5 % hysteresis band)"],
    ["Overshoot guard", "OFF at once at RH 95 % or more", "Mist in an 80 L box raises RH fast; avoids wet caps"],
    ["Minimum ON / OFF time", "30 s / 30 s", "Same 30 s rule as the fans; stops relay chatter near a threshold"],
    ["Max-on limit", "15 min continuous, then 5 min rest", "If RH never reaches 90 %, something is wrong (lid open, water low, fans running)"],
    ["Fault latch", "3 max-on stops in a row", "Humidifier locks OFF until HR is sent, so it cannot run dry unattended"],
    ["Sensor ERR", "OFF at once", "3 failed DHT22 readings in a row (15 s) = no valid humidity"],
    ["Boot state", "All relays CH1-CH6 OFF", "Set before Serial starts; CH2-CH6 are held OFF for this whole test"],
    ["Control rate", "1 decision per second, DHT22 read every 5 s", "DHT22 needs at least 2 s between reads"],
], [3.6, 5.0, 8.4])
p("Serial output (115200 baud), every 5 s:")
p("ALL,airT=21.4,rh=83.2\nCTRL,mode=AUTO,hum=1,humWhy=RH<85,humOnS=12,rest=0,trips=0,fault=0", italic=True)
p("On every switch one event line is printed, for example HUM,ON,why=RH<85,rh=84.6,t=125. The reasons are RH<85, RH>=90, RH>=95, "
  "SENSOR_ERR, MAXON, MAXON_FAULT and MANUAL.")
table(["Command", "Action"], [
    ["H1 / H0", "Humidifier on / off (switches to MANUAL mode). The 15 min max-on limit still applies to H1."],
    ["A", "Back to automatic control"],
    ["HR", "Clear the max-on fault and rest timer (mode unchanged)"],
], [3.0, 14.0])
p("The board starts in AUTO. Send H0 first if the humidifier must stay off while wiring is checked.")
p("Code check before the bench test: the control logic was run on a PC simulation with the Arduino calls replaced by test stubs "
  "(not an ESP32 compile). 25 of 25 checks passed: relays OFF at boot, both thresholds, minimum on and off times, the 95 % guard, "
  "sensor ERR, max-on stop, rest, fault latch and HR, the manual commands, and the millis() rollover. "
  "The ESP32 compile and upload are done on the build PC when the team asks.")

h("6. Test procedure"); nreset()
n("With the 12 V supply OFF, wire the humidifier, relay channel 1 and the buck as in section 4. Check the buck output is 5.00 V before connecting.")
n("Fill the humidifier container and float the humidifier. Place it and the DHT22 in the closed 80 L box, sensor away from the direct mist. "
  "In open room air the RH cannot reach 90 %, so the max-on limit would stop it.")
n("Compile and upload humidifier_control_code (on the build PC, only when the team asks). Open the Serial Monitor at 115200 baud and send H0.")
n("Manual check: send H1 and confirm misting starts and CTRL shows hum=1; send H0 and confirm it stops. Measure the current with a meter in the + line.")
n("Automatic check: send A with the box closed. Record the log for at least 30 min: RH should rise to 90 %, the humidifier stop, RH fall back "
  "below 85 % and the humidifier restart. Save the Serial Monitor text for the graph.")
n("Safety checks: unplug the DHT22 data wire while misting (HUM,OFF,why=SENSOR_ERR within about 15 s, then reconnect); "
  "reset the board and confirm no relay clicks at boot.")
n("Build the graph with scripts\\humidifier\\humidifier_graph.py from the saved log.")

h("7. Results")
h("7.1 Manual relay tests, 17 December 2026 (PASS)", 2)
p("Run on the build PC over COM5 at 115200 baud, with the board on the existing automatic_control_code, which already has the H1 / H0 commands "
  "(nothing compiled or uploaded). Test A: H0, H1 for 10 s, H0. Test B (17:25:54 to 17:26:54, Beirut time): H0, H1 for 60 s, H0, with the "
  "humidifier outside the box and the DHT22 inside. Logs: claude_output\\humidifier_test\\ (serial log and script for each test).")
table(["Check", "Expected", "Result"], [
    ["AUTO baseline before test A", "Humidifier ON when RH < 85 %", "RH 50.4 %, CTRL hum=1: the automatic rule switched it ON. PASS"],
    ["H0 (manual mode)", "MODE,MANUAL,cmd=H0; hum=0", "As expected in both tests. PASS"],
    ["H1, test A (10 s)", "hum=1", "hum=1 on every CTRL line. PASS"],
    ["H1, test B (60 s)", "hum=1 for the whole minute", "hum=1 on all 12 CTRL lines. PASS"],
    ["H0 at the end", "hum=0", "hum=0 in both tests. PASS"],
    ["Other channels", "fan, cool, cfan, tec1, tec2, pump stay 0", "All stayed 0. PASS"],
    ["Board stability", "No reset", "No reset; every command answered at once. PASS"],
    ["RH during test B", "No real rise (humidifier outside the box)", "49.7 % before; 49.5 to 48.2 % then 48.7 % while ON; 48.9 % after. Room drift only"],
    ["Mist output", "Visual check by the team", "To confirm"],
], [4.4, 5.4, 7.2])
p("Conclusion (manual tests): the ESP32 switches the humidifier through relay channel 1 on command and from the automatic RH rule, and no other "
  "channel moves. The RH rise in the closed box is still to be measured. After the tests the board was left in MANUAL mode with all relays OFF.")
h("7.2 Closed-box automatic test with humidifier_control_code (" + TBD.lower() + ")", 2)
table(["Check", "Expected", "Result"], [
    ["Buck output, no load", "5.00 V", TBD],
    ["Humidifier current at 5 V", "About 0.3-0.5 A", TBD],
    ["Automatic ON below 85 %", "HUM,ON,why=RH<85", TBD],
    ["Automatic OFF at 90 %", "HUM,OFF,why=RH>=90 (after at least 30 s ON)", TBD],
    ["Time from 85 % to 90 % (box closed)", "Record in seconds", TBD],
    ["Highest RH after OFF (overshoot)", "Below 95 %", TBD],
    ["Sensor ERR", "HUM,OFF,why=SENSOR_ERR within about 15 s", TBD],
    ["Relays at boot", "No click, all OFF", TBD],
], [5.2, 6.0, 5.8])
placeholder("Figure 2. Humidifier wired to relay channel 1 (humidifier picture.jpg).")
placeholder("Figure 3. Humidifier misting in the closed box during the automatic test (humidifier test picture.jpg).")
placeholder("Figure 4. Humidifier test graph: RH over time with the ON periods shaded and the 85 % / 90 % lines "
            "(humidifier test graph.png / .pdf, from humidifier_graph.py).", 5)

h("8. Trials and troubleshooting")
table(["#", "Problem", "Cause", "Fix / result"], [
    ["1", "Humidifier needs a button press after power-on?", "Some USB humidifiers do",
     "Checked 11 Dec: this one starts misting as soon as it is powered, so a relay is enough"],
    ["2", "Bench test run without F1 and C1 (17 Dec)", "Parts not fitted yet",
     "Accepted for a short, attended test. Both must be fitted before any unattended or automatic run"],
    ["3", "COM5 busy at the first remote test", "Arduino IDE serial-monitor helper held the port",
     "Helper stopped (IDE left open), then the test ran"],
    ["4", "No RH rise in test B", "Humidifier outside the box, sensor inside", "Expected; closed-box run (6.2) still to do"],
], [0.8, 4.4, 5.0, 6.8])

h("9. Safety items still to fit")
b("F1: 2 A blade fuse on the humidifier + wire, at the buck end (hardware.md fuse list).")
b("C1: 100 uF, 16 V electrolytic across the humidifier input, + leg to the + wire.")
b("Water level: keep the float humidifier in enough water; the max-on limit and fault latch are a backup, not a level sensor. "
  "The float switch on GPIO36 (paused) would add a direct low-water stop.")
b("Keep every wire joint above the water line and away from the mist.")

h("10. Next steps")
b("Closed-box automatic test (6.2), then add the photos and the graph.")
b("Merge the humidifier module into automatic_control_code (latest 16 Dec version with the CH4-CH6 cooler).")
b("Step 2 (fans): during fruiting, fans run in CO2-driven bursts so they do not fight the humidifier (plan.md).")
doc.save(OUT); print("wrote", OUT)
