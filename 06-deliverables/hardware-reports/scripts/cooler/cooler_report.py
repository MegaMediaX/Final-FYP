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


doc.add_heading("FYP Sensor Board - Peltier (TEC) Cooler and Heater: Wiring, Power, Code, Heat-Limit Study and Test Report", 0)
p("Mushroom chamber project, sensor controller part, actuator stage step 5. DRAFT, 18 December 2026. Short manual runs of both TEC halves "
  "PASSED on 16 December 2026 on the 12 V supply. The automatic cooler sequence is not yet tested, the fuses are being fitted, and the "
  "cooler current is still an estimate. The battery-backup power path is being wired now. Update 19 December 2026: by the team's decision, "
  "TEC half 2 (CH6) is rewired with reversed polarity and becomes the heater, so the chamber is heated below 18 C and cooled above 25 C "
  "(sections 9 and 10). Result: manual PASS, automatic PENDING.", italic=True)

h("1. Purpose")
p("Agaricus bisporus fruits at 18-25 C. The 80 L box is warmed by the room, the compost and the electronics, so it needs active cooling. "
  "The cooler is a Peltier kit: four TEC1-12705 thermoelectric modules on a 200 mm finned cold plate inside the box, with their hot side on "
  "two heatsinks cooled by four 80 mm fans on the roof. The sensor ESP32 switches the hot-side fans and the two TEC halves through relay "
  "channels 4, 5 and 6 from the air temperature (DHT22, with the DS18B20 average as backup). This step checks the cooler wiring, the "
  "fuses, the return wiring after the 16 December incident, the switching sequence and the 12 V power path with battery backup.")

h("2. How it works")
p("A Peltier module (TEC, thermoelectric cooler) is a flat sandwich of many small p-type and n-type semiconductor pellets (bismuth telluride) "
  "between two ceramic plates. The pellets are connected in series electrically and in parallel thermally. When a DC current flows through them, "
  "the charge carriers take heat with them from one plate to the other (the Peltier effect): one face becomes cold and the other hot. The TEC1-12705 "
  "is rated 12 V and about 5 A maximum.")
b("Cold side: the four modules sit on the 200 mm finned cold plate inside the chamber, under the roof. The fins cool the chamber air; the "
  "cooled air is heavier, sinks toward the bed, and the chamber fans help to mix it.")
b("Hot side: the hot face must get rid of the heat taken from the chamber plus the electrical power of the module, which is more than the "
  "cooling itself. The heatsinks and their four fans on the roof do this. Without the fans the hot side overheats in seconds and the module is "
  "damaged, so the code never runs a TEC without its fans.")
b("Reversing the current makes the module heat instead of cool. From 19 December 2026 TEC half 2 (C+D) is wired the other way round and is used as the heater (section 9).")
p("Switching: relay CH4 (GPIO25) powers the four hot-side fans, CH5 (GPIO13) and CH6 (GPIO14) each power one half (two modules in parallel). When a "
  "GPIO goes HIGH, the opto-coupler on the relay input drives the 5 V coil and the contact connects the 12 V bus to the load. The sequence is "
  "fans first, TEC half 1 after 10 s, TEC half 2 after a further 2 s; when the cooler stops, the TECs go OFF first and the fans run on for 60 s.")
p("How the ESP32 reads the temperature that decides when the cooler runs:")
b("DHT22 (air temperature and humidity, GPIO27): inside the module a capacitive humidity element (a polymer film that takes up water, "
  "so its capacitance changes with RH) and an NTC thermistor are measured by a small chip that sends the result digitally. The ESP32 uses a "
  "single-wire protocol: it pulls the data line LOW to ask for a reading, then the sensor answers with 40 bits (16 bits RH, 16 bits "
  "temperature, 8-bit checksum), each bit coded by the length of a HIGH pulse. The Adafruit DHT library decodes the bits and checks the "
  "checksum. The sensor needs at least 2 s between readings; the code reads it every 5 s. Range 0-100 % RH (+/- 2-5 %), -40 to 80 C (+/- 0.5 C).")
