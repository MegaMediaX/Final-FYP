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


doc.add_heading("FYP Sensor Board - Chamber Fans: Wiring, Code and Test Report", 0)
p("Mushroom chamber project, sensor controller part, actuator stage step 2. DRAFT, 17 December 2026: fans wired by the team; "
  "manual relay test on 17 December 2026 PASSED (F1 for 60 s, CO2 fell 911 to 797 ppm). The new fan code is not yet compiled or uploaded; "
  "its automatic test is pending. Result: manual PASS, automatic PENDING.", italic=True)

h("1. Purpose")
p("The two chamber fans (one intake, one exhaust) exchange the chamber air with room air. Agaricus bisporus needs CO2 below 1000 ppm "
  "during pinning and fruiting; the compost and mycelium keep producing CO2, so the closed 80 L box must be vented. "
  "Venting also removes excess moisture and, when the room is cooler than the box, heat. The sensor ESP32 switches both fans through "
  "relay channel 2 from the CO2 reading (MH-Z14A) and the air temperature and humidity (DHT22). This step checks the fan wiring, "
  "the flyback diodes and the control code.")

h("2. How it works")
p("Each chamber fan is a 12 V DC brushless axial fan. A small driver chip inside the hub switches the motor coils one after the other "
  "(electronic commutation), so the rotor turns as long as a steady 12 V is applied. The fans are therefore controlled ON/OFF only, with no speed "
  "control. One fan blows room air into the chamber and the fan on the opposite wide wall pulls chamber air out, so fresh air crosses the whole bed, "
  "flushes the CO2 that the mushrooms breathe out and removes excess moisture.")
b("Relay switching: when GPIO19 goes HIGH, the opto-coupler on the relay input lights, the transistor drives the 5 V coil of "
  "relay channel 2, and the contact moves from NC to NO. COM is fed with the 12 V supply, so closing COM-NO powers the two fans. When GPIO19 goes LOW the spring "
  "opens the contact again. The ESP32 only drives a few milliamps into the opto input; the load current flows only through the relay contact.")
p("How the ESP32 reads the two sensors that decide when the fans run:")
b("MH-Z14A CO2 sensor (UART on GPIO16 RX / GPIO17 TX, 9600 baud): it is an NDIR sensor. An infrared lamp shines through a gas tube onto a "
  "detector with a 4.26 um filter, the wavelength that CO2 absorbs. The more CO2 in the tube, the less light reaches the detector, and the "
  "sensor's own processor turns this into ppm. The ESP32 sends the 9-byte read command FF 01 86 00 00 00 00 00 79; the sensor answers with 9 "
  "bytes starting FF 86, and CO2 (ppm) = byte 2 x 256 + byte 3. The code checks the last byte (checksum) and ignores the reading during the "
  "3-minute warm-up. Automatic baseline correction (ABC) is switched off, because the closed chamber never returns to fresh-air CO2.")
b("DHT22 (air temperature and humidity, GPIO27): inside the module a capacitive humidity element (a polymer film that takes up water, "
  "so its capacitance changes with RH) and an NTC thermistor are measured by a small chip that sends the result digitally. The ESP32 uses a "
  "single-wire protocol: it pulls the data line LOW to ask for a reading, then the sensor answers with 40 bits (16 bits RH, 16 bits "
  "temperature, 8-bit checksum), each bit coded by the length of a HIGH pulse. The Adafruit DHT library decodes the bits and checks the "
  "checksum. The sensor needs at least 2 s between readings; the code reads it every 5 s. Range 0-100 % RH (+/- 2-5 %), -40 to 80 C (+/- 0.5 C).")
