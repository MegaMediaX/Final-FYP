# Mold detection: requirements and constraints (extracted from project docs)

Prepared 16 Dec 2026. Read-only extraction; no project file was run or modified.
Source keys (all under `/home/marven/Documents/Final-FYP/00-inbox-raw/extracted/Fyp-balamand/` unless noted):
- **BRIEF** = `Ameer_Design_Brief_2026-12-04.md`
- **PLAN** = `plan.md` (same text as `00-inbox-raw/plan.md`)
- **SW** = `software.md`; **HW** = `hardware.md`; **STATUS** = `status.md`; **HANDOFF** = `handoff.md`
- **REVIEW** = `Claude_REVIEW.md`; **DREVIEW** = `Claude_Design_Review.md`; **REBUILD** = `00_Summary_and_Rebuild_Plan.md`
- **CAMREADME** = `camerascode/README.md`; **DATASHEET** = `camerascode/docs/camerascode_datasheet.docx`
- **CAMINO** = `camerascode/camerascode_camera/camerascode_camera.ino`; **CTRLINO** = `camerascode/camerascode_controller/camerascode_controller.ino`
- **LIVE** = `camerascode/live_view.py`; **SAVE** = `camerascode/save_photos.py`
- **WTREADME** = `Claude_Wiring_Test/README.md`; **PINS** = `FYP_Components_and_Connection_Pins_as_received.txt`
- **RF2/RF3** = `/home/marven/Documents/Final-FYP/05-research-findings/02-documents-analysis.md` and `03-code-analysis.md`

## 1. What mold detection must do

| # | Requirement | Source |
|---|---|---|
| 1.1 | Mold detection is **required** (graded course project). | BRIEF "Constraints" |
| 1.2 | Method: camera image **divided into grid cells, each cell subdivided into sub-cells**, with **RGB colour comparison**. | BRIEF "Constraints", "Open items" 8 |
| 1.3 | **Grayscale is banned; RGB only.** Not a trained CNN. | BRIEF "Constraints"; REBUILD (RGB grid cells, no grayscale, no CNN) |
| 1.4 | Runs on the **laptop** (server), not on the ESP32s. Laptop does grid RGB comparison, growth-rate-per-cell over time, baseline reset at casing, logging. | BRIEF "Architecture"; SW "Still to do"; PLAN "Settled design" |
| 1.5 | **Primary method = growth rate per grid cell over time.** Reason: white cobweb vs white mycelium cannot be separated by colour alone. | BRIEF "Corrections" |
| 1.6 | **Baseline reset at casing**: surface changes from brown compost to pale peat, so the reference must be re-taken. | BRIEF "Corrections"; REBUILD (laptop mold check) |
| 1.7 | **Logging** is required (what is logged is not specified; see section 5). | SW "Still to do"; PLAN "Remaining work" 3 |
| 1.8 | Inputs: JPEG photos from the camera(s) over the laptop link; baseline image(s); casing date/event. Outputs named in docs: per-cell flags and growth rate, a log. | BRIEF; SW (inputs/outputs implied, not specified) |
| 1.9 | Disease response (design doc phase 6) is **reversed** in the old doc: for cobweb (Cladobotryum), more airflow spreads it, so the correct response is **less airflow**. | BRIEF "Corrections" |
| 1.10 | Design principle: every sensor must drive an actuator. For mold, no actuator link is defined (see section 5). | BRIEF "Components" (SENSING) |
| 1.11 | Status of the algorithm: **NOT YET DESIGNED**. Listed as first priority: cell size, subdivision, flag thresholds, temporal growth-rate comparison, laptop software. | BRIEF "Open items" 8; PLAN "Remaining work" 3; SW "Still to do"; RF2, RF3 (no detection code exists) |
| 1.12 | Offline: no internet; must work in urban Lebanon with unreliable power. Laptop power cost (~15-30 W) and survival through power cuts are open. | BRIEF "Constraints", "Open items" 5 |
| 1.13 | "No real-time response needed. Slow reactions are fine." | BRIEF "Constraints" |
| 1.14 | Failure isolation: the ESP32 sensor/control board runs without the laptop. If vision fails, imaging is lost but the crop is not. | BRIEF "Architecture" |
| 1.15 | Alert path: **not defined anywhere**. Related: "Status output if laptop dies (OLED or ESP32-hosted page)" is an open item; Wi-Fi reporting to the farmer is Step 7 of the plan. | BRIEF "Open items" 6; PLAN Step 7 |

