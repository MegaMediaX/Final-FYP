# Reference verification (2026-12-19)

Checks `06-deliverables/references.md` against its use in `16-thesis/THESIS.md`. Neither file was edited. Time-boxed to about 15 minutes.

Sources used: Crossref, OpenAlex, Europe PMC, Zenodo, DataCite/Mendeley records, and open pages. No paywall bypass, no logins.

**Basis** column: FT = passage seen in open full text or page today; AB = abstract today; REC = bibliographic record only today; PRIOR = relies on the 2026-12-18 read noted in `references.md`, not re-opened today. None of these is a substitute for the student reading the source.

**Status:** S = supported, P = partly supported, N = not supported, X = could not access the content.

No reference was found to be non-existent. Retraction flags were checked (OpenAlex) for DOI items and none was flagged.

## 1. Status per reference

| Ref | Status | Basis | Note |
|---|---|---|---|
| 1 | S | REC | Record confirmed. Original paper not read. |
| 2 | S | AB | Abstract recommends Wilson/Jeffreys for small n. "Clopper-Pearson is conservative" is not in the abstract. |
| 3 | X | REC | Record confirmed. No abstract seen, so the grey-world attribution rests on convention. |
| 4 | S | AB | Generalises grey-world through a Minkowski norm. |
| 5 | S | AB | Survey of colour-constancy methods. |
| 6 | S | AB | Describes *T. aggressivum* and separates it from *T. harzianum*. Year 2002, vol. 94(1) confirmed. |
| 7 | S | REC | The title states the claim. |
| 8 | S | FT | Whitish early mycelium, smell, temperature rise, green sporulation in 3-5 days. |
| 9 | P | AB | See fix A. |
| 10 | P | AB | Spanish incidence and pathogenicity study: serious losses, casing colonised. No description of a "fine, fast-spreading" mycelium in the abstract. See fix B. |
| 11 | P | AB | Production losses and conidia dispersal. "Among the most serious diseases" and "*C. mycophilum* most often reported" were not seen. Full text not opened. See fix B. |
| 12 | P | FT (first ~55%) | Supports fungicide resistance in *Cladobotryum* and white mycelium on casing. Says *fungal diseases* are among the most serious disorders, not cobweb specifically. Does not rank species. See fix B. |
| 13 | P | AB | NIR hyperspectral (900-1700 nm), cap spotting/rot from *C. dendroides*. "Early" appears in the title only. See fix C. |
| 14 | S | FT | The 25 °C / 18 °C / 5000 ppm statements were seen. The "above 3000 ppm" figure was not re-seen (checked 2026-12-18). |
| 15 | S | AB | Temperature, RH and CO2 measured in commercial-design rooms at a test facility. |
| 16 | S | AB, FT (data statement) | 3,195 images, uniform white light, 20 CNNs; data "not publicly available". See fix D. |
| 17 | S | AB | About 7,250 diseased and 1,800 healthy images. Correct Turkish title below. |
| 18 | S | AB | Random Forest on filter features; notes limited availability of diseased images. |
| 19 | S / P | AB | Figures match. "Uses unpublished data" was not checked. See fix E. |
| 20 | S | AB | HSV histograms and CNN on *Pleurotus ostreatus* mycelium. |
| 21 | S | AB | Oyster-mushroom grading. |
| 22 | S | AB | GitHub licence field is Apache-2.0; the README points to a licence file for usage rights, so the image licence still needs the student's check. |
| 23 | S / P | Record text | 761 images, 299/147/315, green and black mold, Savar, CC BY 4.0. **The record text seen does not name the mushroom species.** See fix F. |
| 24 | S | FT | Apache-2.0, Coimbatore farms, curators listed. The 291-image count was not re-seen (PRIOR). |
| 25 | S | AB | Record and abstract confirmed. |
| 26 | S | AB | IoT temperature/humidity control, oyster mushroom. |
| 27 | S | PRIOR | Datasheet not re-opened. |
| 28 | P | Search snippet | UXGA and compression engine confirmed. Programmable white balance and exposure **not confirmed** (the 2026-12-18 check read only the title page). See fix G. |
| 29 | S / X | PRIOR | Accuracy and range figures were read on 2026-12-18. "Capacitive" and the manufacturer name are unconfirmed. |
| 30 | P | PRIOR | Preliminary mirror copy only. Replace with the current Analog Devices datasheet if possible. |
| 31 | S | PRIOR | Distributor-mirror manual; only the title page and commands were noted. |
| 32 | S | FT | OASIS Standard, 29 Oct 2014. |
| 33 | S | FT | OASIS Standard, 7 Mar 2019. |
| 34 | S | FT | MQTT v5.0; examples validate the broker with the certificate bundle. |
| 35 | S | FT | Skipping verification is described as insecure, for testing. |