h("3. Components used")
table(["Ref", "Component", "Role", "Supply"], [
    ["U1", "NodeMCU-32S (ESP32-D0WD-V3), sensor board", "Controller, USB to laptop (COM5)", "5 V from USB, 3.3 V logic"],
    ["K1", "8-channel relay module, channel 2 (SRD-05VDC-SL-C), trigger jumper on HIGH", "Switches the fans' + wire", "5 V coil supply from the buck"],
    ["S1", "DHT22 / AM2302 module (tested 10 Dec 2026)", "Air temperature and RH", "3.3 V from U1"],
    ["S2", "MH-Z14A NDIR CO2 sensor, UART, ABC off (tested 16 Dec 2026)", "Chamber CO2", "5 V"],
    ["M2, M3", "120 mm DC fans, intake and exhaust, in parallel", "Air exchange", "12 V, about 0.21 A each"],
    ["PSU2", "12 V, 20 A main supply (13.5-13.8 V)", "Fan power", "Mains"],
    ["D2, D3", "1N4007 rectifier diodes (1 A, 1000 V)", "Flyback diode across each fan", "-"],
    ["F2", "2 A blade fuse in an inline holder", "Protects the fan line", "To be fitted"],
], [1.4, 6.6, 4.6, 4.4])
p("Supply check: both fans together draw about 0.42 A at 12 V (5 W), far below the 10 A relay contact and the 2 A fuse. They run straight from "
  "the 12 V bus, not from the buck, so they do not load the 5 V rail that feeds the ESP32 and the relay coils.")
p("Fan label data to record at the bench test: rated voltage and current of each fan, and whether a third (tach) wire is present. " + TBD + ".", italic=True)

h("4. Wiring")
table(["From", "To", "Function"], [
    ["U1 GPIO19", "K1 IN2", "Fan command (HIGH = ON)"],
    ["Buck +5 V / GND", "K1 DC+ / DC-", "Relay coil supply"],
    ["12 V supply +", "F2 (2 A), then K1 COM2", "Fan supply into the relay contact"],
    ["K1 NO2", "M2 red (+) and M3 red (+)", "Switched +12 V, both fans in parallel"],
    ["M2 black (-) and M3 black (-)", "12 V supply GND", "Return"],
    ["D2 / D3 stripe (cathode)", "Fan + wire (each fan)", "Flyback diode, reverse biased while running"],
    ["D2 / D3 plain end (anode)", "Fan - wire (each fan)", ""],
    ["Tach wire (yellow), if present", "Not connected", "Not used"],
    ["U1 GND, buck GND, 12 V GND", "One common ground", "Reference for the relay input"],
], [4.6, 4.6, 7.8])
p("Why these choices:")
b("The relay breaks the + side and uses NO, so the fans stay OFF if the ESP32, the code or the coil supply fails.")
b("Both fans on one channel: intake and exhaust must run together, otherwise one fan only pressurises or depressurises the box.")
b("A DC fan has motor windings. When the relay opens, D2 and D3 give the winding current a path and protect the relay contact. "
  "Reversed, a diode shorts the 12 V supply, so the stripe must be on the + wire. An optional 100 uF, 25 V capacitor across the pair adds noise filtering.")
b("F2 on the + wire, close to the supply, protects the thin fan wires from a short.")
b("Mounting (as built): the two fans are fitted in holes drilled in the two wide walls of the chamber, facing each other. "
  "Intake on one wide wall and exhaust on the opposite one, so the air crosses the whole chamber and mixes it. The DHT22 stays out of the direct air path so the airflow does not skew the RH reading.")
b("Contamination guard (as built): the outside of both fans, the intake and the exhaust, is covered with a wire net. "
  "It stops insects, dust and debris getting into the chamber through either fan opening, so the air exchange does not bring contamination onto the mushroom bed.")
doc.add_picture(D + "/fans schematic wiring diagram.png", width=Cm(17))
p("Figure 1. Chamber fans schematic wiring diagram (file: fans schematic wiring diagram.pdf).", italic=True)

h("5. Code")
p("Project code: claude_output\\sensorcode\\fan_control_code\\fan_control_code.ino (board NodeMCU-32S, esp32 core 2.0.17, library: DHT sensor "
  "library by Adafruit). It is a step-2 test sketch: the DHT22 and MH-Z14A modules are copied unchanged from automatic_control_code, and a new "
  "FAN CONTROL MODULE is added. After the bench test this module replaces the fan part of automatic_control_code.")