## 2. Camera facts

### 2.1 What is built and tested (7 Dec 2026)
| Fact | Detail | Source |
|---|---|---|
| Model | AI-Thinker ESP32-CAM with **OV2640** (2 MP), 4 MB PSRAM. Two boards exist (CAM1, CAM2). | DATASHEET sec. 2 |
| Resolution / format | Firmware: **JPEG**, `FRAMESIZE_VGA` (640x480) if PSRAM found, else QVGA; `jpeg_quality = 12`; `fb_count = 1`. | CAMINO lines 57-60; DATASHEET sec. 2, 8 |
| Photo size seen | CAM1 about 11 KB, CAM2 about 8 KB per frame. | DATASHEET sec. 8 |
| Lens | Standard OV2640 lens (the docs do not state a field of view for the built units). A ~54 deg camera at ~130 mm above the casing covers only ~130 mm of the 680 mm bed; the brief requires a **wide-angle (120 deg+) variant**, not yet sourced. | BRIEF "Architecture", "Open items" 4 |
| First-frame green tint | First photo after power-up has a **strong green tint** before auto white balance settles. Current firmware discards 2 frames per capture and 10 at boot to fix this. The README says the cameras still run the earlier firmware. | CAMINO lines 65-91; CAMREADME note; DATASHEET sec. 8 |
| Test results | Both cameras: PSRAM, init, 640x480 JPEG capture PASS 3/3. DS3231 PASS. Link tests PASS. Photo pair via save_photos.py PASS. Live view PASS (refresh every 5-7 s). | DATASHEET sec. 8 |
| Not run on hardware | The `Claude_Wiring_Test` sketches were compiled only, never run. The camera firmware and laptop scripts are marked "untested with the current camera firmware"; controller-triggered capture is pending. | WTREADME "Status"; SW "Code files" |

### 2.2 What the brief requires but the firmware does not do
| Requirement | Source | Evidence of gap |
|---|---|---|
| **Auto white balance and auto exposure must be disabled** in the sensor registers (they would normalise away the colour changes being detected). | BRIEF "Architecture" | CAMINO contains no `set_*` sensor calls (grep for `get_sensor`/`set_` returns nothing). Its comment even relies on AWB settling. **Conflict.** |
| Clean 5 V supply with a **470 uF capacitor** beside the camera; USB programmer base. | BRIEF "Architecture" | Built test used the S-100-5 PSU (5 V, 20 A) feeding both cameras. Capacitor not mentioned in DATASHEET. |
| Transport = **local WiFi upload of JPEGs to the laptop**, no internet. | BRIEF "Architecture"; REBUILD | Built system uses **wired UART** (cameras to NodeMCU to USB serial to laptop). PINS: "Wi-Fi is not used in this plan." |

### 2.3 Mounting, lid and lighting (design intent)
| Point | Detail | Source |
|---|---|---|
| Mount | **Outside the chamber, looking down through the clear lid** (board not rated for 90-95 % RH). One ESP32-CAM in a **light-tight 3D-printed box on top of the lid**. | BRIEF; PLAN "Settled design"; REBUILD |
| Chamber | Dunya 80 L clear polypropylene box, 680 x 465 x 360 mm. | BRIEF "Project" |
| Fogging risk | Lid condensation fogging is a risk to **test first**. The lid fog test is **not done**. The camera box warms a patch of the lid, which may help, but test first. | BRIEF "Architecture"; PLAN "Remaining work" 6; STATUS issue 5; DREVIEW sec. 3 |
| Foam over lid | 10 mm foam blocks the view. Cut a **lens-sized hole** in the foam and blackout; check how clear the PP lid is; fit a small **acrylic window** if hazy. Hole check "before printing the final camera box". | DREVIEW (flaw 5, sec. 3); PLAN "Design flaws", "Remaining work" 6; RF2 |
| Camera box | Press the lens to the lid with a **matte black ring** sealed to the lid (blocks LED reflections off the lid underside and room-light leaks). Light-tight, no plain vents. PETG if near the heater, PLA otherwise. | DREVIEW sec. 3 |
| Lighting | **3 x LED strip 12 V IP44, 60 cm** (EKT_382700) + **diffuser sheet**, "imaging light only" (Agaricus needs no light). Diffuser is essential: bare 3014 chips make specular hot spots that read as false-positive cells. Not yet bought. | BRIEF "Components" (ACTUATION); DREVIEW; BRIEF open items |
| Ambient light | Black out the clear box from OUTSIDE with a **matte** material so ambient light does not shift every colour value. | BRIEF "Components" |
| LED power | LEDs are to be cut on battery power (mains-loss rule). | DREVIEW (power flaw) |

