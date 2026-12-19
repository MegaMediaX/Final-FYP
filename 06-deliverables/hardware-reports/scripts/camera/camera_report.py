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


doc.add_heading("FYP Camera Board - Two-Camera Mushroom Status: Wiring, Code and Test Plan", 0)
p("Mushroom chamber project, camera part. DRAFT, updated 18 December 2026: controller v2.1 on the camera board; both cameras link, capture, colour lock "
  "(camera firmware v2, exposure 120), imaging light and white-paper calibration PASSED on the bench. Schedule test, mounting in the box and final in-box calibration PENDING.", italic=True)

h("1. Purpose")
p("Two ESP32-CAM cameras look into the 80 L clear box from opposite end walls. On a schedule set by the team, the camera board asks each camera for a "
  "photo (CAPTURE protocol) and sends both JPEGs to the laptop over USB. The laptop judges the mushroom status from colour: healthy white caps, "
  "browning, yellowing (early bacterial blotch), and green or blue mold. Two opposite views cover the whole bed and see the caps from both sides.")

h("2. Design change")
table(["Item", "Before (plan.md, 4 Dec brief)", "Now (17 Dec)"], [
    ["Cameras", "One ESP32-CAM on the lid, looking down", "Two ESP32-CAM on the two short end walls, facing each other"],
    ["Trigger", "Laptop sends 'c'", "Camera board schedule on the DS3231, interval set by INT <min>, kept in flash"],
    ["Analysis", "Mold detection, RGB grid cells", "Status classes from colour per grid cell, pair status, CSV log"],
    ["Protocol", "CAPTURE / CAPTURE_OK,<bytes>", "Unchanged (settled 17 Dec)"],
], [3.0, 6.5, 7.5])

h("3. Components and supply")
table(["Ref", "Component", "Role", "Supply"], [
    ["U1", "NodeMCU-32S, camera board", "Schedule, camera link, USB to laptop", "5 V from USB during tests, 3.3 V logic"],
    ["U2, U3", "AI-Thinker ESP32-CAM (OV2640), CAM1 and CAM2", "Photo on CAPTURE, VGA JPEG", "5 V, about 0.2 A, peaks about 0.3 A at capture"],
    ["U4", "DS3231 RTC module with CR2032", "Clock for the schedule and file names", "3.3 V from U1"],
    ["PSU1", "12 V to 5 V buck converter, shared (changed 17 Dec, was the S-100-5)", "Camera 5 V", "12 V bus, 3 A input fuse"],
    ["F1, F2", "1 A fuse, one per camera 5 V wire", "Protects the thin camera wires", "To be fitted"],
    ["C1-C4", "470 uF 10 V electrolytic + 100 nF ceramic at each camera", "Stops brown-out resets at capture", "To be fitted"],
], [1.4, 6.0, 5.0, 4.6])
p("Supply check: the cameras take about 0.2 A each, with peaks near 0.3 A at capture, so about 0.7 A for both. They now share the buck with the relay coils "
  "(about 0.45 A with six on), the humidifier and the CO2 sensor (the pump moved to 12 V on 18 Dec). The buck's rated output current must be read from its label and must cover "
  "the sum with margin. The humidifier switching can dip the 5 V rail, so each camera gets a 470 uF + 100 nF capacitor at its 5V pin, "
  "and its own 1 A fuse. The camera ESP32 stays on laptop USB: its VIN is not connected to the buck, and the buck GND is joined to its GND. Both sides of each link are 3.3 V logic, so no level shifter is needed. "
  "Keep USB and VIN apart on U1. The flash LED (GPIO4) is not used, as it would reflect off the wall.")

h("4. How it works")
p("Camera module: each AI-Thinker ESP32-CAM is an ESP32 with 4 MB of PSRAM and an OV2640 2-megapixel CMOS image sensor. The lens focuses the "
  "scene onto the pixel array; a red, green and blue filter over the pixels (Bayer pattern) gives the colour. The OV2640 has its own JPEG "
  "encoder, so the ESP32-CAM receives a compressed VGA (640 x 480) photo of about 10-20 kB and keeps it in PSRAM.")
