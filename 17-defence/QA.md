# 25 hardest examiner questions, with answers to say aloud

Fill every **[TO FILL]** before rehearsing. Say only what is true. Source: `16-thesis/THESIS-v3.md`.

### 1. What did you do yourself, and what did AI do?
"AI agents, Claude Code, wrote essentially all the software and most of the analysis and drafts, over about 24 hours on 17–18 December, under fixed limits. My own part was: **[TO FILL: what I personally decided, checked, changed or rejected, and any hardware work with Ameer]**. The hardware and firmware are Ameer's work. I am responsible for every number in the report."

### 2. If AI wrote the code, why should you get credit, and can you explain it?
"Judge me on what I can explain and what I did: **[TO FILL]**. I can walk you through **[TO FILL: only parts I have actually studied, e.g. the control rules or how the healthy-only score works]**. I do not claim the code as my own writing."

### 3. How do you know the AI did not make up results?
"No data or reference was intentionally fabricated. Test-set studies were hashed and run once, and an audit recomputed the proof-of-concept numbers from per-photo scores with no mismatch. Limits: the reviews were separate AI sessions, not independent people, and the timestamps are local. I personally checked: **[TO FILL, or 'I did not re-check them myself']**."

### 4. The brief bans a trained CNN. Did you break that rule?
"For the research studies, yes, and it is declared. The delivered detector, v2.2, uses no CNN and follows the rule. After it failed on real public photos, I authorised a supervised CNN study and a healthy-only study using pretrained networks. Neither is offered as the box's detector or integrated with it."

### 5. Is the healthy-only method allowed, since you did not train on mold?
"No. It uses a pretrained CNN backbone, ResNet-50, which is frozen. Not training it on mold does not make it meet the requirement, so I count it as a departure too."

### 6. Why did mold detection not pass?
"The rule-based detector did not separate mold from healthy scenes on real photos: AUC 0.60, interval 0.48 to 0.69. The CNN was near-perfect on one controlled set but scored 0.625 on another, with 82 % false alarms, which suggests it learned the photo setup. The healthy-only method passed on one set and failed on the other. And there are no images from our own box."

### 7. Then what is the value of the mold work?
"It shows where image-based warning fails and why self-made synthetic tests could not reveal it. It also shows what evidence is still needed: human-labelled images from the box camera, scored once. It is not a validated detector."

### 8. Your synthetic tests found 18 of 18 green mold. Isn't that success?
"No. The same project made the images and the detector, so it only checks the logic. And the fixes were confirmed on the same set used to find them, so it is a regression check, not an independent test."

### 9. AUC 1.000 and 0.999. Why don't you claim the detector works?
"Those are on one dataset, one cabin under one light. The same supervised model flagged 82 % of healthy bags in a second dataset. High in-domain figures did not transfer."

### 10. Was your proof of concept blind?
"No. The approach was chosen after the v3 test results had been seen, and a validation dry run was seen before freezing. The protocol and hashes were fixed before the single test run, but the timestamps are self-asserted."

### 11. Who labelled the images?
"The Hugging Face labels were made by AI only; no person reviewed any image. Re-checking changed 19 of 148, and spot-check agreement was 90, 85 and 45 % by class. Other datasets use their own labels, and M18K beds are assumed healthy."

### 12. Why did you not test on real mushrooms or your own camera?
"On 18 December I decided the mold work would be a proof of concept on public photographs only. So no mold result says anything proven about our chamber or camera. That is the biggest gap."

### 13. What was never run on hardware?
"None of the software in my chapters: detector, firmware model, firmware fixes, log tool, Wi-Fi mock, integration. The fans and humidifier were never tested as loads, the cooler was never powered in the box, and there was no multi-hour run, pull-down test or CO2 zero calibration. No Wi-Fi code exists in the firmware."

### 14. So does the box work?
"I cannot claim that. Sensors respond, relays click and the pump pulses in single bench runs. The closed loop was never run with its loads, so temperature, humidity and CO2 targets are not shown."

### 15. Why did the design change from the brief?
"The brief had one ESP32, a Wi-Fi camera board, a PTC heater, stage temperatures, and it rejected Peltier cooling. The current build has two ESP32 boards, a Peltier cooler, no heater and one temperature range. No project record says who changed it or why, so I will not guess. It is still an open team decision."

### 16. Isn't the Peltier cooler a poor choice?
"It is the biggest design risk. By calculation it draws about 15.6 A and 2.2 to 3.8 kWh a day, condenses water because its cold side is below the dew point, and a 12 V 7 Ah battery would run it only about 25 minutes, even using its full capacity. The calculation says it can hold the range only with insulation, with a cold-side fan for margin. None of this is measured."

### 17. What happens in a cold room?
"There is no heater, so the box cannot hold 18 °C if the room is colder. A heater is in the future work."

### 18. How accurate are your sensors?
"Not established. Bench tests were single runs with no reference. The DHT22 is specified at ±2 %, maximum ±5 % RH, and our humidity band is only 5 points wide. It was never checked in that band. The two DS18B20 differed by up to about 3 °C in one pair."

### 19. What are the most serious firmware risks?
"A stray serial line puts the board in manual with no timeout; the pump pulses after every reset; a probe out of the soil waters every 10 minutes without limit; and the cooler can start about 2 seconds after boot. They come from reading the code and a model, and the proposed fixes were never compiled."

### 20. Your tests have 99 % coverage. Does that prove it works?
"No. It shows the code does what its authors intended on the data they chose. It is not evidence that the box works."

### 21. Did you meet the USD 400 budget?
"I cannot say. The current build has not been costed. Only the brief's design was costed, at about USD 266 to 316, and those prices were not re-checked."

### 22. Why on/off control and not PID?
"The firmware, which is Ameer's, uses on/off with hysteresis and minimum times for each actuator, which avoids rapid relay switching. I did not compare it with PID, and no closed-loop data exists to judge it."

### 23. Is it safe?
"The design has a fuse per load, flyback diodes, common ground, relays off at boot and a 30 A relay for the cooler. It is only partly verified: the pump was tested without its fuse, the supply rating is open, and there is no hot-side fan monitoring or float switch."

### 24. How early would the warning be?
"Late at best. Green colour appears only when the mold sporulates, about three to five days after the whitish stage. Cobweb is white on white, and growth-rate detection was never tested on a real time series."

### 25. What would you do next, or differently?
"First one multi-hour closed-loop run with all loads. Then decide the design baseline, apply firmware fixes, calibrate sensors, and collect box-camera images labelled by a person. Personally I would **[TO FILL]**."

---
**If asked about the 22 December demo:** it was planned as a live laptop demonstration with a webcam or phone, not the box camera. If it has happened, say exactly what was seen; if not, say it has not. It is not a validation either way.