### 2.4 Capture protocol and path to the laptop (as built)
1. Laptop script opens the serial port (115200 baud, e.g. COM5), waits 2 s (board resets), and writes the single byte `c`. (LIVE, SAVE; DATASHEET sec. 1)
2. Controller (NodeMCU-32S, `CTRLINO`) sends `CAPTURE` to Camera 1 over UART (P16/P17), then Camera 2 (P25/P26). Each camera replies `CAPTURE_OK,<len>` followed by raw JPEG bytes. (DATASHEET sec. 1, 7)
3. Controller streams to the laptop: `IMG <CAMn> <len>\n` then the JPEG bytes, ending with `CAPTURE END`. (CTRLINO header; LIVE; SAVE)
4. `save_photos.py`: `--interval` seconds (default 60; README example 600), `--out` folder (default `photos`), `--once`. Saves `photos/CAM1_<YYYYMMDD_HHMMSS>.jpg` and `CAM2_...jpg` named from the **laptop clock**. (SAVE; CAMREADME)
5. `live_view.py`: re-requests photos in a loop, overwrites `photos/latest_CAM1.jpg` / `latest_CAM2.jpg` atomically, optional `--save-every N` timestamped copies; viewed in `live_view.html`. New pair every ~2-3 s per the script, 5-7 s measured. It is a slow live view, not video. (LIVE; DATASHEET sec. 8)
6. Images path: camera -> controller UART -> laptop USB serial -> `photos/` folder on the laptop (relative to wherever the script is run) -> (not built) mold detection.
7. DS3231 RTC sits on the camera controller (P21/P22) but the photo programs do **not** use it; the laptop clock names files. (DATASHEET sec. 1)
8. Camera board was **OFF in the current build**; camera work is deferred until controller-triggered capture and laptop mold detection are done. (STATUS, HANDOFF)
9. Archived earlier version (do not use): `archive_superseded/Claude_Capture_Test/` with its own `save_photos.py`, `live_view.py`, and four sample JPEGs dated 7 Dec 2026 (CAM1/CAM2). (HANDOFF)

### 2.5 Protocol conflict (blocks any camera integration)
Three incompatible command sets exist: `CAPTURE` / `CAPTURE_OK,<bytes>` (4 Dec export, and the DATASHEET description), `PING` / `PONG` (7 Dec wiring tests, and the PING handler in CAMINO), and `SNAP` / `PHOTO_SAVED` (an earlier local sketch). Do not pair mismatched versions. (STATUS open issue 1; HANDOFF; REVIEW)

## 3. Mold types and appearances the docs mention

| Item | What the docs say | Source |
|---|---|---|
| **Trichoderma (green mold)** | Appears as **green** on brown compost; "the easiest detection case", which pre-colonised compost **removes** (compost is already colonised). Nutrients would feed Trichoderma, hence a non-nutritive casing. | BRIEF "Corrections", "Rejected" (dosing) |
| **Cobweb (Cladobotryum)** | **White**, hard to tell from white mycelium by colour alone, hence growth-rate-per-cell. More airflow spreads it; response is less airflow. | BRIEF "Corrections" |
| **Bacterial blotch** | Caused by RH above 95 % with condensation (a humidity risk, not a camera class). | BRIEF "Growth targets" |
| Surface colours | Brown compost at start; pale peat after casing (baseline reset). White mycelium is the normal growth. | BRIEF "Corrections" |
| Other | No other mold species, no reference colour values, and no sample mold images are in the docs. The only images are four test JPEGs from 7 Dec (in `archive_superseded`). Not inspected as mold evidence here. | docs searched; HANDOFF |

