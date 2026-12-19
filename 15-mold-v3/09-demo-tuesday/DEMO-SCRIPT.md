# Demo script, Tuesday 2026-12-22 (about 5 minutes)

## Who does what, by when
| by | who | what |
|---|---|---|
| Sat 19 | Marven | Choose the camera: USB webcam (best), laptop webcam, or phone on a tripod. Tell Ameer. |
| Sun 20 | Ameer | Fixed mount, lamp, matte background (CAMERA-LOCK-CHECKLIST). Get healthy-looking mushrooms or another stand-in object, plus a harmless "change" item (a small green or white cotton tuft or sticker). No real mold cultures. |
| Sun 20 | Marven + Ameer | Full rehearsal: capture 60 photos over 10+ minutes, build, run live, 5 quiet minutes, then the change. Note how often it false-alarms. |
| Sun 20 | Marven | Create the API key file (INDEX.md, "Second opinion"), check the account has credit, and run one check on a rehearsal photo. Test the internet connection you will use on Tuesday. |
| Mon 21 | Marven | Run `--replay` once on the demo laptop. Record a short screen video of a good live run as a last fallback. Charge the laptop. |
| Mon 21 | Ameer | Only if you want your ESP32-CAM shown: show it as hardware. Do not connect it to this demo unless it was rehearsed on Sunday. |
| Tue 22 | both | Arrive 30 minutes early. Retrain in the room (light differs from home): capture, build, quiet check. |

While capturing healthy photos, include the small variation you want tolerated (lift the object and put it back on
its marks a few times), with the presenter standing where they will stand.

## Flow
1. **0:00 What it is.** "This is a proof of concept. It learns only what healthy looks like in this setup, then flags
   pictures that look different. It has never seen a diseased example here. It is not validated, and it does not know
   what mold is."
2. **0:45 Training.** Show `data/healthy` and `build_bank.py` output. "Bank from the first 70 % of the photos,
   threshold from the last 30 %. It takes seconds on this laptop's GPU."
3. **1:30 Live, unchanged.** Green. Point at score and threshold.
4. **2:15 Change.** Place the tuft or sticker. Wait for 3 photos in a row: red, with the heat on the changed spot.
   "It waits for persistence so one bad frame does not raise it." Remove it: green after 3 photos.
5. **3:00 Second opinion.** Point at the right-hand card (it fills in a few seconds after the red alarm). "The first
   step only says something changed. So the flagged photo, with a few labelled examples from public datasets, goes to
   a general AI model, Claude Opus, which says mold, not mold or unsure, and why." Read the reason aloud. With a tuft
   or sticker, **not mold or unsure is the right answer**: "it can tell us this is not what we are looking for." If it
   says mold, say so plainly: it can be wrong, and we have not tested how often.
6. **3:40 Honest failure mode.** Switch on a second lamp or nudge the object. It may alarm too, and the page may show
   the brightness warning. "Light or movement looks like a change to it. A real chamber would need fixed light and a
   fixed camera, and we have not tested a chamber."
7. **4:15 Evidence.** "Pre-registered test on public photos: on one controlled Agaricus cabin data set, about 20
   healthy photos were enough (cluster AUC 0.999 with all healthy photos). The same recipe failed on a second data set
   of mushroom bags (AUC 0.78, recall 0.19), and on a time-lapse set it alarmed on 78 % of healthy photos. So it can
   work in a controlled setting. It is not shown to work in a real chamber." Source: `04-reports/POC-REPORT.md`.

## If the camera fails
`live_demo.py --replay`. Say: "These are stored public validation photos, not live, from the data set where the method
does best. It is a playlist, not a time series, and not an accuracy figure." For the weaker case:
`live_demo.py --replay --domain D-MEND` (3 of 8 mold photos stay below threshold, 1 of 12 healthy goes above it,
and with 3-photo persistence the alarm never turns on).

## If the second opinion does not appear
"Second opinion off": no key on this computer. "No answer": the card says why (usually the internet). Carry on; the
detector does not depend on it. To show the demo with it turned off: add `--no-second-opinion`.

## Do not say
"Validated", "detects mold", "works in the chamber", "no false alarms", "the AI confirmed it".

## Likely questions
- *Why not train on mold?* The supervised models were near-perfect in domain and failed on another data set.
- *Is the live demo proof of accuracy?* No. It is one scene, rehearsed. The numbers come from the public-data study.
- *Does data leave the laptop?* The detector runs on the laptop. With the second opinion on, each flagged photo and
  the public reference photos are sent to Anthropic's API. Without a key, nothing leaves.
- *How accurate is the second opinion?* We have not measured it. It is not part of the tested results.
- *Is it trained on our examples?* No. The examples are sent along with each question; nothing is trained.

## Optional: Check now

Press **Check now** on the live page while a photo is on screen. Say: "These are the steps one check goes through.
The dashed ones are planned: the camera board, the server and the email are not connected in this demo."
Green means "looks like the healthy photos", never "certainly healthy". Do not say an email was sent.