p("Capture protocol: the camera board (NodeMCU-32S) talks to Camera 1 on Serial2 (GPIO16/17) and to Camera 2 on Serial1 (GPIO25/26). It sends "
  "CAPTURE; the camera takes a photo and answers CAPTURE_OK,<length> followed by the JPEG bytes (or CAPTURE_FAIL). PING gets PONG CAM1 or PONG "
  "CAM2, a quick link check. The board checks that the JPEG starts with FF D8 and ends with FF D9, retries once on an error, and passes the "
  "photo to the laptop over USB.")
p("Colour lock: by default the camera changes its white balance (AWB), exposure (AEC) and gain (AGC) for every scene, so the same white cap could "
  "look different in two photos. Camera firmware v2 lets these settle for a few frames, then fixes them (exposure value 120). Every photo is then "
  "taken with the same settings, so a colour change in the photo means a colour change on the mushroom.")
p("Light and clock: two 12 V LED strips on relay CH7 (GPIO27) switch on 2 s before each capture, so the light is the same day and night. The "
  "DS3231 real-time clock (I2C on GPIO21/22, with a coin cell) keeps the time when the power is off and sets the schedule and the photo file names.")
p("Status analysis on the laptop: mushroom_status.py corrects each photo with the white-card gains, converts each pixel to hue, saturation and "
  "brightness (HSV) and to CIE L* (whiteness), divides the photo into a 16 x 12 grid and labels each cell (section 8). The worst label of the two "
  "photos gives the pair status: OK, HARVEST_SOON, WARN_BROWNING, WARN_YELLOWING or ALERT_MOLD.")
h("5. Wiring (pins unchanged from the 7 Dec board test)")
table(["From", "To", "Function"], [
    ["CAM1 U0T (IO1)", "U1 GPIO16 (Serial2 RX)", "Camera 1 data to board"],
    ["U1 GPIO17 (Serial2 TX)", "CAM1 U0R (IO3)", "Commands to Camera 1"],
    ["CAM2 U0T (IO1)", "U1 GPIO25 (Serial1 RX)", "Camera 2 data to board"],
    ["U1 GPIO26 (Serial1 TX)", "CAM2 U0R (IO3)", "Commands to Camera 2"],
    ["U4 SDA / SCL", "U1 GPIO21 / GPIO22", "I2C clock"],
    ["Buck +5 V via F1 / F2", "CAM1 5V / CAM2 5V", "Camera supply"],
    ["Buck GND", "Both camera GND, DS3231 GND and U1 GND", "Common ground (needed for the links)"],
    ["U1 GPIO27", "Relay board IN7 (CH7, trigger HIGH); relay board GND common with U1 GND", "Imaging light switch"],
    ["12 V+ via F3 (1 A) -> COM7, NO7", "LED strips + (about 22 ohm each), strips - to 12 V GND", "Two LED strips in parallel"],
], [5.0, 5.5, 6.5])
p("Link wires run to opposite ends of the box: use twisted pairs with a ground, 1.5 m at most. IO0 is left open; it goes to GND only for flashing.")
doc.add_picture(D + "/camera schematic wiring diagram.png", width=Cm(17))
p("Figure 1. Camera schematic wiring diagram, Rev C (camera schematic wiring diagram.png / .pdf).", italic=True)

h("6. Mounting")
b("Camera 1 and Camera 2 on opposite walls, facing each other, outside the chamber air, in light-tight housings. Walls: the two short end walls (465 mm), 680 mm apart, so each camera covers the far half of the bed; if the water bay is kept at one end, the two long walls instead.")
b("Keep each camera clear of the two fan openings (thermal study, opposite side walls).")
b("Lens a few centimetres above the casing surface, tilted down so the caps are in frame; check the field of view against the bed (the brief recommends a 120 degree wide-angle lens).")
b("Matte black foam ring between the lens and the wall to stop reflections; lens hole through the 5 cm XPS at each camera.")
b("A small white card fixed inside the box in each camera's view, used by the script to correct the colour cast.")
b("Side-wall fogging: at 85-90 % RH the wall can fog where it is cooler than the air. Test both positions before printing the housings.")
placeholder("Figure 2. Cameras mounted on the end walls (camera mounting picture.jpg).")