b("DS18B20 x2 (backup temperature, 1-Wire bus on GPIO33 with a 4.7 kOhm pull-up): each probe holds a digital thermometer chip with its own "
  "64-bit address, so both share one wire. The ESP32 sends a 'convert' command to both, waits 750 ms (12-bit resolution, 0.0625 C steps), then "
  "reads each probe by its address. The code averages the two probes and uses this value only if the DHT22 has no valid reading.")
h("3. Components used")
table(["Ref", "Component", "Role", "Supply"], [
    ["U1", "NodeMCU-32S (ESP32), sensor board", "Controller, USB to laptop (COM5)", "5 V from USB, 3.3 V logic"],
    ["K1", "8-channel relay module, CH4-CH6 (SRD-05VDC-SL-C, 10 A per channel), trigger jumper on HIGH", "Switches the + wire of the fans and each TEC half", "5 V coil supply from the buck"],
    ["TEC A-D", "4 x TEC1-12705 Peltier modules (40 x 40 mm), two halves of two in parallel", "A+B cooling, C+D heating (reversed)", "12 V bus, about 7-8 A per half (estimate)"],
    ["S3", "Third DS18B20 bolted to the inside fin plate, on the GPIO33 bus (proposed)", "Plate temperature for the heater safety rule", "3.3 V from U1"],
    ["M4-M7", "4 x 80 mm hot-side fans of the cooler kit, on the roof", "Remove heat from the hot sinks", "12 V, about 0.8 A total"],
    ["S1, S2", "DHT22 (GPIO27), DS18B20 x2 (GPIO33)", "Control temperature", "3.3 V from U1"],
    ["PSU2", "12 V, 20 A mains supply, set to 13.6 V", "Main power", "Mains"],
    ["BT1", "2 x 12 V, 20 Ah lead-acid batteries in parallel (one 40 Ah pack)", "Backup power", "-"],
    ["LVC1", "Low-voltage cut-off, 12 V, cuts at 11.5 V, rated 30 A or more", "Stops deep discharge of the pack", "-"],
    ["D1, D2", "Schottky diodes, MBR3045PT class (30 A, 45 V), on a heatsink", "Join the supply and the pack onto the bus", "-"],
    ["CHG1", "PWM charger from mains (existing unit is 5 A)", "Keeps the pack charged", "Mains"],
    ["F1-F6", "Blade fuses in rated inline holders: 20 A, 30 A, 2 A, 10 A, 10 A, 3 A", "Protect each wire", "Being fitted"],
    ["C1", "2200 uF, 25 V electrolytic", "Bus buffer at the cooler", "-"],
], [1.4, 6.4, 4.6, 4.6])
p("Why two halves: one relay channel is rated 10 A, and the four modules together are expected to draw 14-16 A at 12 V (thermal study, "
  "10 December 2026). Two modules per channel keep each contact at about 7-8 A, under its rating, and let the second half start 2 s after "
  "the first to limit the inrush on the bus.")
p("Module label data and measured currents to record at the bench test: " + TBD + ".", italic=True)

h("4. Wiring")
table(["From", "To", "Function"], [
    ["U1 GPIO25", "K1 IN4", "Hot-side fans command (HIGH = ON)"],
    ["U1 GPIO13", "K1 IN5", "TEC half 1 command (modules A+B)"],
    ["U1 GPIO14", "K1 IN6", "TEC half 2 command (modules C+D)"],
    ["Buck +5 V / GND", "K1 DC+ / DC-", "Relay coil supply"],
    ["12 V bus +", "F3 (2 A), then K1 COM4", "Fan supply"],
    ["K1 NO4", "M4-M7 red (+)", "Switched +12 V to the hot-side fans"],
    ["12 V bus +", "F4 (10 A), then K1 COM5", "TEC half 1 supply"],
    ["K1 NO5", "TEC A red and TEC B red", "Switched +12 V, two modules in parallel"],
    ["12 V bus +", "F5 (10 A), then K1 COM6", "TEC half 2 supply"],
    ["K1 NO6", "TEC C black and TEC D black", "Switched +12 V into the black leads: reversed, so C+D heat the inside plate"],
    ["TEC A, B black (-)", "Bus - / pack -, direct", "Short 2.5 mm2 returns on screw terminals"],
    ["TEC C, D red", "Bus - / pack -, direct", "Return of the heater half (reversed polarity)"],
    ["M4-M7 black (-)", "Bus -", "Fan return"],
    ["U1 GND, buck GND, bus -", "One common ground", "Reference for the relay inputs"],
], [4.6, 4.8, 7.6])
p("Why these choices:")
b("The relays break the + side and use NO, so the cooler is OFF if the ESP32, the code or the coil supply fails.")
b("Each fuse sits on the + wire close to the bus and is rated below its wire (2.5 mm2 for the TEC lines, 4 mm2 for the bus and battery lines).")
b("The TEC negatives go straight to the bus - (which is the pack -) with a short, thick wire. On 16 December a thin jumper in this return path burned "
  "(section 8), so the rule is now: no breadboard, dupont or twisted joints, and a voltage drop under 0.1 V from pack - to each TEC - while running.")
