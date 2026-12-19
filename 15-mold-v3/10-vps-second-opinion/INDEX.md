# 10-vps-second-opinion: the second opinion for the hosted app

**Built and tested here with a fake client. Not wired into the app, not deployed, never run with a real API call.**

| file | what |
|---|---|
| `app_side.py` | `AppSecondOpinion().check(photo_bytes)`; "off" unless `ANTHROPIC_API_KEY` is set on the server |
| `make_bundle.py` | writes `refs/` and `bundle/` (copy `bundle/` next to the server) |
| `refs/` | 8 TRAIN reference photos with labels and attribution |
| `tests/` | no network |

The prompt and the API call are shared with the demo: `../09-demo-tuesday/second_opinion.py`.

## Still to do in the app (`20-iot`, `21-farmer-ui`)
1. The app receives mold verdicts only, not photos. It needs an authenticated photo upload for a flagged photo.
2. Call `check()` there, store the result, show it (off / verdict / error), labelled "second opinion, not validated".
3. Add `requirements.txt` to the container image and pass `ANTHROPIC_API_KEY` through from the server's env file.
4. Marven adds `ANTHROPIC_API_KEY=...` to that env file on the VPS, outside the repository.

**Money:** the public site has no login. The upload must require a device key or a sign-in, or anyone could spend
the API credit. `check()` also stops at 20 calls a day (reset by a restart). About $0.05 to $0.08 a call, estimated.

For a "Check now" flow, `second_opinion.decide(flagged, check_result)` gives the colour, headline and whether to mail, and
`second_opinion.farmer_email(reason, to)` builds the message (nothing sends it). Same rules as the Nitro demo.