## 4. Environmental context that affects imaging

- Stages: case run d0-7 at 24-25 C, RH 90-95 %, CO2 high, fans off; pinning d7-10 at 16-18 C; fruiting d10-17. One cycle ~17 days. After pins form (~d10) water the casing, never the pins. (BRIEF "Growth targets")
- Current settled range is 18-25 C, RH 85-90 %, CO2 below 1000 ppm (the plan relaxed the stage targets). (PLAN "Settled design")
- Humidity above ~80 % fogs sensors; mist and condensation threaten the camera view. (PLAN "Risks")
- Colour comparison validity depends on fixed white balance, fixed exposure, fixed lighting and a blacked-out box. (BRIEF)

## 5. Gaps and ambiguities for Marven / Ameer to decide

1. **Architecture/transport.** Brief: one ESP32 + one ESP32-CAM that uploads over local WiFi. Built: two NodeMCU boards, two ESP32-CAMs on wired UART, WiFi unused. The plan says "one ESP32-CAM in a light-tight box" but the hardware build has two cameras. Decide: one or two cameras; WiFi or USB-serial. (BRIEF; PLAN; HW; PINS; REBUILD; REVIEW "architecture choice pending")
2. **Camera command protocol** (CAPTURE vs PING vs SNAP). Pick one and flash both ends to match. (STATUS issue 1)
3. **Fixed white balance / exposure** are required by the brief but not implemented; and the firmware depends on AWB settling. Need to decide the fixed values and the warm-up rule.
4. **Wide-angle lens** (120 deg+): which module, from whom, and resulting framing/height. The current OV2640 is standard FOV. Also the **resolution**: 640x480 may be too coarse for sub-cells; decide target resolution/quality (SVGA/UXGA are possible but untested).
5. **Lid fog test, lid clarity and foam lens hole**: not done. Needs the real lid and an acrylic window decision.
6. **Lighting**: LED strips and diffuser not purchased or tested; decide on-time (LEDs on only during capture?), and whether LEDs are controlled by the sensor board relay.
7. **Capture cadence**: undefined. Scripts default to 60 s; README uses 600 s; sensors sample once per minute. Mold growth is slow, so choose (e.g. every 1-6 h) and whether the laptop or the RTC schedules it.
8. **Grid parameters**: cell size, subdivision count, colour space comparison metric (per-channel R,G,B distance vs ratios), flag thresholds, growth-rate window and what counts as "growth", handling of the mist/condensation, edge-of-box cells, and wall/partition region exclusion (the reservoir partition takes ~10.6 % of the bed).
9. **Baseline**: when and how is it reset at casing (manual button, `override` button, or day counter), and whether baselines are stored per cell.
10. **Logging format and location**: CSV/JSON? fields (timestamp, cell id, RGB, delta, flag)? are images retained, and how many (storage over a 17-day cycle)?
11. **Alert path**: how a flagged mold event reaches the farmer (laptop popup, status page, OLED, SMS?). Offline and laptop-off cases are unresolved. (BRIEF open item 6)
12. **Actuator response**: for cobweb the brief says reduce airflow; whether the system should act automatically (needs a laptop-to-sensor-board link, which does not exist) or only alert. (BRIEF; PLAN "no link")
13. **Laptop dependency**: laptop power cost and survival during a cut (battery or its own hotspot), or state it as external infrastructure. (BRIEF open item 5)
14. **No sample mold images or ground truth**: how will detection be validated in the demo (staged mold sample, printed colour patches, a recorded time-lapse)? The pre-colonised compost makes real contamination uncertain within the project deadline.
15. **Project deadline** was never given and affects what is demonstrable. (BRIEF open item 1)
16. **Timestamps**: use the laptop clock or the DS3231 for filenames/logs; the RTC is not wired into the photo path. Also the DS3231 is on the camera board in the build but the review recommends moving it to the controller.
17. **Safety/hardware**: capture is currently manual-trigger (`c`); no scheduling on the controller side. (RF3)
18. **Stale docs**: the brief says sensors/cameras per the 4 Dec design (DHT22 x2, one camera); older pin record says DHT11 x2 and two cameras. Reconcile before documenting mold detection in the final report. (PINS; WTREADME; RF2)