## 2. Replacement sentences

**A. Section 2.2, [9].** Replace "Molecular methods can detect *Trichoderma* earlier but need laboratory work [9]; vision-only detection must be described as a limited, late warning." with:
> Molecular methods are regarded as the most promising tools for early detection of *Trichoderma*, although they still need optimisation for real-time, in-field use [9]. Vision-only detection must therefore be described as a limited, late warning.

(The second sentence is the report's own judgement.)

**B. Cobweb, Sections 1.1 and 2.2, [10]-[12].**

Section 1.1, replace the "Cobweb, caused mainly by ..." sentence with:
> Cobweb, caused by *Cladobotryum* species, appears as whitish mycelium over the casing that can become a dense white mass [12] and causes production losses [10], [11].

Section 2.2, replace the first two sentences of the cobweb paragraph with:
> Cobweb is caused by *Cladobotryum* species; in commercial *A. bisporus* crops in Spain the agent was identified as *C. mycophilum* [10]. It begins as aerial, whitish mycelium over the casing and can quickly become a dense white mass [12]. It causes production losses [10], [11], and resistance to fungicides complicates its control [12].

The words "most often reported" and "among the most serious diseases" should return only after the student finds them in the full text of [11].

**C. Section 2.2, [13].** Replace the hyperspectral sentence with:
> A study using near-infrared hyperspectral imaging (900-1700 nm) discriminated cap lesions caused by *Cladobotryum dendroides* from healthy tissue [13], but this needs a hyperspectral camera, not an RGB module.

**D. Section 2.3, D-ZEN and [16].** The Zenodo record itself lists [16] and [17] as "earlier studies that used images from this collection". Replace "The same group later published ... but this was not confirmed." with:
> The same group later released a Zenodo dataset (D-ZEN, Section 7.3) [36]; its record states that images from this collection were used in [16] and [17]. Its white-light subset has 3,195 photos, the same number as in [16].

This also matters for Section 2.3's third observation: D-ZEN is not independent of [16].

**E. Section 2.3, [19].** Replace "[19] uses unpublished data" with:
> [19] reports results on its own data

**F. Table 7 and the paragraph after it, D-MEND.** The record text seen does not state the species. Unless the student confirms it from the images or the authors, replace "not *Agaricus*" with "species not stated in the dataset record", and "cultivation bags of another species" with "cultivation bags (species not stated)". Check Appendix G and Chapter 12 for the same wording.

**G. Section 2.5, [28].** Unless the student finds the AWB/exposure registers in the datasheet:
> The OV2640 is a UXGA image sensor with an on-chip compression engine, configured over its SCCB control bus [28].

**H. Section 2.3, "none of these works publishes numeric colour thresholds".** Most works were checked by abstract only. Replace the sentence with:
> First, in the parts of these works that were checked, no numeric colour thresholds were found for green mold on brown compost or for cobweb on white mycelium, so the thresholds in this project had to come from its own data.

**I. Other edits.** Section 2.3: replace the `[TO FILL: add the Zenodo record ...]` with "[36]". Table 7 D-ZEN row: "Zenodo dataset [36]". Remove the "Additional sources" paragraph's Zenodo sentence. Update the Appendix F counts to match section 1.

## 3. Clean reference list (IEEE style)

Numbers [1]-[35] are unchanged. [36]-[41] are new; renumber if the university wants citation order.

[1] C. J. Clopper and E. S. Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial," *Biometrika*, vol. 26, no. 4, pp. 404-413, 1934, doi: 10.1093/biomet/26.4.404.

[2] L. D. Brown, T. T. Cai, and A. DasGupta, "Interval estimation for a binomial proportion," *Statist. Sci.*, vol. 16, no. 2, pp. 101-133, 2001, doi: 10.1214/ss/1009213286.

[3] G. Buchsbaum, "A spatial processor model for object colour perception," *J. Franklin Inst.*, vol. 310, no. 1, pp. 1-26, 1980, doi: 10.1016/0016-0032(80)90058-7.

[4] G. D. Finlayson and E. Trezzi, "Shades of gray and colour constancy," in *Proc. 12th Color Imaging Conf.*, 2004, pp. 37-41, doi: 10.2352/cic.2004.12.1.art00008.

[5] A. Gijsenij, T. Gevers, and J. van de Weijer, "Computational color constancy: Survey and experiments," *IEEE Trans. Image Process.*, vol. 20, no. 9, pp. 2475-2489, 2011, doi: 10.1109/TIP.2011.2118224.

[6] G. J. Samuels, S. L. Dodd, W. Gams, L. A. Castlebury, and O. Petrini, "*Trichoderma* species associated with the green mold epidemic of commercially grown *Agaricus bisporus*," *Mycologia*, vol. 94, no. 1, pp. 146-170, 2002, doi: 10.1080/15572536.2003.11833257.

[7] L. Hatvani, L. Kredics, H. Allaga, L. Manczinger, C. Vágvölgyi, K. Kuti, and A. Geösel, "First report of *Trichoderma aggressivum* f. *aggressivum* green mold on *Agaricus bisporus* in Europe," *Plant Dis.*, vol. 101, no. 6, p. 1052, 2017, doi: 10.1094/PDIS-12-16-1783-PDN.

[8] Agriculture and Horticulture Development Board, "Symptoms and biology of *Trichoderma aggressivum* in mushrooms." [Online]. Available: https://horticulture.ahdb.org.uk/knowledge-library/symptoms-and-biology-of-trichoderma-aggressivum-in-mushrooms (accessed Dec. 19, 2026).

[9] L. Šašić Zorić, L. Janjušević, M. Djisalov, T. Knežić, J. Vunduk, I. Milenković, and I. Gadjanski, "Molecular approaches for detection of *Trichoderma* green mold disease in edible mushroom production," *Biology*, vol. 12, no. 2, Art. no. 299, 2023, doi: 10.3390/biology12020299.

[10] J. Carrasco, M. J. Navarro, M. Santos, F. Diánez, and F. J. Gea, "Incidence, identification and pathogenicity of *Cladobotryum mycophilum*, causal agent of cobweb disease on *Agaricus bisporus* mushroom crops in Spain," *Ann. Appl. Biol.*, vol. 168, no. 2, pp. 214-224, 2016, doi: 10.1111/aab.12257.

[11] J. Carrasco, M. J. Navarro, and F. J. Gea, "Cobweb, a serious pathology in mushroom crops: A review," *Span. J. Agric. Res.*, vol. 15, no. 2, Art. no. e10R01, 2017, doi: 10.5424/sjar/2017152-10143.

[12] F. J. Gea, M. J. Navarro, M. Santos, F. Diánez, and J. Carrasco, "Control of fungal diseases in mushroom crops while dealing with fungicide resistance: A review," *Microorganisms*, vol. 9, no. 3, Art. no. 585, 2021, doi: 10.3390/microorganisms9030585.

[13] V. Parrag, J. Felföldi, L. Baranyai, A. Geösel, and F. Firtha, "Early detection of cobweb disease infection on *Agaricus bisporus* sporocarps using hyperspectral imaging," *Acta Aliment.*, vol. 43, Suppl. 1, pp. 107-113, 2014, doi: 10.1556/AAlim.43.2014.Suppl.16.

[14] J. J. P. Baars, K. Scholtmeijer, A. S. M. Sonnenberg, and A. van Peer, "Critical factors involved in primordia building in *Agaricus bisporus*: A review," *Molecules*, vol. 25, no. 13, Art. no. 2984, 2020, doi: 10.3390/molecules25132984.

[15] N. C. Sabeh, E. F. Wheeler, P. H. Heinemann, and D. M. Beyer, "Environmental conditions within small-scale *Agaricus bisporus* mushroom production rooms," *Appl. Eng. Agric.*, vol. 22, no. 6, pp. 907-917, 2006, doi: 10.13031/2013.22252.

[16] U. Albayrak, A. Golcuk, S. Aktas, U. Coruh, S. Tasdemir, and O. Baykan, "Classification and analysis of *Agaricus bisporus* diseases with pre-trained deep learning models," *Agronomy*, vol. 15, no. 1, Art. no. 226, 2025, doi: 10.3390/agronomy15010226.

[17] Ü. Albayrak, A. Gölcük, and S. Aktaş, "*Agaricus bisporus*'ta görüntü tabanlı hastalık sınıflandırması için kapsamlı veri seti" (in Turkish), *Mantar Dergisi*, vol. 15, no. 1, pp. 29-42, 2024, doi: 10.30708/mantar.1452976.

[18] R. K. Yacharam and V. Chandra Sekhar, "Semantic segmentation of diseases in mushrooms using Enhanced Random Forest," *Mach. Graph. Vis.*, vol. 32, no. 2, pp. 129-146, 2023, doi: 10.22630/MGV.2023.32.2.7.

[19] C. Jareanpon, S. Khummanee, P. Sriputta, and P. Scully, "Developing an intelligent farm system to automate real-time detection of fungal diseases in mushrooms," *Curr. Appl. Sci. Technol.*, vol. 24, no. 1, Art. no. e0255708, 2024, doi: 10.55003/cast.2023.255708. (Published online 2023.)

[20] H. Ujir, I. Hipiny, M. H. Bolhassan, K. N. F. K. Azir, and S. A. Ali, "Automating mushroom culture classification: A machine learning approach," *Int. J. Adv. Comput. Sci. Appl.*, vol. 15, no. 4, 2024, doi: 10.14569/IJACSA.2024.0150454.

[21] L. Shi et al., "OMC-YOLO: A lightweight grading detection method for oyster mushrooms," *Horticulturae*, vol. 10, no. 7, Art. no. 742, 2024, doi: 10.3390/horticulturae10070742.

[22] A. Zakeri et al., "M18K: A multi-purpose real-world dataset for mushroom detection, 3D pose estimation, and growth monitoring," *Computers*, vol. 14, no. 5, Art. no. 199, 2025, doi: 10.3390/computers14050199.

[23] A. Mazumdar, J. A. B. Shawon, S. Debnath, and M. Abdullah, "Mushroom disease dataset (healthy, single infected & mixed infected)," Mendeley Data, V2, 2025, doi: 10.17632/jrbx34k77g.2.

[24] S. Sangeetha et al., "Trcihoderma-Disease-Oyster-Mushroom-Dataset" [sic], Hugging Face. [Online]. Available: https://huggingface.co/datasets/sangeetha-s-ads/Trcihoderma-Disease-Oyster-Mushroom-Dataset (accessed Dec. 19, 2026).

[25] S. Sangeetha, G. Nithish Kumar, T. Nisanth, S. Sibi, J. Sri Hari, and V. Siva Chandru, "Automated real-time infection detection in oyster mushroom using smart farming system," in *Proc. Int. Conf. Signal Process., Comput., Electron., Power Telecommun. (IConSCEPT)*, 2024, pp. 1-6, doi: 10.1109/IConSCEPT61884.2024.10627894.

[26] T. H. Nasution, M. Yasir, Fahmi, and Soeharwinto, "Designing an IoT system for monitoring and controlling temperature and humidity in mushroom cultivation fields," in *Proc. Int. Conf. Elect. Eng. Comput. Sci. (ICECOS)*, 2019, pp. 326-331, doi: 10.1109/ICECOS47637.2019.8984446.

[27]-[31] Keep the entries exactly as in `THESIS.md` (datasheets; not re-fetched today, so the access dates stay Dec. 18, 2026).

[32] A. Banks and R. Gupta, Eds., "MQTT Version 3.1.1," OASIS Standard, Oct. 29, 2014. [Online]. Available: http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html

[33] A. Banks, E. Briggs, K. Borgendale, and R. Gupta, Eds., "MQTT Version 5.0," OASIS Standard, Mar. 7, 2019. [Online]. Available: https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html

[34] Espressif Systems, "ESP-MQTT," ESP-IDF Programming Guide v6.1.1. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/mqtt.html (accessed Dec. 19, 2026).

[35] Espressif Systems, "ESP-TLS," ESP-IDF Programming Guide. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/esp_tls.html (accessed Dec. 19, 2026).

[36] Ü. Albayrak, A. Gölcük, and S. Aktaş, "Comprehensive image dataset of *Agaricus bisporus* diseases under controlled illumination conditions," Zenodo, version 1.0, May 17, 2026, doi: 10.5281/zenodo.20260929.
- Verified from the Zenodo record: CC BY 4.0, open access; 9,403 images at 912 × 912 (white 3,195, mixed 3,065, UV 3,143); farms in Antalya, Isparta and Konya, Türkiye. Code and splits: doi 10.5281/zenodo.24556947 (not opened). The record asks users to cite a *Scientific Reports* article that it marks "under review"; do not cite that as published.

[37] K. Roth, L. Pemula, J. Zepeda, B. Schölkopf, T. Brox, and P. Gehler, "Towards total recall in industrial anomaly detection," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2022, pp. 14298-14308, doi: 10.1109/CVPR52688.2022.01392. (PatchCore; pages as registered in Crossref.)

[38] M. Tan and Q. V. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in *Proc. 36th Int. Conf. Mach. Learn. (ICML)*, PMLR vol. 97, 2019, pp. 6105-6114.

[39] K. He, X. Zhang, S. Ren, and J. Sun, "Deep residual learning for image recognition," in *Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2016, pp. 770-778, doi: 10.1109/CVPR.2016.90.

[40] R. Wightman, H. Touvron, and H. Jégou, "ResNet strikes back: An improved training procedure in timm," arXiv:2110.00476, 2021. (Source of the "a1" ResNet-50 recipe behind `resnet50.a1_in1k`.)

[41] R. Wightman, "PyTorch Image Models," Zenodo, doi: 10.5281/zenodo.4414861. (Concept DOI. The newest release archived there, as seen today, is 0.8.10dev0; the project used timm 1.0.32, so state that version in the text.)

Where to cite the new entries:
- [37] first mention of the "PatchCore-style detector" (Section 7.8).
- [38] "EfficientNet-B0" (Section 7.7 and Table 6).
- [39], [40], [41] the ResNet-50 / timm sentence (Section 7.8).

## 4. Still open

- ImageNet and PyTorch are named but have no entry: not verified in this pass, so none is given.
- Read the full text of [11] and [13]; re-open the datasheets [27]-[31].
- [3] content not seen.
- The thermal-study references, the TEC1-12705 datasheet and a grower guide for temperature/RH are still missing (existing TO FILLs).
