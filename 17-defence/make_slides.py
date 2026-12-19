"""Builds SLIDES.pptx. Run: ../15-mold-v3/.venv/bin/python -I make_slides.py"""
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

HERE = Path(__file__).resolve().parent
TH = HERE.parent / "16-thesis"
V3, OLD = TH / "v3-work/figures", TH / "figures"
INK, TEAL, GREY = C(0x1B, 0x26, 0x2C), C(0x0B, 0x5D, 0x66), C(0x5F, 0x6B, 0x73)
PALE, WHITE = C(0xEE, 0xF4, 0xF4), C(0xFF, 0xFF, 0xFF)
RED, AMBER, GREEN = C(0xB0, 0x3A, 0x1E), C(0x8A, 0x5A, 0x00), C(0x1E, 0x6B, 0x3A)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = I(13.333), I(7.5)

def box(s, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, I(x), I(y), I(w), I(h))
    b.fill.solid(); b.fill.fore_color.rgb = fill; b.line.fill.background(); b.shadow.inherit = False
    return b

def text(s, x, y, w, h, paras, size=22, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bullet=False, gap=8):
    tf = s.shapes.add_textbox(I(x), I(y), I(w), I(h)).text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = I(0.05)
    for i, t in enumerate([paras] if isinstance(paras, str) else paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.space_after = Pt(gap)
        r = p.add_run(); r.text = ("•  " if bullet else "") + t
        f = r.font; f.name = FONT; f.size = Pt(size); f.color.rgb = color; f.bold = bold

def slide(title, notes, kicker=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    n = len(prs.slides)
    box(s, 0, 0, 0.18, 7.5, TEAL)
    text(s, 0.6, 0.28, 12.2, 0.4, kicker.upper(), 14, TEAL, True)
    text(s, 0.6, 0.62, 12.2, 0.8, title, 32, INK, True)
    box(s, 0.65, 1.42, 1.2, 0.06, TEAL)
    text(s, 12.1, 7.0, 0.9, 0.35, str(n), 13, GREY, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s

def fig(s, path, x, y, w, h):
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    s.shapes.add_picture(str(path), I(x + (w - iw * k) / 2), I(y + (h - ih * k) / 2), I(iw * k), I(ih * k))

def takeaway(s, msg, y=6.25):
    box(s, 0.65, y, 12.05, 0.68, PALE)
    text(s, 0.85, y, 11.7, 0.68, msg, 18, TEAL, True, anchor=MSO_ANCHOR.MIDDLE, gap=0)

def table(s, rows, x, y, widths, rowh=0.45, size=18, colors=None):
    t = s.shapes.add_table(len(rows), len(rows[0]), I(x), I(y), I(sum(widths)), I(rowh * len(rows))).table
    for j, w in enumerate(widths): t.columns[j].width = I(w)
    for i, row in enumerate(rows):
        t.rows[i].height = I(rowh)
        for j, v in enumerate(row):
            c = t.cell(i, j); c.fill.solid()
            c.fill.fore_color.rgb = TEAL if i == 0 else (PALE if i % 2 == 0 else WHITE)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_top = c.margin_bottom = I(0.03)
            tf = c.text_frame; tf.word_wrap = True; tf.text = ""
            r = tf.paragraphs[0].add_run(); r.text = v
            f = r.font; f.name = FONT; f.size = Pt(size); f.color.rgb = WHITE if i == 0 else INK
            f.bold = i == 0
            if colors and i and (i, j) in colors: f.color.rgb = colors[(i, j)]; f.bold = True

# 1 title
s = prs.slides.add_slide(prs.slide_layouts[6])
box(s, 0, 0, 13.333, 7.5, TEAL)
text(s, 1.0, 1.1, 11.3, 0.4, "FINAL YEAR PROJECT · DEFENCE", 18, PALE, True)
text(s, 1.0, 1.8, 11.3, 2.2, "Design, control and mold-warning software for an automated Agaricus bisporus growing box", 40, WHITE, True)
box(s, 1.05, 4.35, 1.5, 0.06, WHITE)
text(s, 1.0, 4.7, 11.3, 2.0, ["Marven [TO FILL: full name, student ID]",
     "Partner, hardware and firmware: Ameer [TO FILL: full name]",
     "Supervisor: [TO FILL]", "University of Balamand"], 22, WHITE, gap=4)
s.notes_slide.notes_text_frame.text = ("Good morning. This project is a small offline box for growing button mushrooms, with mold warning on a laptop. "
  "I will be clear throughout about what was built and tested, what was only calculated or simulated, and what did not work. "
  "My partner Ameer did the hardware and firmware. AI agents did most of the software, analysis and report drafting.")

# 2
s = slide("The problem", "Mushrooms need temperature, humidity and CO2 held together. Mold destroys crops and is hard to see early. "
  "The box had to be cheap, under 400 dollars, and work offline because power and internet are unreliable in the intended setting. "
  "These climate values come from the project brief and plan, not from one published grower standard.", "Motivation and aim")
text(s, 0.65, 1.8, 7.2, 4.3, ["Button mushrooms need temperature, humidity and CO2 controlled together",
     "Green mold and cobweb cause crop losses and are hard to see early",
     "Cobweb is white on a white bed: colour alone separates it poorly",
     "Intended setting has unreliable power and internet, so it must work offline"], 24, bullet=True, gap=20)
for k, (big, small) in enumerate([("18–25 °C", "air temperature"), ("85–90 %", "relative humidity"),
                                  ("< 1000 ppm", "CO2"), ("USD 400", "budget cap, 80 L box")]):
    y = 1.75 + k * 1.1
    box(s, 8.6, y, 4.1, 0.98, PALE)
    text(s, 8.7, y + 0.02, 3.9, 0.55, big, 30, TEAL, True, PP_ALIGN.CENTER, gap=0)
    text(s, 8.7, y + 0.6, 3.9, 0.35, small, 16, GREY, align=PP_ALIGN.CENTER, gap=0)
takeaway(s, "Aim: design, build and verify the box, with advisory mold warning on a laptop")

# 3 design change
s = slide("The design changed from the brief", "The brief of 4 December asked for a different design. The current build uses two boards and a Peltier cooler and has no heater. "
  "No project file records who changed it or why, so I will not guess. The team still has to decide which design is graded.", "Requirements")
table(s, [["", "Design brief (4 Dec)", "Current build"],
  ["Boards", "One ESP32 + one Wi-Fi ESP32-CAM", "Two ESP32: sensor and camera"],
  ["Heating / cooling", "PTC heater; Peltier rejected", "Peltier cooler; no heater"],
  ["Temperature", "Targets per growth stage", "Single 18–25 °C range"],
  ["Cameras", "One wide-angle", "Two (hardware spec) or one (plan)"],
  ["Cost", "About USD 266–316", "Not costed"],
  ["Mold method", "RGB grid cells, no trained CNN", "Same for the detector; CNNs in studies only"]],
  0.65, 1.8, [2.65, 4.5, 4.9], 0.6, 19)
takeaway(s, "No record says who changed the design or why. The baseline is an open team decision.")

# 4
s = slide("System architecture", "A sensor board runs the climate loop on its own with four relays. A camera board drives two ESP32-CAMs but is switched off in this build. "
  "The laptop would run mold detection and logging. Dashed items are off, designed only or laptop-only. The system has never been run as a whole.", "Design (partner's hardware)")
fig(s, V3 / "v3_01_architecture.png", 0.5, 1.6, 8.4, 5.6)
text(s, 9.2, 1.9, 3.6, 4.8, ["Control stays on the sensor board; no laptop or network needed by design",
     "Camera board is off in the current build", "Wi-Fi: specification and mock only",
     "Never run as a whole system"], 21, bullet=True, gap=18)

# 5
s = slide("Hardware built and bench-tested", "These tests were done by my partner between 7 and 16 December. Each is a single run with no reference instrument, so they show each part responds, not that it is accurate. "
  "The fans and humidifier have not been tested as loads and the cooler has never been powered in the box.", "Partner's bench tests, 7–16 December")
table(s, [["Part", "What was seen"],
  ["DS18B20 ×2", "Found; a pair differed by about 3 °C"], ["DHT22", "Responds; not checked at 85–90 % RH"],
  ["CO2 (MH-Z14A)", "Responds; never zero-calibrated"], ["4-channel relays", "All click"],
  ["Pump", "Pulses, on a separate supply, fuse not fitted"], ["AUTO mode", "On USB; humidifier relay on at 66 % RH"],
  ["Fans, humidifier", "Never tested as loads"], ["Peltier cooler", "Never powered in the box"]],
  0.65, 1.7, [2.0, 4.1], 0.47, 16)
fig(s, OLD / "fig05-co2-test.png", 6.85, 1.7, 6.3, 4.4)
takeaway(s, "A set of tested parts, not yet a tested system", 6.35)

# 6
s = slide("Control logic: on/off with hysteresis", "Each actuator has its own rule with hysteresis and a minimum time, to avoid rapid switching. These thresholds are read from the firmware code. "
  "The figure has no measured data. No multi-hour closed-loop run exists, so none of the climate targets is shown to be met.", "Firmware (partner's), read from source")
fig(s, V3 / "v3_02_control_bands.png", 0.55, 1.65, 9.0, 4.5)
text(s, 9.8, 1.9, 3.0, 4.2, ["Cooler: on >24 °C, off ≤21 °C, 180 s minimum",
     "Humidifier: on <85 %, off ≥90 %", "Fans: on >1000 ppm or RH >95 %",
     "Pump: 5 s, at most every 10 min"], 20, bullet=True, gap=16)
takeaway(s, "Thresholds are from the code. No environmental target is yet shown to be met.")

# 7
s = slide("Cooling is the biggest design risk", "All of this is calculation, not measurement. The kit needs insulation and a cold-side fan for margin. "
  "The cold side is below the dew point at every humidity target, so it removes water while the humidifier adds it. A backup battery could run the controller but not the cooler. There is no heater for cold rooms.", "Engineering analysis (calculated, not measured)")
fig(s, OLD / "fig03-cooling-capacity.png", 0.55, 1.65, 7.7, 4.45)
text(s, 8.55, 1.8, 4.25, 4.4, ["About 15.6 A at 12 V for the cooler", "2.2–3.8 kWh per day",
     "Cold side below dew point: condensation", "12 V 7 Ah battery: about 25 min full, 12 min at 50 % depth",
     "No heater: cannot hold 18 °C in a colder room"], 21, bullet=True, gap=14)
takeaway(s, "The brief rejected Peltier for efficiency, current and condensation; these figures show why")

# 8
s = slide("Firmware review: 12 risks, fixes proposed", "The firmware could not be run from the laptop side, so it was read and modelled in Python, with 85 tests. "
  "The model shows what the code says, not what the board does. Patches apply cleanly to a copy but were never compiled or tested on hardware. The firmware belongs to my partner.", "AI-built behaviour model, laptop only")
table(s, [["Risk found", "Proposed fix"],
  ["A stray serial line switches to MANUAL with no timeout", "Explicit command + 15 min timeout"],
  ["Pump pulses after every reset", "Count boot as a pulse"],
  ["Probe out of soil: watering every 10 min without limit", "Stop after 3 pulses with no rise"],
  ["Cooler can start about 2 s after boot", "Change the initial timer"],
  ["Repeated resets keep CO2 control off", "Change warm-up handling"]], 0.65, 1.8, [7.4, 4.65], 0.62, 20)
text(s, 0.65, 5.7, 12, 0.4, "Model: 85 tests, 99.8 % line coverage. Patched model: 200 tests.", 18, GREY)
takeaway(s, "All fixes are proposals: none compiled, uploaded or tested on the board")

# 9
s = slide("Mold warning: the brief's detector (v2.2)", "The brief asked for RGB only, grid cells, growth rate as the main cue and no trained CNN. Version 2.2 follows that. "
  "It passed synthetic tests, but the same project made the images and the detector, so those only check the logic. Green appears only at sporulation, so this can only be a late warning.", "Mold detection")
fig(s, V3 / "v3_04_detector_pipeline.png", 0.5, 1.6, 7.6, 4.55)
text(s, 8.4, 1.8, 4.4, 4.3, ["RGB only, grid cells, no trained CNN", "Green rule plus white-growth rate in mm²/day",
     "Synthetic set: 18/18 green mold, 22/25 cobweb (watch level)", "Synthetic = logic check only",
     "Advisory output; a late warning at best"], 19, bullet=True, gap=12)
takeaway(s, "Passing our own synthetic images does not show it detects real mold")

# 10
s = slide("On real public photos it did not discriminate", "On held-out public photos the check flagged mold photos no more often than healthy ones. The AUC is 0.60 and its interval includes chance. "
  "The test was small, 8 mold and 11 healthy scenes, so only a very large difference could show. The labels were made by AI and no person checked them.", "v2.2 photo check, Hugging Face oyster-mushroom set")
fig(s, V3 / "v3_06_photocheck_rates.png", 0.55, 1.6, 9.0, 4.55)
text(s, 9.8, 1.9, 3.0, 4.2, ["AUC 0.60 (95 % CI 0.48–0.69)", "No-mold flagged 4/40; mold 6/74",
     "Small test: 8 mold, 11 no-mold scenes", "AI-made labels"], 21, bullet=True, gap=18)
takeaway(s, "No discrimination detected, so the rule-based detector did not pass")

# 11
s = slide("Two CNN studies: a declared departure", "After v2.2 failed, I authorised two studies using pretrained CNNs. This departs from the brief, and they are not offered as the box's detector. "
  "The supervised CNN was perfect on one controlled cabin set and failed on another. The healthy-only method passed on the first set and failed on the second. It was not blind: it was chosen after seeing the earlier results.", "Departure from requirement R6: research only")
fig(s, V3 / "v3_11_recall_false_alarm.png", 0.5, 1.6, 7.4, 4.55)
table(s, [["Test", "AUC", "Verdict"], ["CNN, same domain", "1.000", "Pass*"], ["CNN, cross-domain", "0.625", "FAIL"],
  ["Healthy-only, D-ZEN", "0.999", "Pass"], ["Healthy-only, D-MEND", "0.782", "FAIL"]],
  8.15, 1.9, [2.55, 0.95, 1.15], 0.55, 17, {(1, 2): AMBER, (2, 2): RED, (3, 2): GREEN, (4, 2): RED})
text(s, 8.15, 4.85, 4.65, 1.3, ["* point-estimate gates; treated as a shortcut warning",
     "Overall supervised verdict: NOT PASSED"], 17, GREY)
takeaway(s, "Near-perfect on one controlled set did not carry over to another")

# 12
s = slide("All mold results together", "This is the whole picture. A pass holds only for that one dataset. Nothing here comes from our chamber or camera. "
  "The top value is on a different dataset from the others, so it is not a head-to-head comparison.", "Public photos only")
fig(s, V3 / "v3_10_results_summary.png", 0.5, 1.55, 8.1, 5.65)
text(s, 8.95, 1.9, 3.85, 4.9, ["20 healthy photos sufficed on D-ZEN only", "D-MEND: recall 24/128",
     "Healthy time-lapse: 78 % of photos alarmed", "No image from our box or camera",
     "Not a validated detector"], 22, bullet=True, gap=20)

# 13
s = slide("Requirements: what is and is not shown", "I want to be direct. None of temperature, humidity or CO2 control is shown, because the loop was never closed under load. "
  "Nothing from the software work was compiled for or run on the boards.", "Status on 19 December")
reqs = [["Requirement", "Status", "Why"],
  ["Temperature, humidity, CO2", "Not shown", "No closed-loop run with loads"], ["Watering", "Partly", "Pump bench test; risks found"],
  ["Offline operation", "Not shown", "By design; not run"], ["Mold warning", "Not met", "No discrimination by the compliant detector"],
  ["Logging", "Partly", "Tool ready; synthetic logs only"], ["Wi-Fi status", "Not implemented", "Specification and mock"],
  ["Budget", "Not shown", "Current build not costed"], ["Electrical safety", "Partly", "Design measures; pump fuse not fitted"]]
cols = {(i, 1): (AMBER if r[1] == "Partly" else RED) for i, r in enumerate(reqs) if i}
table(s, reqs, 0.65, 1.7, [3.5, 2.7, 5.85], 0.46, 17, cols)
takeaway(s, "Never run on hardware: any of this software, the firmware fixes, Wi-Fi, a multi-hour run", 6.35)

# 14
s = slide("Who did what", "I will say this plainly. AI agents wrote essentially all the software and most of the analysis. [TO FILL: say your own part in your own words before the defence.] "
  "My partner built the hardware and wrote the firmware.", "Contributions and AI use")
for x, head, body in [(0.65, "AI agents (Claude Code)", ["Software: detector, model, log tool, Wi-Fi mock", "Studies, statistics, calculations", "Report drafts", "All Hugging Face image labels"]),
                      (4.72, "Partner (Ameer)", ["Hardware build and bench tests", "Schematics and thermal study", "Control firmware", "Partly AI-assisted, per file footers"]),
                      (8.79, "Me (Marven)", ["[TO FILL: what I decided, checked, changed or rejected]", "[TO FILL: any hardware work with partner]", "Recorded: public data only (18 Dec); authorised the CNN studies"])]:
    box(s, x, 1.8, 3.9, 0.7, TEAL)
    text(s, x, 1.8, 3.9, 0.7, head, 21, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, gap=0)
    box(s, x, 2.5, 3.9, 3.6, PALE)
    text(s, x + 0.15, 2.7, 3.6, 3.3, body, 19, bullet=True, gap=12)
takeaway(s, "Independent reviews were separate AI sessions, not independent people")

# 15
s = slide("Conclusion and next steps", "The engineering findings are that cooling is the main design risk, firmware faults are a likely cause of unattended failure, and synthetic tests could not show whether detection works. "
  "A live demo of the laptop software with a webcam or phone is planned for 22 December. It is not the box camera and not evidence of accuracy. If it has happened by the defence, update this slide honestly. Thank you, I am happy to take questions.", "Summary")
text(s, 0.65, 1.8, 6.0, 0.4, "What we learned", 22, TEAL, True)
text(s, 0.65, 2.35, 5.8, 3.7, ["Cooling dominates power, condensation and heating risk",
     "Cheap firmware fixes address serious unattended risks",
     "Synthetic passes did not predict real-photo performance"], 21, bullet=True, gap=18)
text(s, 7.0, 1.8, 5.8, 0.4, "Next, in order", 22, TEAL, True)
text(s, 7.0, 2.35, 5.7, 3.7, ["Test loads; multi-hour closed-loop run", "Decide the design baseline and cost it",
     "Apply and bench-check firmware fixes", "Calibrate sensors", "Box-camera images, human labels, score once"], 21, bullet=True, gap=12)
takeaway(s, "Planned (22 Dec): live laptop demo with webcam or phone. Not a validation.")

prs.save(HERE / "SLIDES.pptx")