b("A TEC with no airflow on its hot side overheats in seconds. The hot-side fans therefore have their own channel, and the code closes a TEC "
  "relay only while the fans run.")
b("C1 (2200 uF) at the cooler holds the bus up when the TEC halves switch on.")
b("Mounting (as built): the Peltier kit is fitted through an opening drilled in the roof of the chamber, with the cold plate inside the box and the hot "
  "sinks and their fans on top, outside. The joint around the kit is sealed with silicone so that no air leaks in or out and no water can come in from above.")
doc.add_picture(D + "/cooler schematic wiring diagram.png", width=Cm(17))
p("Figure 1. Cooler and battery-backup schematic wiring diagram (file: cooler schematic wiring diagram.pdf).", italic=True)

h("5. Power path and battery backup")
p("The cooler is the largest load in the system, so the 12 V power path is part of this step. The supply and the battery pack each feed the "
  "12 V bus through their own fuse and Schottky diode. The diodes stop the supply from driving current into the pack, and stop the pack from "
  "feeding back into the supply. Whichever source is higher carries the load.")
table(["Path", "Parts in order", "Notes"], [
    ["Main", "PSU2 (set to 13.6 V) -> F1 20 A -> D1 Schottky -> bus +", "Bus about 13.0 V on mains (13.6 V minus about 0.5-0.6 V diode drop)"],
    ["Backup", "Pack + -> F2 30 A -> LVC1 (11.5 V cut-off, >= 30 A) -> D2 Schottky -> bus +", "Two batteries in parallel as one 40 Ah pack, so one fuse and one diode"],
    ["Charger", "CHG1 on the pack terminals", "Not on the bus side of D2"],
    ["Return", "Common bus -: PSU2 -, pack -, LVC1 GND, TEC and fan returns, buck GND", "4 mm2 for the main lines"],
], [2.2, 7.6, 7.2])
p("Diode heat: at 15 A a 30 A Schottky drops about 0.5-0.6 V, so it dissipates about 8-10 W and needs a heatsink. Use both halves of the "
  "MBR3045PT package in parallel (common cathode).")
p("Battery runtime estimate with the cooler running: the pack holds 40 Ah, and the LVC stops it at about half charge, so about 20 Ah is usable. "
  "The full load with the cooler is about 16-17 A (TECs 14-16 A, fans, buck and ESP32), which gives about 1.2 h of continuous cooling. "
  "The cooler cycles between 24 C and 21 C, so in practice the runtime on battery is about 1-2 h. Without the cooler the other loads draw "
  "only a few amps and the pack lasts much longer. Both figures are estimates until the runtime is measured with a meter.")
p("Checks for the power path: with mains on, the current in the pack line (F2) should be close to zero. The charger holds the pack near "
  "13.6-13.8 V, so if the pack shares the load on mains, raise PSU2 slightly or lower the charger float voltage. The existing 5 A charger "
  "cannot keep up with the cooler, so the pack is backup only.")
placeholder("Figure 2. Power path as wired: PSU2, F1, D1 and D2 on the heatsink, pack with F2 and LVC1, charger on the pack terminals (power path picture.jpg).")

h("6. Code")
p("The cooler module is part of automatic_control_code (16 December 2026 version with the CH4-CH6 split), which runs on the sensor board. "
  "The same module is carried unchanged into the Blynk IoT sketch (claude_output\\iot\\blynk_sensor_board). Board NodeMCU-32S, esp32 core 2.0.17.")
