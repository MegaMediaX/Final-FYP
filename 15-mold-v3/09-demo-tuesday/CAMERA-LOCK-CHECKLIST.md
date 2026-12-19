# Camera lock checklist (do all of it before the first healthy photo)

The detector compares pictures. Anything that changes the picture can alarm.

## Mount and framing
- [ ] Camera on a tripod, clamp or taped box. Never hand held. Cable taped so it cannot pull the camera.
- [ ] Object fills a good part of the frame. The whole frame is squeezed to 256 x 256, so very small spots are lost.
- [ ] Mark the object's position with tape, and the camera position too.
- [ ] Same resolution and same camera for training and demo.

## Light
- [ ] One fixed lamp on the object. Curtains closed, no daylight.
- [ ] No shadow from people: decide where the presenter stands and stand there during training too.
- [ ] No flash, no flickering or dimming lamp.

## Exposure and white balance
- [ ] Phone: long-press to lock focus and exposure (AE/AF lock), set white balance manually if the camera app allows.
      If the lock is lost when the app closes, train again.
- [ ] USB webcam: pass the same `--v4l2-controls` to BOTH `capture.py` and `live_demo.py`, for example
      `--v4l2-controls white_balance_automatic=0,white_balance_temperature=4500,auto_exposure=1,exposure_time_absolute=200`
      Control names differ between cameras and an unsupported one may be ignored silently. To list them you need
      `v4l2-ctl --list-ctrls -d /dev/video0` (package `v4l-utils`, not installed; your choice).
      Then check by eye: two captured photos taken a minute apart should look identical in colour and brightness.
- [ ] Which number is the camera: a USB webcam is often `/dev/video2` (0 and 1 are usually the built-in one). Open a
      captured photo and check.

## Background
- [ ] Plain matte surface (dark cloth or card). Nothing moving, no screens, no people, no faces in frame.

## Check before trusting it
- [ ] After `build_bank.py`, run the live page on the unchanged scene for 5 minutes: it must stay green.
- [ ] Add the demo change (see DEMO-SCRIPT): it must turn red. Remove it: it must go green again.
- [ ] If the unchanged scene alarms: look at where the heat is, fix that cause, or recapture over a longer time and
      retrain. Raising `--margin` also hides small real changes; say so if you do it.
