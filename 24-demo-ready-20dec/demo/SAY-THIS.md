# Mold-check demo: what to run, say and not claim (Tuesday 22 Dec)

Run everything from this folder. Pages open on 8766 (CAM1) and 8767 (CAM2); port 8765 is taken by another program on this laptop.

## 1. Main demo (needs no camera)
    ./demo.sh replay            then open http://127.0.0.1:8766
Start it a minute early (the model takes a while to load).

1. "This is a proof of concept. It learns what healthy looks like in one setup and flags pictures that look different. It does not know what mold is."
2. "These are stored public validation photos, not our chamber and not live, from the data set where the method does best."
3. Green on healthy, red with a heat spot on diseased, after 3 photos in a row.
4. "In our pre-registered test on public photos it worked on one controlled data set (AUC 0.999), failed on a second (AUC 0.78, recall 0.19), and on a time-lapse set it alarmed on 78 % of healthy photos."
5. "So it can work in a controlled setting. It is not shown to work in a real chamber."

## 2. Our chamber (only if the cameras work)
Collect at least 30 healthy photos per camera, in the room, with the light and mount you will use:

    PHOTO_WAIT=10 ./demo.sh chamber-photos /dev/ttyUSB?      (leave running; Ctrl+C after 35+ pairs)
    (banks from 20 Dec are ready; rebuild only if the camera or light changed: see "Three versions" below)
    ./demo.sh chamber-run CAM1                              (second terminal: same with CAM2)

Then restart `chamber-photos` and leave it running; `chamber-run` scores only photos that arrive after it starts.
The alarm needs 3 photos in a row: with the default 50 s wait that is about 3 minutes after a change.
Change something harmless (a cotton tuft). Never a mold culture.

Say: "The camera photos reach the laptop over USB. The detector learned this bed from a short healthy session on 20 December. An alarm means 'something looks different', not 'disease'."

## Three versions: ours only (A), mixed (B), with labeled public data (C)
`compare_banks.py` builds all three for a camera and sets `banks/CAMx.pt` (what the live page uses) to **B**, unless B
misses a pasted patch on either camera. Then it is A.

    /home/marven/Documents/Final-FYP/15-mold-v3/.venv/bin/python -I -B compare_banks.py CAM1 --since 17:00
    /home/marven/Documents/Final-FYP/15-mold-v3/.venv/bin/python -I -B compare_banks.py CAM2 --since 17:00

`--since` keeps photos from one camera session. To go back to A (our photos only) for one run:

    BANK=banks/CAM1-A-own.pt ./demo.sh chamber-run CAM1

- A: healthy photos of our bed only.
- B: A plus 50 public healthy button mushroom photos (25 growing beds, 25 picked caps), training split only.
- C: A's bank plus a separate reference of diseased photos: 50 button mushroom caps and 99 Trichoderma (green mold)
  photos of **oyster** mushroom bags, whose labels are AI-made and unchecked. Comparison only: the live page cannot run it.

**Banks built on 20 Dec, evening** (37 photos per camera: 23 learned, 7 set the threshold, 7 checked; pasted green patch):

| | CAM1 healthy flagged | CAM1 small patch / threshold | CAM2 healthy flagged | CAM2 small patch / threshold |
|---|---|---|---|---|
| A | 0 of 7 | 2.5 | 0 of 7 | 2.4 |
| B (default) | 0 of 7 | 1.8 | 0 of 7 | 1.9 |
| C | 0 of 7 | 3.9 | 0 of 7 | 3.6 |

All versions flagged every patch. The photos are nearly identical and the healthy scores are close to the threshold,
so a change of light can raise a false alarm. A pasted patch is not mold. **Rehearsal, not accuracy.**
B was chosen so that normal growth is less likely to be flagged; this is **not tested**.

Say: "Besides photos of our bed, the detector also saw public photos of healthy button mushrooms." If asked: the public
labels come from the dataset authors (the growing-bed set is only assumed healthy) and we did not check them; our earlier
study using labels did not pass, and its test on the oyster set was inconclusive. Never claim accuracy on our box.
The growing-bed images have no confirmed licence: keep the banks and photos on this laptop.

If you move a camera, or the light changes a lot: collect 30+ new healthy photos and run `compare_banks.py` again.

## 3. If the cameras do not work
Show the replay, then the stored chamber photos in `sets/`. Say: "These are photos our cameras took on 20 December."
To show the chamber detector on them: run `WATCH=rehearsal-watch ./demo.sh chamber-run CAM1`, then in a second
terminal `cp sets/CAM1/*.jpg rehearsal-watch/`. These include photos the detector learned from, so say "this shows
the plumbing, not performance".

## Do not say
"Validated", "detects mold", "works in the chamber", "no false alarms", "accurate on our mushrooms", "the AI confirmed it", "an email was sent".
Do not quote a chamber score as a result. The public-photo bank scored our photos 17.6 to 19.7 against a threshold of 8.9 only because it had never seen this camera or bed.

## Second opinion (optional, costs money, needs internet)
It is OFF: there is no key on this laptop. To turn it on, put the key in the file yourself (never paste it in a chat):

    mkdir -p ~/.config/fyp-demo && install -m 600 /dev/null ~/.config/fyp-demo/anthropic_key && nano ~/.config/fyp-demo/anthropic_key

It has never made a real call, so try one photo before Tuesday, or leave it off and say "not switched on, not tested".

## Likely questions
- Why not train on mold? The supervised models did very well on the data they came from and failed on another data set.
- Does data leave the laptop? Not with the second opinion off.