table(["Setting", "Value", "Reason"], [
    ["Cooler ON", "Air temperature above 24.0 C", "Inside the 18-25 C range, with margin before 25 C"],
    ["Cooler OFF", "21.0 C or below", "3 C band stops short cycling"],
    ["Minimum ON / OFF", "3 min each", "Protects the Peltier modules from rapid thermal cycling"],
    ["Fan lead", "Hot-side fans start 10 s before TEC half 1", "Airflow on the hot sinks before any heat is pumped"],
    ["Stagger", "TEC half 2 starts 2 s after half 1", "Limits the inrush on the bus"],
    ["Fan run-on", "Fans keep running 60 s after both TECs stop", "Clears the heat left in the hot sinks"],
    ["Interlock", "A TEC relay is ON only while the fans are ON", "Also applies to the manual CA / CB commands"],
    ["Heating (new)", "CH6 is the heater from 19 Dec", "Done in heat_cool_control_code, see below"],
    ["Sensor ERR", "No valid temperature -> cooler OFF at once", "Fail-safe"],
    ["Boot state", "All relays OFF", "Set before Serial starts"],
], [3.4, 5.6, 8.0])
p("Serial commands: C1 / C0 = cooler on / off with the full sequence; CF1 / CF0 = hot-side fans only; CA1 / CA0 = TEC half 1; CB1 / CB0 = "
  "TEC half 2 (CA1 and CB1 are refused until CF1 is sent); A = automatic. The status line shows the three cooler relays, for example:")
p("CTRL,mode=AUTO,fan=0,hum=0,cool=1,cfan=1,tec1=1,tec2=1,pump=0", italic=True)

h("6.1 Heat / cool control code (19 December 2026)", 2)
p("Project code: claude_output\\sensorcode\\heat_cool_control_code\\heat_cool_control_code.ino. It is automatic_control_code (16 December) with the "
  "cooler module changed for the CH6 polarity swap. The sensor modules, fans, humidifier and pump are unchanged. CH5 (TEC half 1) now only cools "
  "and CH6 (TEC half 2, reversed) only heats.")
table(["Setting", "Value", "Reason"], [
    ["Control temperature", "DS18B20 average (tavg); DHT22 air if both probes fail", "The team's program uses the average temperature"],
    ["Cooling (CH4 + CH5)", "ON above 25.0 C, OFF at 18.0 C or below; 3 min minimum ON and OFF", "Team's program"],
    ["Heating (CH4 + CH6)", "ON below 18.0 C, OFF at 20.0 C or above", "Team's program, 2 C hysteresis"],
    ["Heating burst", "At most 5 min ON, then at least 3 min OFF", "The heater gives 10-20 times the heat needed (section 10.3)"],
    ["Mode change", "10 min wait after cooling stops before heating may start, and the other way round", "Cooling ends at 18 C, where heating starts"],
    ["Interlock", "CH5 and CH6 never ON together, in automatic and in manual commands", "The halves would fight each other"],
    ["Sequence", "Hot-side fans first, TEC relay after 10 s; fans run on 60 s after the TEC stops", "Same as before; the fans also run in heating"],
    ["Alerts", "ALERT,HIGH_TEMP above 27 C (heater forced OFF); ALERT,LOW_TEMP below 16 C for 10 min", "Fault and heater-not-keeping-up warnings"],
    ["Sensor ERR", "No valid temperature: cooling and heating OFF at once", "Fail-safe"],
], [3.4, 7.6, 6.0])
p("Commands: C1 / C0 = cooling on / off; HT1 / HT0 = heating on / off (H1 / H0 stay the humidifier); CF1 / CF0 = hot-side fans; CA1 / CA0 = TEC half 1 "
  "(cooling); CB1 / CB0 = TEC half 2 (heating). C1 is refused while heating is on, HT1 while cooling is on, and CA1 / CB1 while the other half is on. "
  "A = automatic. Each change prints a line such as THERM,HEAT_ON,T=17.81.")
