# Claude review of "Claude project files" (4 Dec 2026)

## What the folder is
A handover package another AI made on 4 Dec 2026 (addressed to "Hasan"). It is a reconstruction from chat, not files read off the PC or the boards.

| Item | What it is |
|---|---|
| `FYP_All_Information.md` / `.txt` (top level) | Same 198,721-byte text as the copies inside the export. One consolidated document: handover, evidence, corrections, all source code. |
| `FYP_Project_Handover.pdf` (top level) | PDF version of the handover. It is a different size from the PDF inside the export (1,123,386 vs 1,098,397 bytes), so it is probably a later render. Not compared page by page. |
| `FYP_Complete_Export.zip` | Zipped copy of `FYP_Complete_Export\` (17 MB). |
| `FYP_Export\START_HERE.md`, `PROMPT_FOR_NEXT_AI.txt`, `project_state.json` | How to continue, the current checkpoint and what is pending. |
| `FYP_Export\code\` | 14 sketches and 1 Python script, sorted into latest_checkpoint, observed, proposed and historical. |
| `FYP_Export\tables\` | Pin maps, wiring, inventory and verification status as CSV. |
| `FYP_Export\notes\`, `evidence\`, `prior_handover\` | Evidence history, the corrections list, and the original earlier handover. |
| `FYP_Export\attachments\` | 51 recovered photos and screenshots. 15 more are listed as unavailable. |

## Where the project stands
- **Working:** both ESP32-CAMs take a JPEG into RAM (byte counts logged). Camera 1 text reaches the controller on P16. The earlier handover also reports Camera 2 on P25, the DS3231 time advancing, and the combined monitor + RTC sketch (`Main_Monitor_RTC`) working.
- **Next step (not done):** flash `Camera_Command_Generic.ino` to Camera 1, then Camera 2, then flash `Main_Sequential_RTC.ino` to the camera controller. Protocol: controller sends `CAPTURE`; camera replies `CAPTURE_OK,<bytes>` / `CAPTURE_ERROR`; it prints `CAMERA_READY` / `CAMERA_ERROR` at boot.
- **Not started or unverified:** saving or viewing images (no microSD cards), all sensor readings (DHT11 x2, DS18B20 x2, soil, MH-Z14A CO2), relays/actuators, the link between the sensor and camera controllers, and the overall application, thresholds and schedule.

## What I changed
- `code\observed\Claude_Main_UART_Monitor\Claude_Main_UART_Monitor.ino`: the original has a real line break inside `'...'` where `'\n'` was meant, so it cannot compile. That is the only change.
- The same broken `'\n'` is in the two historical `Camera_Command_CAM1/CAM2` sketches. I left those alone because the handover marks them superseded.
- I made no other code changes. The latest pair (`Camera_Command_Generic` + `Main_Sequential_RTC`) has no obvious bugs. It is still a prototype: no message IDs, and the line read can run a little past the 15 s timeout.

## Conflict with the earlier Claude_ copies in Documents\Arduino
Not duplicates, but they disagree:
- `Documents\Arduino\Claude_camera1` (made earlier today) uses its own protocol: `SNAP` / `PING` commands, `CAMx READY` / `PHOTO_SAVED`. This export's latest pair uses `CAPTURE` / `CAPTURE_OK,<bytes>`. **Do not pair a camera running one with a controller running the other.**
- `Documents\Arduino\sketch_dec4a` ("full system test") looks like the same program as `Main_Monitor_RTC` here. I could not open it to confirm, because that folder is not connected to this thread.

Pick one protocol before flashing. I recommend the export's `CAPTURE` pair, because both of its sketches were written together.
