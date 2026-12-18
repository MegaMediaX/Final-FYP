# R4: Non-camera signals and existing mushroom-farm systems

Date: 2026-12-18. Scope: (a) VOC/gas/CO2/climate/weight signals for early mold detection; (b) existing mushroom-farm monitoring systems.

Evidence grades: A = peer-reviewed on mushrooms, B = peer-reviewed other substrate, C = blog/repo/vendor, D = speculation.
"OPENED" = I fetched and read the page. "SNIPPET ONLY" = seen only in a search-result summary; the page failed to load (403/500/binary). Those claims are UNVERIFIED.

## 0. Headline finding

No source I could open shows a low-cost sensor (MQ, BME68x, SGP, ENS160, CO2) detecting Trichoderma/green mold or any contamination in a mushroom substrate. The only mushroom-specific volatile work is GC-MS/GC-IMS lab instrumentation. Every low-cost-sensor result is from another substrate (grain, building material, agar). I found no cited lead time in days for any cheap sensor on mushrooms. Treat sensors as a hypothesis to test in Marven's own chamber, not a proven method.

## 1. Mushroom-specific volatile (VOC) evidence

### 1.1 MushTV: VOC profile of T. aggressivum in compost (grade A, lab-grade instruments)
- URL opened: https://cordis.europa.eu/article/id/147701-new-research-into-mushroom-diseases
- Claim read: VOC profiles in pilot bulk incubation compost tunnels "can identify the presence of T. aggressivum". It is not known whether detection works in industrial tunnels. The page gives no numbers, sensor type or lead time.
- SNIPPET ONLY (core.ac.uk returned 403): the title "Can volatiles emitted by compost during spawn run be used to detect green mould infection early?" and a claim that air was sampled at 7, 10 and 14 days by GC-MS. UNVERIFIED. Teagasc MushTV PDF (https://teagasc.ie/wp-content/uploads/media/website/publications/2015/6270_MushTV_Technology.pdf) returned binary, not read. UNVERIFIED.
- Relevance: shows a VOC signature exists and is species-specific (agrees with the cordis page). It does not say a cheap MOX sensor can see it. Instrument is GC-MS, not an ESP32 peripheral.
- Data needed: not applicable (lab instrument). ESP32 vs Nitro: neither. Effort: not achievable. Cost: n/a.

### 1.2 Radványi et al. 2023, Heliyon, "Smelling the difference" (grade A, SNIPPET ONLY)
- Source: search summaries only; https://ouci.dntb.gov.ua/works/4LNGX3K9 and doaj returned 403. UNVERIFIED.
- Reported (not verified): headspace SPME GC-MS separated healthy vs green mould (T. aggressivum) and cobweb (Dactylium dendroides) infected button mushroom *fruiting bodies* via PCA/PLS-DA. Not an e-nose, no sensor-lead-time number found.
- Hayes et al. 2024, Food Chemistry 137518, "Early detection of dry bubble disease in Agaricus bisporus using volatile compounds": citation only, abstract not seen. UNVERIFIED.

### 1.3 GC-IMS Trichoderma atroviride on agar (grade B, OPENED)
- URL opened: https://pmc.ncbi.nlm.nih.gov/articles/PMC8043876/
- Read: GC-IMS (3H source, 20 min runtime) sampled twice daily from 21 h to 115.5 h after inoculation, on PDA with Fusarium oxysporum and T. atroviride. 14 volatiles identified (ethanol, 3-octanone, 3-methylbutanal etc.), LOD 22 to 193 pptv. Only two species tested, agar not compost.
- Relevance: confirms Trichoderma emits detectable volatiles within the first 1 to 5 days on agar; but at pptv levels on lab hardware, far below what MQ/MOX sensors resolve. Ethanol is common in normal metabolism too (background 24.4 +/- 11.0 ppb in uninoculated medium).

## 2. Cheap-sensor evidence on other substrates

### 2.1 MOS e-nose, fungal isolates from building composite (grade B, OPENED), best lead-time evidence
- URL opened: https://pmc.ncbi.nlm.nih.gov/articles/PMC6456197 (Suchorab et al., PLoS One 2019)
- Read: 8 Figaro TGS MOS sensors (TGS2600/2602/2610/2611/2612/2620) plus DS18B20 temperature and HIH-4000 humidity. 10 fungal isolates in liquid medium, 7 min per measurement (2 min clean air + 5 min sampling), readings 1 to 360 h. Detected contamination about 3 h after inoculation; visible growth appeared at 72 to 120 h; GC-MS first detected metabolites at 72 h. Genus ID needed at least 3 measurements 12 to 24 h apart.
- Accuracy: NO classification accuracy reported (PCA clusters only, PC1 80.7%). Differences between contaminated and control faded after about 24 h and reversed by 360 h as nutrients were depleted. 10 strains, 2 replicates, lab chamber at 25 C. Authors mention in-situ building tests but report none.
- Relevance: the only opened source with a lead-time number (about 3 h vs 72 to 120 h visible) for cheap MOX sensors, but on liquid cultures in a flask, with a clean-air reference cycle, not a bulk substrate in a ventilated chamber. Transfer to a chamber is unproven.
- Data needed: labelled runs with a clean-air baseline; hours-to-days per run. ESP32: capable of reading analog/I2C MOX (ADC noise caveat, use ADS1115). Nitro: model training. Effort: 5 to 10 days incl. a sampling box with pump/valve. Cost: sensors tens of USD (price not on an opened page).

### 2.2 TGS e-nose, Fusarium in wheat (grade B, OPENED)
- URL opened: https://www.mdpi.com/1424-8220/24/13/4312
- Read: five Figaro TGS sensors after dropping TGS2603 (too slow to recover). 4 Fusarium species, SVM linear 4-class leave-one-out accuracy 70%; 60 observations total. Lab at 21 C and 30% RH, laminar flow cabinet. Lead time before visible: not reported (samples were incubated 7 days). Microcontroller not specified; controller driven from a laptop; about EUR 450 parts excluding labour. Authors state accuracy is limited and unsuitable for in-field detection; volatiles are not fungus-specific.
- Relevance: honest ceiling for cheap-MOX species discrimination (~70%). Presence/absence is easier than species, but this paper does not test it.

### 2.3 VOC sensor array on robot, 5 fungal species (grade B, OPENED)
- URL opened: https://arxiv.org/html/2509.19318v1 (preprint, not peer-reviewed yet; treat as B-)
- Read: six MOx (MQ-3, MQ-7, MQ-135, MQ-136, MQ-138, TGS2602) plus electrochemical HCHO cell plus SHT31. Five species including a Trichoderma strain. Multi-array species classification 78.03% to 89.85% per class; single-array 60.09% to 80.13%. Hardware: ATmega2560 board, Raspberry Pi 5 logger at 10 Hz, 3 s signal windows. Lead time before visible contamination: not reported (it classifies a source in 3 s windows). Paper notes an internal inconsistency (6 vs 8 MOx).
- Relevance: MQ-series array can separate pure fungal cultures in a controlled box. No mushroom substrate, no growth-over-time, no background-air interference. Closest to "MQ on ESP32-class" but still lab culture, not detection of contamination inside a growing substrate.

### 2.4 Grain and stored-product e-nose (grade B, SNIPPET ONLY)
- Search results listed Gobbi 2011 (iris.unibs.it, 403), others. Claims such as "volatiles diffuse through layers of healthy grain" and detection of 1% w/w infected grain come from search-result summaries only. UNVERIFIED. No lead time in days found.

### 2.5 BME680/BME688 for mold (grade C)
- Opened: https://bosch-sensortec.com/products/environmental-sensors/gas-sensors/bme688/ (vendor page, grade C). Reads: VOC/VSC at ppb level, BME AI-Studio for custom gas-scan training, humidity +/-3% RH, sensor-to-sensor deviation +/-15%, ~3.9 mA in gas scan mode, 10.8 s per scan. Cross-sensitivity not discussed; the page lists all distributors out of stock at fetch time.
- No peer-reviewed BME688 mold study found (search summary; not verified). So accuracy/lead time for mold: none. The F1 0.94 on the page is for an H2S scanning application, not mold.

### 2.6 SGP40 and SCD41 (vendor pages, grade C)
- SGP40 (https://sensirion.com/products/catalog/SGP40, opened): outputs a 0 to 500 unitless VOC Index via Sensirion's algorithm, on-chip humidity compensation, 1.0 h switch-on time, LOD below 0.05 ppm ethanol-equivalent. The index is relative to a learned baseline, so a slow, sustained VOC rise from a growing substrate can be absorbed as the new baseline. This is an inference, not a cited test: UNVERIFIED but the failure mode is consistent with an index algorithm.
- SCD41 (https://sensirion.com/products/catalog/SCD41, opened): CO2 spec range 400 to 5000 ppm, output to 40000 ppm; accuracy given as +/-40 to 50 ppm +/-2.5 to 5% m.v. depending on variant. Page does not discuss ASC. Chamber CO2 during colonization may exceed spec range.
- ENS160, MH-Z19, SCD30: no page opened. UNVERIFIED.

## 3. CO2, temperature, humidity, weight, moisture as contamination signals

- No peer-reviewed source found validating CO2, T or RH time-series as a contamination predictor in mushroom substrate. Search found IoT climate-control papers (e.g. Kyushu University fruiting-bag misting system, DHT11) that do not address contamination (SNIPPET ONLY, UNVERIFIED).
- Metabolic heat of mycelium as a substrate-temperature signal: mentioned in hobbyist write-ups (SNIPPET ONLY, grade C/D). Plausible physics, no quantified contamination data found.
- DEV Community posts (https://dev.to/ken_deng_ai/from-sensors-to-spores-building-your-first-ai-contamination-risk-model-for-mushroom-farms-bad, opened): cites no studies, real datasets or measured results. Numbers in it (">85% recall", "80% of contamination driven by environmental drift", "6+ months of data") are advice/unsupported claims. Grade D. Do not cite.
- Substrate weight loss and moisture: no source found. Grade D (speculation only). Weight-loss rate is a rational proxy for metabolic activity, but I found no evidence that Trichoderma changes it detectably earlier than visual change.
- Penn State Extension (https://extension.psu.edu/green-mold-of-mushrooms, opened, grade C/A-adjacent extension text): "Apparently normal spawn runs can give way to large patches of green Trichoderma sporulation"; early signs are browning of mycelium edge, collapsing pins, non-productive casing patches. This supports the "looks like normal metabolism early" failure mode.

## 4. Existing mushroom-farm monitoring / contamination detection systems

| System | What it reports | Data | Grade | Opened? |
|---|---|---|---|---|
| Thai Sajor-caju imaging-robot system (Current Applied Sci. & Tech.) | search summary: 94.35% precision, 89.47% F1, n=13,500, detects green fungal disease (T. harzianum), alerts farmers | own images from robot | A if true | SNIPPET ONLY, PDF at cast.kmitl.ac.th returned 500. UNVERIFIED |
| Roboflow "Contamination Detection" (universe.roboflow.com/mushroom/contamination-detection) | summary says ~4,763 images; classes and licence unknown | web images | C | 403, UNVERIFIED |
| Roboflow "Molds" (universe.roboflow.com/baibua/molds-4n7zr) | includes a Trichoderma model per summary; counts unknown | unknown | C | 403, UNVERIFIED |
| YOLOv5s-CGGS shiitake log contamination (Aspergillus flavus / Trichoderma viride / normal) | summary only | own log images | A if true | SNIPPET ONLY, UNVERIFIED |
| OMC-YOLO oyster grading (https://www.mdpi.com/2311-7524/10/7/742, OPENED) | maturity grading, NOT contamination; mAP50 94.95% on 3,502 images (825 own phone + 1,414 web + 1,504 augmented), data on request | phone and web images | A (but off-topic) | yes |
| Harvest robots (4AG Robotics, Penn State/Houston projects, USPTO patents) | vision for pick/maturity, not disease (Penn State overview in search results) | n/a | C | SNIPPET ONLY |

- I found no commercial product that reports a validated contamination-detection accuracy. One search for vendors returned only harvest robots and how-to blog posts; named-vendor claims (Mycionics, Mush Comb) are UNVERIFIED and I found nothing for them.
- Open-source: I found no GitHub repo for sensor-based mushroom contamination detection (only an unverified search statement; no repo opened). Do not rely on one existing.
- Bearing on Marven's failure: the only A-grade-looking vision claims are single-farm in-domain results. The domain-shift problem he hit is expected; none of these papers (as far as I could read) tests cross-camera transfer.

## 5. Option-by-option summary

### Option 1: Own-chamber labelled sensor logs + anomaly/early-warning (BME688 or SGP40 + SCD41 + SHT41/BME T/RH, optional bag weight)
- Expected accuracy/lead: unknown. Nearest cited number: about 3 h detection vs 72 to 120 h visible (PLOS ONE 2019, liquid cultures, TGS sensors, lab). Relevance low-moderate. Do not promise this in the chamber.
- Data needed: his own logs from many batches: at minimum several clean batches plus deliberately or naturally contaminated ones, with timestamped ground truth (photo + date first visible). No source gives a sample-size rule; the PLOS and Fusarium papers used only 2 replicates and 60 observations respectively. Plan weeks, not days, and expect class imbalance (few contaminated runs). Use anomaly detection first (learn "normal" per growth stage), classification later.
- Hardware: ESP32 logs and uploads (I2C sensors, minutes sampling); Nitro does feature engineering/model. Edge inference is possible but not needed.
- Effort: 3 to 5 days build and logging pipeline; 3 to 8 weeks data collection (growth cycle dependent, my estimate, no cited figure).
- Cost/licence: sensors cheap (prices not verified on an opened page). Bosch BME AI-Studio licence: not checked, UNVERIFIED.
- Evidence quality: B for the concept (other substrates), D for mushroom chamber performance.
- Failure modes: watering/misting spikes (RH and VOC from water and nutrient aerosols), door opening (fresh air resets CO2/VOC), cleaning agents/alcohol (ethanol also dominant fungal volatile, so cross-reactive), humidity cross-sensitivity of MOX (needs RH compensation or model input), sensor drift and 15% unit-to-unit spread (BME688 page), SGP40 index baseline adaptation (inference), warm-up and burn-in hours (SGP40 1 h switch-on), Trichoderma looks like normal metabolism early (Penn State extension), and healthy mycelium also emits VOCs/CO2 so the signal is a deviation, not an absolute level.

### Option 2: MOX array in a sampling box with clean-air reference (MQ/TGS array + pump + ADS1115)
- Expected accuracy: 60 to 90% species classification in labs (arXiv 2509.19318, Sensors 4312: 70%). Lead time: only the 3 h figure above. Relevance: low-moderate.
- Data: labelled headspace samples from bags (contaminated vs clean), repeated; dozens of runs minimum (my estimate; Fusarium paper had 60 total and called it small).
- ESP32 for acquisition, Nitro for training. Effort 7 to 12 days (box, pump/valve, calibration), plus data collection.
- Cost: low parts cost; the Fusarium TGS system was about EUR 450 excluding labour (opened).
- Evidence: B. Failure modes: humidity cross-sensitivity, slow recovery (TGS2603 dropped for this), drift, heater-induced warm-up, cross-contamination between samples. This is more controlled than in-chamber placement, but more work.

### Option 3: CO2 / temperature / RH / weight trend monitoring only
- Accuracy/lead: no source found. Grade D. Useful as context features and for ruling out watering/door events (labels), not as a detector by itself.
- Effort 1 to 2 days on ESP32. Failure: same as above; CO2 in colonization can exceed SCD41 spec range (5000 ppm spec, opened) and chamber CO2 is control-driven.

### Option 4: Lab VOC instrumentation (GC-MS/GC-IMS/PTR-MS)
- Best mushroom evidence (A), but not realistic for ESP32 or a student budget. Use only as literature support for "VOC differences exist".

### Option 5: Public-photo vision (current path)
- Roboflow datasets are unverified and web-sourced; the Thai robot paper is the closest in-farm work but unread. His own failure plus the Penn State note that early infection can look normal both argue against vision-only.

## 6. Data-quality and design advice drawn from the sources
- Label with time of first visible symptom so lead time can be computed; also log events (misting, door open, cleaning) as columns, because the opened papers show differences fade or reverse (PLOS) and are not fungus-specific (Sensors 4312).
- Always keep a clean-air or control-bag reference sensor; the one opened lead-time study used a clean-air phase per measurement.
- Expect cheap sensors to detect "something is metabolising differently", not "Trichoderma". Pair with the camera for confirmation.

## 7. Open gaps (what I could not verify)
- Radványi 2023, Hayes 2024, core.ac.uk MushTV paper, Teagasc MushTV sheet, KMITL Sajor-caju paper, both Roboflow pages, Gobbi 2011, ENS160/MH-Z19/SCD30 specs, any BME688 mold study, any named commercial vendor claims, any GitHub repo.
- Nothing found on substrate weight/moisture for contamination detection.

## Summary and recommendation (5 lines)
1. No opened source proves cheap sensors detect mushroom-substrate contamination; the only cheap-sensor lead-time evidence is about 3 h vs 72 to 120 h visible, on liquid fungal cultures with TGS MOX sensors (PMC6456197), grade B and low relevance.
2. Mushroom-specific VOC work (MushTV, Radványi) uses GC-MS and shows a signature exists but is not ESP32-reachable; Trichoderma emits ethanol and 3-octanone, also seen in normal activity.
3. Vision: no opened in-farm contamination study; Penn State says early infection can look normal, so camera alone is weak early but fine for later confirmation.
4. Recommended plan: ESP32 logger in his own chamber for several full cycles with labelled events, anomaly detection per growth stage, camera as confirmation, treating any lead-time claim as to-be-measured.
5. Minimal sensor set: SCD41 (CO2 + T/RH) + one MOX/VOC sensor (BME688 or SGP40; BME688 stock was out at the vendor page, so SGP40 + BME280 is the fallback) + a second reference sensor outside/at the intake + load cell on one reference bag + event logging (mist, door). Add a TGS/MQ array in a sampling box only if the first set shows signal.