p("CTRL,mode=AUTO,fan=0,hum=0,cool=0,heat=1,cfan=1,tec1=0,tec2=1,pump=0,fanWhy=-,tmode=HEAT,tctl=17.81,why=COLD", italic=True)
b("heat = 1 and tec2 = 1: heating is on (CH6). tmode is COOL, HEAT or IDLE; tctl is the temperature used for the decision.")
b("why: HOT / COLD (mode started), HOT_WAIT / COLD_WAIT (waiting for the minimum OFF time or the 10 min mode change), COOL_DONE, HEAT_DONE, "
  "HEAT_MAX_ON (5 min burst ended), HEAT_OVERTEMP, SENSOR_ERR, OK.")
p("Serial Monitor output (115200 baud), every 5 s, while the cooler is running (format from the 16 December code; values are an example):")
p("ALL,t1=23.9,t2=24.1,tavg=24.0,airT=24.6,rh=88.0,soil1=..,soil2=..,soil=..,co2=850,co2warm=0\n"
  "CTRL,mode=AUTO,fan=0,hum=0,cool=1,cfan=1,tec1=1,tec2=1,pump=0,fanWhy=OK", italic=True)
b("t1, t2, tavg: the two DS18B20 probes and their average (C); airT and rh: DHT22 air temperature (C) and humidity (%).")
b("cool = 1: the cooler is ON; cfan, tec1, tec2: the state of relays CH4, CH5 and CH6 (1 = ON). A sensor with no valid reading prints ERR.")
b("mode=MANUAL appears after a C, CF, CA or CB command, until A is sent.")
h("7. Test procedure"); nreset()
n("Fit F1-F6 and check each holder is rated for its fuse. With all power OFF, check with a meter: no short between bus + and bus -, each COM-NO "
  "open with the relays off, and D1 and D2 the right way round (cathode to bus +).")
n("Power path: switch on PSU2 only and read the bus voltage (about 13.0 V). Then connect the pack and read the current in the F2 line (about 0 A on mains). "
  "Switch PSU2 off and confirm the bus stays up from the pack with no reset of the ESP32.")
n("Manual cooler check, attended, nobody else using the PC: send the manual-mode command, then CF1, then CA1 for about 30 s, CA0; then CB1 for about 30 s, CB0; then CF0.")
n("While each half runs, measure its current with a clamp meter and the voltage drop from pack - to the TEC - terminal (under 0.1 V; above 0.3 V means a bad joint).")
n("Run C1 and log the sequence: fans first, TEC half 1 after 10 s, TEC half 2 after 2 s more. Send C0 and confirm both TECs stop at once and the fans run on for 60 s. "
  "Measure the total cooler current.")
n("Automatic test: send A with the box closed and log at least one full cycle (ON above 24 C, OFF at 21 C). Record the chamber temperature, the cold-plate "
  "and hot-sink temperatures, and the current.")
n("Battery runtime: with mains off and the cooler in automatic mode, log the pack voltage until the LVC cuts at 11.5 V.")

h("8. Results")
h("8.1 Short manual runs, 16 December 2026 (PASS)", 2)
table(["Check", "Expected", "Result"], [
    ["TEC half 1 (CH5, GPIO13), on the 12 V supply", "Plate turns cold, no smell", "About 3 s, 10 s, 30 s, then about 2 min. Plate clearly cold, no smell. PASS"],
    ["TEC half 2 (CH6, GPIO14), on the 12 V supply", "Plate turns cold, no smell", "About 3 s, 30 s, then about 1.5 min. PASS"],
    ["TEC modules after the incident", "Still working", "Both halves still cool. PASS"],
    ["Relays after the incident", "No damage", "No relay found damaged. PASS"],
], [5.4, 4.4, 7.2])
doc.add_picture(D + "/cooler in roof picture.jpg", width=Cm(11))
p("Figure 3. Peltier cooler kit fitted in the roof of the chamber and sealed with silicone (file: cooler in roof picture.jpg).", italic=True)
h("8.2 Automatic sequence and measurements (" + TBD.lower() + ")", 2)
table(["Check", "Expected", "Result"], [
    ["Current, TEC half 1 at 12 V", "About 7-8 A", TBD],
    ["Current, TEC half 2 at 12 V", "About 7-8 A", TBD],
    ["Total cooler current", "14-16 A", TBD],
    ["Voltage drop pack - to each TEC -", "Under 0.1 V", TBD],
    ["C1 sequence timing", "Fans, +10 s TEC 1, +2 s TEC 2", TBD],
    ["C0 run-on", "TECs off at once, fans 60 s more", TBD],
    ["Automatic cycle", "ON above 24 C, OFF at 21 C, 3 min minimum", TBD],
    ["Bus voltage on mains / on battery", "About 13.0 V / about 12.2 V", TBD],
    ["Pack current with mains on", "About 0 A", TBD],
    ["Battery runtime with the cooler", "About 1-2 h", TBD],
], [5.6, 5.4, 6.0])
placeholder("Figure 4. Automatic test graph: chamber temperature over time with the cooler ON periods shaded (cooler test graph.png).", 5)