h("7. Code")
table(["File", "Version", "Notes"], [
    ["camerascode_controller.ino", "v2.1, 17 Dec", "Schedule on DS3231 (falls back to board timer), INT/AUTO/TIME/CAP1/CAP2/PING commands, JPEG start/end check, one retry"],
    ["camerascode_camera.ino", "v2, 17 Dec", "CAPTURE -> CAPTURE_OK,<len> + JPEG (unchanged). Colour lock: AWB, AEC and AGC off after warm-up, fixed preset and exposure (design brief). Needs reflash"],
    ["save_photos.py", "v2, 17 Dec", "Saves pairs by date, sets interval and clock, --analyse runs the status check"],
    ["mushroom_status.py / .json", "v1, 17 Dec", "Pixel colour classes, 16 x 12 grid labels, white-card gains (--white-cal), pair status, CSV log, annotated photo"],
], [4.6, 2.2, 10.2])

h("7.1 Serial Monitor output", 2)
p("Camera board, 115200 baud. Typical lines (format from the controller code; byte counts from the 17-18 December tests):")
p("FYP CAMERA CONTROLLER v2 READY\nCAM1 link OK: PONG CAM1\nCAPTURE START 2026-12-17 18:40:02\nCAM1 says: CAPTURE_OK,18983\n"
  "IMG CAM1 18983 2026-12-17 18:40:02\nDONE CAM1\nCAPTURE END ok1=1 ok2=1\nSTATUS rtc=OK time=... interval_min=2 auto=OFF", italic=True)
b("READY / link OK: the board started and the camera answered PING. ERROR CAMx no PONG means a wiring, GND, IO0 or power fault on that camera.")
b("IMG CAMx <bytes>: a complete JPEG was received and checked; the laptop script saves it. ERROR ... corrupt JPEG or stalled means the transfer broke.")
b("CAPTURE END ok1 / ok2: 1 = that camera's photo was saved. STATUS shows the clock, the interval (INT) and whether the schedule (AUTO) is on.")
b("Laptop (save_photos.py --analyse) prints one line per pair, for example: CAM1 HEALTHY, CAM2 HEALTHY, pair status OK, with the action for that status.")
h("8. Colour classes (starting thresholds, to calibrate)")
table(["Cell label", "Rule (HSV)", "Meaning"], [
    ["HEALTHY", "S <= 0.22, V >= 0.60", "White / cream caps"],
    ["BROWNING", "H 0-40 deg, S >= 0.22, V >= 0.30; >= 30 % of mushroom pixels, or L* < 69", "Bruising, ageing, late blotch, bubble: remove"],
    ["YELLOWING", "H 40-70 deg, S >= 0.25, V >= 0.50; >= 20 % of mushroom pixels", "Early bacterial blotch, yellow mold"],
    ["MOLD_GREEN", "H 70-165 deg, S >= 0.30, V >= 0.45; >= 8 % of cell", "Trichoderma green mold"],
    ["MOLD_BLUE", "H 165-250 deg, S >= 0.30, V >= 0.45; >= 8 % of cell", "Penicillium blue-green mold"],
    ["MOLD_PINK", "H 330-15 deg, S 0.12-0.40, V >= 0.55; >= 8 % of cell", "Cobweb (Cladobotryum), older colonies"],
    ["OFF_WHITE", "Mushroom cell whiteness L* < 80", "Below wholesale whiteness: harvest now"],
    ["CASING", "V <= 0.25 or dark brown, no mushroom pixels", "Ignored"],
], [3.0, 8.0, 6.0])
p("Cell whiteness: the CIE L* of each mushroom cell (75th percentile of its mushroom pixels, after the white-card correction). "
  "Photo status, worst first: ALERT_MOLD, WARN_YELLOWING, WARN_BROWNING (browning cells >= 25 % of mushroom cells), HARVEST_SOON (off-white cells >= 25 %), NO_MUSHROOMS, OK. "
  "Pair status is the worse of the two photos. Limit: white molds and mycelium look like healthy caps and cannot be told apart by colour.")
p("Bench check of the script on synthetic images (17 Dec): white caps on dark casing gave OK (15 of 48 cells mushroom); a brown spot and a green "
  "patch gave 1 BROWNING and 2 MOLD_GREEN cells and ALERT_MOLD; casing only gave NO_MUSHROOMS. Real photos are still needed.")