table(["Demand", "ON when", "OFF when", "Fan action"], [
    ["CO2", "Above 1000 ppm", "Below 800 ppm", "Bursts: 30 s ON, 120 s pause, repeated while the demand lasts"],
    ["Temperature", "Air above 26.0 C", "Air 25.0 C or below", "Continuous"],
    ["High humidity", "RH above 95 %", "RH below 90 %", "Continuous"],
], [3.0, 3.4, 3.4, 7.2])
table(["Setting", "Value", "Reason"], [
    ["CO2 bursts", "30 s ON / 120 s pause", "Two 120 mm fans change the 80 L air many times a minute; a short burst flushes CO2 without drying the chamber (plan.md). "
                                              "The pause lets the MH-Z14A reading settle (about 2 min response)"],
    ["CO2 warm-up", "Ignored for 3 min after power-on", "MH-Z14A preheat time (datasheet)"],
    ["Temperature rule", "26.0 / 25.0 C, can be switched off", "Backup above the 18-25 C range; the cooler (ON at 24 C) acts first. Only useful when the room is cooler than the box: set FAN_TEMP_ENABLED = false if not"],
    ["Minimum switch time", "30 s", "Same rule as before; stops relay chatter"],
    ["Sensor ERR", "No demand from a lost sensor; fans OFF at once if CO2 and DHT22 are both lost", "Fail-safe"],
    ["Boot state", "All relays CH1-CH6 OFF", "Set before Serial starts; the other channels stay OFF for this test"],
], [3.4, 4.6, 9.0])
p("Serial output (115200 baud), every 5 s:")
p("ALL,airT=21.4,rh=88.0,co2=1120,co2warm=0\nCTRL,mode=AUTO,fan=1,fanWhy=CO2_BURST,dCO2=1,dT=0,dRH=0", italic=True)
p("On every switch one event line is printed, for example FAN,ON,why=CO2_BURST,co2=1120,airT=21.4,rh=88.0,t=605. "
  "The reasons are CO2_BURST, CO2_PAUSE, TEMP, RH, TEMP+RH, OK, SENSOR_ERR and MANUAL. Commands: F1 / F0 = fans on / off (MANUAL mode), A = automatic.")
p("Code check before the bench test: the control logic was run on a PC simulation with the Arduino calls and the CO2 UART replaced by test stubs "
  "(not an ESP32 compile). 23 of 23 checks passed: relays OFF at boot, CO2 ignored during warm-up, burst and pause timing, the CO2 hysteresis band, "
  "continuous running on high RH and temperature with their hysteresis, temperature taking priority over bursts, fans OFF when both sensors are lost, "
  "and the F1 / F0 / A commands.")

h("6. Test procedure"); nreset()
n("With the 12 V supply OFF, check with a meter: no short between 12 V + and -, COM2-NO2 open with the relay off, each diode conducting one way only.")
n("Keep the TEC wiring (CH5, CH6) disconnected. Switch the 12 V supply ON.")
n("Manual check (existing automatic_control_code already has F1 / F0, so no upload is needed): send F0, then F1 for about 10 s, then F0. "
  "Confirm both fans spin, airflow directions are right (intake in, exhaust out), and CTRL shows fan=1 then fan=0. Measure the current in the + line.")
n("Upload fan_control_code (on the build PC, only when the team asks). With the box closed, wait for the 3 min CO2 warm-up, then log at least 15 min. "
  "If CO2 is above 1000 ppm, check the 30 s / 120 s bursts and the drop in CO2. Breathing into the box raises CO2 for a quick test.")
n("Safety checks: reset the board and confirm no relay clicks at boot; unplug the CO2 sensor TX wire and check that the CO2 demand drops.")
n("Save the Serial Monitor text for the CO2 and fan-state graph.")

h("7. Results")
h("7.1 Manual relay test, 17 December 2026 (PASS)", 2)
p("Run on the build PC over COM5 at 115200 baud, with the board on the existing automatic_control_code, which already has the F1 / F0 commands "
  "(nothing compiled or uploaded). Sequence: 10 s of readings, F0, F1 for 60 s (18:28:50 to 18:29:50, Beirut time), F0. "
  "Script and full log: claude_output\\fans_test\\fans_manual_test_1min.ps1 and fans_manual_test_1min_2026-12-17_serial_log.txt.")