h("9. Heating mode: TEC half 2 reversed (CH6)")
p("A thermoelectric module pumps heat in the direction of its current, so reversing the supply polarity makes the side that cooled become the "
  "hot side. All four modules sit between the same inside finned plate and the same outside hot sinks. With half 2 (modules C and D) wired the "
  "other way round, it pumps heat from the room into the chamber, while half 1 (A and B) still cools. The team decided on 19 December 2026 to do "
  "this with a fixed wiring change, so no extra relays are needed. K1 NO6 now feeds the black leads of C and D, and their red leads go to bus -. "
  "This replaces the earlier plan of leaving heating out, which only raised a low-temperature alert.")
table(["Mode", "Relays ON", "Set points (team's program)", "Heat flow"], [
    ["Cooling", "CH4 fans + CH5 (A+B)", "ON above 25 C, OFF at 18 C", "Inside plate cold, heat pumped out to the hot sinks"],
    ["Heating", "CH4 fans + CH6 (C+D)", "ON below 18 C, OFF at 20 C", "Inside plate warm, heat pumped in from the room"],
    ["Idle", "None (fans run on 60 s)", "Between the two", "-"],
], [2.2, 4.0, 4.4, 6.4])
p("The team's program (19 December 2026): when the average temperature is above 25 C, cooling runs until it is back down to 18 C. When it is "
  "below 18 C, the heater runs until it reaches 20 C (2 C of hysteresis, so the heater does not switch on and off at 18 C). Because cooling stops "
  "exactly where heating starts, the temperature can dip just below 18 C after a cooling run. The code therefore waits 10 min after one mode stops "
  "before the other may start, so the two halves do not take turns.")
p("Is it feasible? Yes, with these conditions:")
b("Never both halves at once. With CH5 and CH6 on together the two halves fight each other and waste about 200 W. The code interlocks them "
  "and waits 10 min after one mode stops before the other starts, so the plate does not swing from cold to hot at once (thermal stress on the modules).")
b("Because 18 C and 25 C are the edges of the required range, the temperature will briefly go just outside the range before each mode starts. "
  "The set points are constants at the top of the code if the team wants a margin later (for example 18.5 C and 24.5 C).")
b("The hot-side fans (CH4) also run in heating mode. The outside sinks then absorb heat from the room, and the airflow keeps them near room temperature. "
  "The existing interlock (a TEC relay only while CH4 is ON) already covers CH6.")
b("Cooling now uses only two modules. With the shared hot sinks, the model in section 10 gives about 44-47 W of cooling from two modules against about "
  "52-57 W from four, because four modules at 12 V overheat the sinks and lose efficiency. So the loss is small, but the pull-down test must confirm it.")
b("Electrically nothing changes. The current is the same size in either direction, so the 10 A fuse F5 and the relay rating still apply.")

h("10. Chamber heat-limit study")
p("This study answers two questions: how much heat the chamber can take before a part softens or melts, and what happens if the heater "
  "stays on by mistake (for example a stuck relay or a code fault). Heat loss through the walls uses the thermal study model: about 4.7 W per C "
  "for the bare PP box and about 0.8 W per C if 5 cm XPS is added outside. Whether the XPS will be fitted is not decided yet, so both cases "
  "are given; the bare box is the current build. The room is taken as 25 C unless stated. All figures are estimates, not measurements.")