h("9. When a mushroom should be removed: colour evidence")
p("Research summary (17 Dec 2026). The table links each colour the cameras can see to its likely cause and to the action in the literature. "
  "The script prints the matching action with every pair status.")
table(["Colour seen", "Likely cause", "Action", "Source"], [
    ["White, smooth, rounded cap, veil closed", "Healthy, at or before harvest maturity", "Leave; harvest while the veil is intact", "[4]"],
    ["Off-white / dull white (L* < 80)", "Ageing, past best whiteness", "Harvest now: below wholesale grade", "[5]"],
    ["Brown cap (L* < 69) or brown spots", "Ageing, bruising, late blotch, wet or dry bubble", "Pick and discard: below consumer grade", "[1][3][5]"],
    ["Pale yellow spots turning golden yellow or chocolate brown, at cap edges and where caps touch", "Bacterial blotch (Pseudomonas tolaasii)", "Pick and discard affected caps; keep caps dry (wet > 4-6 h starts it)", "[1]"],
    ["Grey-brown spots, warts or deformed 'bubble' caps", "Dry bubble (Lecanicillium fungicola)", "Do not pull; cover 5 cm beyond the patch with damp paper and salt", "[2][3]"],
    ["Soft rotten tissue with amber droplets, casing turning brown", "Wet bubble (Mycogone perniciosa)", "Remove with a glove or bag, then cover the patch", "[3]"],
    ["Dark green patches on casing, grey then white edge then green", "Green mould (Trichoderma aggressivum)", "Do not pick by hand; cover the patch; check spawn and hygiene", "[2]"],
    ["White cottony growth, pink-red tinge later, brown irregular spots on caps", "Cobweb (Cladobotryum)", "Cover gently with damp paper and salt; fans off while treating", "[2][3]"],
    ["Visible open gills (pink to dark brown under the cap)", "Veil opened, over-mature", "Harvest at once; lower grade", "[4]"],
], [4.2, 3.8, 5.0, 1.6])
p("What the cameras can and cannot do: yellow, brown, green, blue and pink are separable by colour and are implemented. White cobweb mycelium and the "
  "start of dry bubble look like healthy white tissue and cannot be told apart by colour; they still need a visual check. The L* limits come from a "
  "colorimeter study, so the camera L* must be checked against the white card and a few caps before the limits are trusted. Open gills seen from the "
  "side (dark band under a white cap) are listed for the manual check; they are not detected automatically yet.")
p("Sources:", italic=True)
for s_ in ["[1] Penn State Extension, Bacterial blotch disease. https://extension.psu.edu/bacterial-blotch-disease",
           "[2] Penn State Extension, Basic IPM practices for organic mushroom farms: fungal diseases of mushrooms. https://extension.psu.edu/basic-ipm-practices-for-organic-mushroom-farms-fungal-diseases-of-mushrooms",
           "[3] Teagasc, Fungal diseases of mushrooms and their control (2015). https://teagasc.ie/wp-content/uploads/media/website/publications/2015/Fungal-diseases-of-mushrooms-and-their-control.pdf",
           "[4] UC Davis Postharvest Center, Mushroom: recommendations for maintaining postharvest quality. https://postharvest.ucdavis.edu/node/8106",
           "[5] University College Dublin repository, mushroom whiteness study: Hunter L < 80 unacceptable for wholesale, < 69 for consumers; > 93 excellent. https://researchrepository.ucd.ie/handle/10197/6913"]:
    b(s_)