table(["Check", "Expected", "Result"], [
    ["F0 (manual mode)", "MODE,MANUAL,cmd=F0; fan=0", "As expected. PASS"],
    ["F1 for 60 s", "fan=1 for the whole minute", "fan=1 on all 12 CTRL lines. PASS"],
    ["F0 at the end", "fan=0", "fan=0. PASS"],
    ["Other channels", "hum, cool, cfan, tec1, tec2, pump stay 0", "All stayed 0. PASS"],
    ["Board stability", "No reset", "No reset; every command answered at once. PASS"],
    ["CO2 before (fans off)", "Steady", "911, 911, 904 ppm"],
    ["CO2 with fans on", "Falls", "880 to 797 ppm over 60 s; 796 ppm after F0. Drop 107 ppm (12 %) in one minute, steepest in the first 15 s. PASS"],
    ["RH and temperature", "Little change in 1 min", "RH 42.6-42.9 %, air 18.8 C, substrate 17.5 C"],
    ["Both fans spin, intake in / exhaust out", "Visual check by the team", "To confirm"],
], [4.4, 5.4, 7.2])
doc.add_picture(D + "/fans manual test graph.png", width=Cm(17))
p("Figure 2. CO2 before, during (shaded) and after 60 s of fans ON in the manual test, 17 December 2026 (file: fans manual test graph.pdf).", italic=True)
p("Conclusion (manual test): the ESP32 switches both fans through relay channel 2 on command, no other channel moves, and the airflow "
  "clearly lowers the chamber CO2 (911 to 797 ppm in one minute). This also shows that a 30 s burst removes most of the excess CO2, "
  "which supports the burst setting in the new code. After the test the board was left in MANUAL mode with all relays OFF.")
h("7.2 Automatic test with fan_control_code (" + TBD.lower() + ")", 2)
table(["Check", "Expected", "Result"], [
    ["Fan current, both fans at 12 V", "About 0.4 A", TBD],
    ["CO2 burst after warm-up", "FAN,ON,why=CO2_BURST, 30 s ON, 120 s pause", TBD],
    ["CO2 drop per burst (box closed)", "Record in ppm", TBD],
    ["Fans OFF below 800 ppm", "FAN,OFF,why=OK", TBD],
    ["RH during bursts", "Record the RH dip and recovery", TBD],
    ["Relays at boot", "No click, all OFF", TBD],
], [5.2, 6.0, 5.8])
doc.add_picture(D + "/chamber on base board picture.jpg", width=Cm(11))
p("Figure 3. Chamber fans fitted in holes drilled in the two wide walls, facing each other (file: chamber on base board picture.jpg).", italic=True)
placeholder("Figure 4. Automatic test graph: CO2 over time with the fan bursts shaded (fans test graph.png / .pdf, from fans_graph.py).", 5)

h("8. Trials and troubleshooting")
table(["#", "Problem", "Cause", "Fix / result"], [
    ["1", "Continuous fans would stop the humidifier holding 85 % RH", "Two fans give hundreds of air changes per hour in 80 L (4 Dec review)",
     "CO2 rule changed to 30 s bursts with a 120 s pause"],
    ["2", "CO2 1474 ppm with fans off in the 17 Dec humidifier test", "CO2 sensor still in its 3 min warm-up (co2warm=1)",
     "Expected: the fan rule ignores CO2 during warm-up"],
    ["3", "Bench test without F2", "Fuse not fitted yet", "Accepted for a short, attended test; must be fitted before an automatic run"],
    ["4", "Serial Monitor held COM5 during the first remote test (humidifier)", "Arduino IDE serial-monitor helper open",
     "Helper stopped (IDE left open); COM5 was free for the fan test"],
], [0.8, 4.4, 5.0, 6.8])

h("9. Next steps")
b("Confirm both fans spin in the right directions, then run the automatic test (6.2) and add the photos.")
b("Fit F2 (2 A) and confirm D2 / D3 orientation before any automatic run.")
b("Merge the fan and humidifier modules into automatic_control_code (latest 16 Dec version with the CH4-CH6 cooler), then step 6: all actuators in automatic mode.")
b("Tune the burst length and pause from the CO2 and RH graphs of the closed-box run.")
doc.save(OUT); print("wrote", OUT)