h("10.1 Temperature limits of the parts", 2)
table(["Part", "Safe limit", "Fails at", "Source / note"], [
    ["Mushrooms (Agaricus mycelium and pins)", "About 25 C", "Harmed above about 30 C", "Growing range 18-25 C (project brief)"],
    ["XPS insulation (only if fitted; not decided)", "About 70 C", "About 75 C (softens, shrinks)", "Typical maximum service temperature of XPS"],
    ["PP box (80 L clear box)", "About 100 C", "Softens about 140 C, melts about 160 C", "Typical polypropylene data"],
    ["Silicone seal around the kit (roof)", "Over 150 C", "-", "Not a limit here"],
    ["Cooler kit plastic housing", "Keep below 60 C", "Unknown plastic, take about 80 C", "Material not given; treat as ABS-like"],
    ["TEC1-12705 modules", "Keep below 80 C", "Solder and seal damage above this", "Standard (not high-temperature) module"],
    ["DHT22 in the chamber", "80 C", "-", "Datasheet operating range"],
], [4.6, 2.6, 4.4, 5.4])
p("The weakest limits are the mushrooms (about 30 C) and, for the hardware, the kit's plastic housing (and the XPS, if it is added). The PP box itself is not the first part to fail.")
h("10.2 Steady heater power the chamber can take", 2)
p("If a heater delivers P watts for a long time, the air settles at room temperature + P / (heat loss per C). The table turns each limit into the "
  "largest steady heater power, with the room at 25 C.")
table(["Limit reached", "Bare PP box, current build (4.7 W/C)", "If 5 cm XPS is added (0.8 W/C)"], [
    ["30 C (mushrooms harmed)", "About 24 W", "About 4 W"],
    ["70 C (XPS safe limit)", "About 210 W", "About 36 W"],
    ["100 C (PP safe limit)", "About 350 W", "Not reached: the XPS fails first"],
], [5.0, 6.0, 6.0])
h("10.3 Heat the chamber needs, and what the TEC heater gives", 2)
table(["Room temperature", "Heat to hold 18 C, bare PP box", "Heat to hold 18 C, if XPS is added"], [
    ["15 C", "About 14 W", "About 2.4 W"],
    ["10 C", "About 38 W", "About 6.4 W"],
    ["5 C", "About 61 W", "About 10 W"],
], [5.0, 6.0, 6.0])
p("Venting with the chamber fans adds to this when the room is cold, because each CO2 burst replaces warm chamber air with room air.")
p("Heater output: a model of the TEC1-12705 built from its datasheet maxima (15.4 V, 5 A, 68 C) gives two modules at 12 V about 110-140 W into the "
  "chamber at the start of heating, at about 7.5-8.5 A. That is about 2 to 10 times what the bare box needs (and 10 to 20 times what it would need "
  "with XPS). So the heater will run in short bursts, and the air will overshoot unless the heater switches off early (at about 20 C). The "
  "protections in 10.5 are also needed.")
h("10.4 If the heater stays on (fault case)", 2)
table(["Case", "Air settles at", "Inside plate", "Result"], [
    ["Bare PP box (current build)", "About 40-50 C", "About 80-110 C", "Mushrooms killed; kit housing and modules overheated; box survives"],
    ["If 5 cm XPS is added", "About 85-105 C", "About 120-130 C", "XPS fails, kit housing melts, module damage; PP near its limit"],
], [3.2, 3.2, 3.2, 7.4])
p("How long it takes (about 100 W heater, starting at 18 C, room 25 C). Empty box about 5 kJ/C (box, plate, air); loaded with about 10 kg of compost and casing about 30 kJ/C (estimates):")
table(["Chamber", "Reaches 30 C", "Reaches 40 C", "Reaches 50 C", "Reaches 70 C"], [
    ["Bare box, empty (bench tests)", "About 10 min", "About 30 min", "Not reached (settles near 46 C)", "Not reached"],
    ["Bare box, loaded", "About 1 h", "About 2.5 h", "Not reached", "Not reached"],
    ["With XPS, empty", "About 10 min", "About 20 min", "About 30 min", "About 50 min"],
    ["With XPS, loaded", "About 1 h", "About 2 h", "About 3 h", "About 5 h"],
], [4.4, 3.0, 3.0, 3.4, 3.2])
p("Conclusion: the chamber cannot take the TEC heater running continuously. In the bare box the air would settle near 40-50 C: the box survives, "
  "but the mushrooms die and the plate gets hot enough to damage the kit housing. If XPS is added, anything above about 36 W held for hours "
  "overheats the insulation, and the heater gives about 100 W or more. In normal use this is not a problem, because the heater runs only in "
  "short bursts below 18 C. But a stuck relay or a code fault would kill the crop within about an hour and damage the hardware within a few hours, "
  "or in well under an hour with an empty box.")