h("10. Test plan (one step at a time)")
table(["#", "Test", "Pass", "Result"], [
    ["T1", "Camera 1 alone on the board: PING1, then CAP1", "PONG CAM1; JPEG saved, starts FF D8, sharp, no green tint", "17 Dec: link PASS, PONG CAM1; 11,055 B JPEG complete. Photo dark with green tint (old camera firmware)"],
    ["T2", "Camera 2 alone: PING2, CAP2", "Same as T1 for CAM2", "17 Dec: link PASS, PONG CAM2; 9,348 B JPEG complete. Green tint, slightly blurry"],
    ["T1b", "Camera 1 reflashed with camera fw v2 (colour lock); CAP1 without and with the light", "Natural colours, no green tint", "17 Dec: PASS. 18,983 B (no light) and 18,106 B (light) JPEGs, natural colours, sharper"],
    ["T1c", "Imaging light on relay CH7: boot, LIGHT ON / LIGHT OFF, light during CAP1", "Off at boot, on/off on command, on about 2 s during capture", "17 Dec: PASS (confirmed by the team)"],
    ["T2b", "Camera 2 reflashed with camera fw v2; PING2 and CAP2 with the light", "PONG CAM2, natural colours", "17 Dec: PASS after adding the missing Camera 2 GND to NodeMCU GND. 13,463 B and 11,537 B JPEGs, natural colours. Orientation varied because the camera was hand-held; set ROTATE in save_photos.py once mounted"],
    ["T1d", "White paper under the light, exposure 300 (CAM1)", "Paper white, not clipped", "18 Dec: FAIL, paper clipped (pure white) even with one LED strip"],
    ["T1e", "CAM1 reflashed with exposure 120; white calibration (--white-cal)", "Paper 0 % clipped, gains saved", "18 Dec: PASS, 0 % clipped, gains R 1.655, G 1.597, B 1.361; paper reads HEALTHY"],
    ["T2c", "CAM2 reflashed with exposure 120; white calibration", "Paper reads HEALTHY", "18 Dec: PASS, gains R 2.84, G 2.15, B 1.949 (one LED strip unplugged, weak light); paper reads HEALTHY"],
    ["T3", "Both, TIME set, INT 2 for three cycles", "Three pairs on the 2 min boundaries, no ERROR lines", TBD],
    ["T4", "Interval kept after reset (INT 5, press EN)", "STATUS shows interval_min=5", TBD],
    ["T5", "Wall fogging at 85-90 % RH, both positions", "Clear view after 1 h closed", TBD],
    ["T6", "Calibration with white card and real caps", "Healthy caps labelled HEALTHY, casing ignored", TBD],
], [0.9, 6.2, 6.5, 3.4])

h("11. Trials and troubleshooting")
table(["#", "Problem", "Cause", "Fix"], [
    ["1", "First photos very dark with a green tint", "Old camera firmware: auto white balance and exposure not locked", "Camera firmware v2 (colour lock); green tint gone"],
    ["2", "Camera would not flash", "ESP32-CAM needs boot mode", "IO0 to GND, press RESET, upload, then remove IO0 from GND"],
    ["3", "CAM2 no PONG after reflash", "Camera 2 GND not joined to the board GND", "Added the GND wire; serial link needs a common ground"],
    ["4", "CAM1 no reply in the white-object test", "Loose link wire", "Rewired; PONG CAM1 again"],
    ["5", "False ALERT_MOLD / MOLD_BLUE on a white object (CAM2)", "Cyan / blue colour cast under weak light", "green / blue saturation limit raised to 0.30; white-card gains per camera"],
    ["6", "Shadows labelled as mold", "Dark pixels have random hue", "Mold needs brightness V >= 0.45 (mold_v_min)"],
    ["7", "White paper clipped (pure white)", "Exposure 300 too high under the LEDs", "Exposure 120 in both cameras"],
    ["8", "No PONG after power-up", "12 V supply left off, so the cameras had no 5 V", "Switch the supply on before testing"],
], [0.7, 4.6, 5.4, 6.3])
h("12. Open items")
b("Read the buck converter's rated output current from its label and confirm it covers the whole 5 V load.")
b("Imaging light: two 12 V LED strips switched by CH7 of the 8-channel relay board, IN7 on camera-board GPIO27 (no MOSFET available), on for 2 s before and during each capture. Code v2.1: LIGHT ON / LIGHT OFF test commands; LIGHT_ACTIVE_LOW 0 (board trigger jumpers on HIGH). Bench test pending. Box to be blacked out outside with matte material (design brief).")
b("Cameras now run from the buck, so they also stay on during battery backup.")
b("Compile and upload only after the team approves, with the camera board confirmed on the port.")
doc.save(OUT); print("wrote", OUT)