h("10.5 Protections required for heating mode", 2)
table(["Layer", "Rule", "Why"], [
    ["Code: set points (done)", "Heat ON below 18 C, OFF at 20 C", "Stops early; the heater is much stronger than needed"],
    ["Code: interlock (done)", "CH5 and CH6 never ON together, also in manual commands; 10 min wait between modes; CH6 only with CH4 fans ON", "No fighting halves, less thermal stress"],
    ["Code: maximum ON time (done)", "Heating ON at most 5 min, then at least 3 min OFF", "Limits overshoot and a stuck-on run"],
    ["Code: over-temperature (done)", "Heater OFF and ALERT,HIGH_TEMP above 27 C", "Catches a sensor or logic fault"],
    ["Code: plate limit (planned)", "Heater OFF if the plate is above 50 C, once S3 is fitted", "Protects the kit housing"],
    ["Code: sensor ERR", "No valid temperature -> heater and cooler OFF", "Fail-safe, as for cooling"],
    ["Sensor S3 (proposed)", "Third DS18B20 bolted to the inside fin plate, on the same GPIO33 bus", "Plate temperature for the 50 C rule"],
    ["Hardware cut-out (optional, not fitted)", "A 60 C normally closed thermostat on the inside plate, in series with the CH6 line, could be added later", "Would work even if the ESP32 or the relay fails; not fitted, team to decide"],
    ["Alerts", "Low-temperature alert if the air stays below 16 C (heater not keeping up); high-temperature alert above 27 C", "Phone alert once Blynk is running"],
], [3.4, 7.4, 6.2])
p("The full option, a polarity-reversing stage on both halves (two 30 A changeover relays per half and one extra ESP32 output), would let all "
  "four modules cool or heat. It is not needed with the fixed split, and stays as future work if the cooling test shows two modules are not enough.")

h("11. Trials and troubleshooting")
table(["#", "Problem", "Cause", "Fix / result"], [
    ["1", "16 Dec, 18:59: during a TEC test the common negative wire from the 12 V supply burned; ESP32 USB dropped, relays reset off",
     "Thin 0.4 mm jumper in the TEC return path (judged, not proven)", "Return rule: short 2.5 mm2 wire on screw terminals, voltage drop under 0.1 V"],
    ["2", "16 Dec, about 19:20: a 10 s test smoked again", "Thinner, jointed return wire", "Supply switched off at once; no module or relay damaged"],
    ["3", "One run lasted about 25 s longer than planned", "Serial commands blocked while the PC was in use", "No TEC tests while someone uses the PC"],
    ["4", "Four modules exceed one relay channel", "14-16 A expected, 10 A per channel", "Split into two halves on CH5 and CH6, 10 A fuse each"],
    ["5", "Bench tests run without fuses", "Fuses not yet bought", "Short, attended runs only; all fuses before any automatic run"],
], [0.8, 5.4, 4.6, 6.2])

h("12. Next steps")
b("Fit F1-F6 and C1, finish the battery path, and run the power-path checks in section 7.")
b("Measure the cooler current and the return voltage drops, then confirm the fuse and wire sizes.")
b("Rewire TEC half 2 with reversed polarity and check with a short attended CB1 run that the plate warms. Until a hardware cut-out is decided, do not leave heating running unattended for long periods.")
b("Upload heat_cool_control_code and test heating (HT1, then automatic below 18 C) and cooling (C1), watching the plate and the CTRL lines.")
b("Run the automatic sequence and add the results and photos to section 8.2, including a heating run.")
b("Measure the battery runtime with the cooler, then step 8: the full pull-down test in the closed box.")
doc.save(OUT); print("wrote", OUT)
