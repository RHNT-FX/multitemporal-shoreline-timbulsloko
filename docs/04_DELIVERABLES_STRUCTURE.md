# 04 — Deliverables, Repo Structure, Report, Slides and Q&A

---

## 1. Repository layout (`multitemporal-shoreline-timbulsloko`)

```
multitemporal-shoreline-timbulsloko/
├── README.md                    # what, how to run (Colab badge), Drive link, team, attribution
├── CONTRIBUTIONS.md             # weekly log: date | member | task | PR/commit
├── AGENTS.md                    # coding rules for people and AI assistants (readable over short)
├── CLAUDE.md                    # points Claude Code to AGENTS.md
├── requirements.txt
├── .gitignore                   # data/raw/, data/interim/, *.tif over 50 MB, .ipynb_checkpoints
├── config/params.yaml           # every tunable parameter in one place
├── data/
│   ├── aoi/aoi_timbulsloko.geojson
│   ├── vectors/sea_seed.geojson, timbulsloko_village_point.geojson, osm_coastline_ref.geojson,
│   │           baseline.geojson (transect baseline, TODO in QGIS)
│   ├── baseline/points_2016.geojson, points_2026.geojson, ref_shoreline_*.geojson,
│   │            train_polygons_*.geojson, BASELINE_PROTOCOL.md
│   ├── raw/        (git-ignored → Drive)
│   ├── interim/    (git-ignored → Drive)
│   └── processed/  (small final rasters only)
├── metadata/scenes.csv, candidates.csv, tides.csv
├── src/shoreline/  config.py io.py radiometry.py geometry.py enhance.py indices.py
│                   segment.py contour.py descriptors.py change.py evaluate.py viz.py
├── notebooks/
│   ├── 01_acquisition_gee_search.ipynb   # search and export only
│   ├── 02_exploration.ipynb
│   ├── 03_preprocessing.ipynb
│   ├── 04_segmentation_experiments.ipynb
│   ├── 05_representation_change.ipynb
│   ├── 06_evaluation.ipynb
│   └── Tubes_PCD_Timbulsloko.ipynb       # ← SUBMISSION notebook, runs end to end
├── outputs/figures/ (PNG with attribution), tables/ (CSV), vectors/ (GeoJSON)
├── app/streamlit_app.py         # stretch
└── reports/laporan.pdf, slides_progress1.pdf, slides_progress2.pdf, slides_final.pdf
```

Submission: a Drive folder containing the raw and interim data, the notebook, the report and the slides, plus the GitHub link in the README. The brief allows GitHub for anything over 100 MB. Confirm the exact format with the asisten.

### Code quality rules (the old rubric gives 25% to code and documentation)
- All logic lives in `src/`. Notebooks call functions and explain them, with no 200-line cells.
- Every function has a docstring: purpose, parameters with units, return value, and the reference or equation used.
- No hard-coded paths: use `config.py` and `params.yaml`. Fix the random seed (2026) for sampling.
- Self-written algorithms each get a small check against the library version (`assert abs(otsu_own - otsu_skimage) < bin_width`).
- Final notebook: Restart & Run All on Colab in under about 10 minutes. It loads intermediate results from Drive where needed.

### Git workflow
- `main` holds working code only. Each feature gets a branch (`feat/acquisition`, `feat/segmentation`, …) and a pull request reviewed by one other member before merging.
- **Every member commits under their own account.** Contribution history is grading evidence, and "no contribution" was penalised −10% in the old brief.
- Update `CONTRIBUTIONS.md` at every progress presentation.

---

## 2. Submission notebook structure (`Tubes_PCD_Timbulsloko.ipynb`)

This follows the 2025/26 brief's required structure, adapted to remote sensing. Every technique uses the same pattern:
**Markdown "why" → code → before/after figure → Markdown "Analisis" with the actual numbers.** It is the same style as the practicum modules' `#Tahap … Analisis` blocks.

0. **Setup**: install packages, mount Drive, imports, load the config, print versions
1. **Pendahuluan & Problem Statement**: context, rumusan masalah, tujuan, batasan, dataset description, why these techniques
2. **Akuisisi & Eksplorasi Dataset**: AOI map, scene table, tide plot, cloud statistics, histograms, spectral signatures, composites
3. **Preprocessing Pipeline**: radiometric scaling, masking, reprojection, resampling (E6), co-registration, denoising (E2), enhancement for display, with a before/after comparison for each
4. **Image Processing & Segmentation**: indices plus feature selection (E1), thresholding (E3), morphology plus sea extraction (E4), boundary extraction (E5), with an effectiveness analysis of each
5. **Representasi & Ekstraksi Fitur**: polyline plus Douglas–Peucker, chain code and histogram, Fourier descriptors and roughness, shape and patch descriptors, interpretation
6. **Analisis Perubahan Garis Pantai**: transects (NSM, SCE, EPR, LRR), EDT/Hausdorff (E7), area loss and gain, transition matrix, per segment and per period
7. **Evaluasi**: confusion matrices, metrics per subclass, shoreline RMSE, Landsat vs S2 (E8), tide sensitivity (E9), uncertainty budget, significance
8. **Analisis Komparatif**: one table covering every experiment, its best technique and the reason, plus the recommended pipeline
9. **Kesimpulan**: direct numeric answers to each rumusan masalah
10. *(Bonus)* RF/SVM classifier (E10) and the Streamlit UI demo
11. **Referensi & Atribusi**

---

## 3. Report outline (provisional: 4–6 pages, Nunito 11, single-spaced, per the 2025/26 format)

| Section | Content | Budget |
|---|---|---|
| Abstrak | Problem, data, method, **key numbers** (m retreat, m/yr, ha lost, accuracy), conclusion. 150–200 words | ¼ p |
| 1. Pendahuluan | Latar belakang (Sayung abrasion, subsidence, the Oct 2026 sea-wall and mangrove programme), rumusan masalah, tujuan, batasan | ½ p |
| 2. Tinjauan Pustaka | Water indices; Otsu; shoreline definition and extraction (Boak & Turner; CoastSat); DSAS metrics; boundary descriptors; Demak and Semarang subsidence context | ½ p |
| 3. Data & Metodologi | AOI map, data table (short version of T1), pipeline diagram, each stage with justification, baseline and evaluation design | 1½ p |
| 4. Hasil & Pembahasan | Follows notebook sections 2–8: key figures F6, F8–F10 and F14, tables T4–T7, uncertainty and discussion (`03` §5) | 2 p |
| 5. Kesimpulan & Saran | Numeric answers, best technique, limitations, future work | ¼ p |
| Referensi | **3–5+ accredited papers**, national or international | ¼ p |

---

## 4. Presentation outlines

### Progress 1 — week 14 (to the asisten), about 5–7 min
1. Problem and measurable questions (1 slide)
2. AOI map with GeoJSON, plus a theme-clash check with the other groups
3. Data: sources, epochs, **scene table**, **tide matching** (the brief's main risk for this theme)
4. Exploration: spectral signatures, histograms, composites 2016 vs 2026
5. First result: MNDWI → Otsu → mask for 2016 and 2026, with a first look at the change
6. Problems found (tambak leakage, clouds, offsets) and the plan for week 15

### Progress 2 — week 15 (to the asisten), about 7–10 min
1. Full pipeline diagram tagged with Sub-CPMK
2. Experiment results so far (E1–E6): which won
3. Shorelines for every epoch, overlaid
4. Preliminary NSM, EPR, LRR and ha lost
5. Baseline status, first confusion matrix and RMSE
6. Remaining work and risks

### Final — week 16 (to the dosen), 10–15 min, every member presents their own part
1. Background and questions (M4) → 2. Data and acquisition (M1) → 3. Preprocessing and segmentation with key experiments (M2) → 4. Representation, chain code, FD and change metrics (M3) → 5. Evaluation, uncertainty and discussion (M4) → 6. Conclusion and future work (M1). Rehearse **twice** with a timer.

---

## 5. Q&A preparation

The old rubric gave the individual grade 40%, and 70% of that was for answering questions. **Every member must be able to answer every question**, not just questions on their own part. Run a mock Q&A on **6 Dec** where members ask each other.

| Likely question | Answer should cover |
|---|---|
| Why MNDWI instead of NDWI? | SWIR is strongly absorbed by water but reflected by soil and built-up areas, and is less affected by turbidity. Back it with the E1 separability numbers |
| How does Otsu work, and when does it fail? | Maximising between-class variance. It fails with unbalanced or unimodal histograms, hence the coastal-buffer Otsu (E3) |
| How did you handle tides? | UTC time → predicted tide → ±0.15 m matching → E_tide = Δh / tan β → E9 sensitivity |
| How do you separate the tambak from the sea? | Erosion + seed component + conditional dilation (E4). Plain reconstruction would re-flood the ponds |
| Could the change come from misregistration? | The phase-correlation shift is X m, far below the measured retreat. Shift theorem: a translation is a linear phase ramp in the Fourier domain |
| What is the difference between EPR and LRR? | EPR uses the 2 end epochs only. LRR fits all epochs and gives a CI, so it is more robust to a single bad scene |
| What does the Fourier descriptor tell you? Why mirror the curve? | Low harmonics hold the overall shape and high harmonics hold the roughness. The DFT assumes a periodic closed curve, so mirroring closes the open shoreline without a jump |
| Chain code: what is it, and how do you make it invariant? | Freeman 8-direction codes. The first difference gives rotation invariance; the minimum-magnitude rotation gives start-point invariance |
| Opening vs closing? | Opening is erosion then dilation and removes small objects. Closing is dilation then erosion and fills small gaps |
| Why not histogram-equalise before thresholding? | It is a non-linear, scene-dependent remap, so thresholds stop being comparable across years. Show the negative example |
| Why not compute everything in GEE? | The brief requires core processing in our own Python. GEE was only used for search and export |
| Can 30 m Landsat measure a change of tens of metres? | Only when the change exceeds the uncertainty. Show the significance %, and compare with Sentinel-2 (E8) |
| L1C vs L2A? | TOA vs BOA (atmospherically corrected) reflectance. A per-scene Otsu reduces the effect, but it remains a limitation |
| How was the baseline made, and how reliable is it? | Stratified random, blind labelling, high-res reference, inter-annotator kappa, plus its limitations |
| Why not Sentinel-1? | Possible future work: it sees through cloud, but speckle and a different geometry would need another pipeline. The theme suggests optical data |

---

## 6. Starter reference list (verify each DOI before citing)

**Methods**
1. Gonzalez, R. C., & Woods, R. E. (2018). *Digital Image Processing* (4th ed.). Pearson.
2. McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features. *International Journal of Remote Sensing*, 17(7), 1425–1432.
3. Xu, H. (2006). Modification of normalised difference water index (NDWI) to enhance open water features in remotely sensed imagery. *International Journal of Remote Sensing*, 27(14), 3025–3033.
4. Feyisa, G. L., Meilby, H., Fensholt, R., & Proud, S. R. (2014). Automated Water Extraction Index: A new technique for surface water mapping using Landsat imagery. *Remote Sensing of Environment*, 140, 23–35.
5. Otsu, N. (1979). A threshold selection method from gray-level histograms. *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1), 62–66.
6. Canny, J. (1986). A computational approach to edge detection. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 8(6), 679–698.
7. Freeman, H. (1961). On the encoding of arbitrary geometric configurations. *IRE Transactions on Electronic Computers*, EC-10(2), 260–268.
8. Zahn, C. T., & Roskies, R. Z. (1972). Fourier descriptors for plane closed curves. *IEEE Transactions on Computers*, C-21(3), 269–281.
9. Kaufman, Y. J., & Remer, L. A. (1994). Detection of forests using mid-IR reflectance: An application for aerosol studies. *IEEE Transactions on Geoscience and Remote Sensing*, 32(3), 672–683. (Source of the M separability index)

**Shoreline extraction and change**
10. Boak, E. H., & Turner, I. L. (2005). Shoreline definition and detection: A review. *Journal of Coastal Research*, 21(4), 688–703.
11. Vos, K., Splinter, K. D., Harley, M. D., Simmons, J. A., & Turner, I. L. (2019). CoastSat: A Google Earth Engine-enabled Python toolkit to extract shorelines from publicly available satellite imagery. *Environmental Modelling & Software*, 122, 104528.
12. Thieler, E. R., Himmelstoss, E. A., Zichichi, J. L., & Ergul, A. (2009). *Digital Shoreline Analysis System (DSAS) version 4.0*. USGS Open-File Report 2008-1278.
13. Bishop-Taylor, R., Nanson, R., Sagar, S., & Lymburner, L. (2021). Mapping Australia's dynamic coastline at mean sea level using three decades of Landsat imagery. *Remote Sensing of Environment*, 267, 112734.

**Study-area context**
14. Abidin, H. Z., Andreas, H., Gumilar, I., Sidiq, T. P., & Fukuda, Y. (2013). Land subsidence in coastal city of Semarang (Indonesia): characteristics, impacts and causes. *Geomatics, Natural Hazards and Risk*, 4(3), 226–240.
15. Chaussard, E., Amelung, F., Abidin, H., & Hong, S.-H. (2013). Sinking cities in Indonesia: ALOS PALSAR detects rapid subsidence due to groundwater and gas extraction. *Remote Sensing of Environment*, 128, 150–161.
16. Marfai, M. A., & King, L. (2008). Coastal flood management in Semarang, Indonesia. *Environmental Geology*, 55(7), 1507–1518.

**Still to find (M4):** 1–2 **SINTA-accredited Indonesian papers** on shoreline change or abrasion in Sayung/Demak, to satisfy the "terakreditasi nasional" requirement and to compare our numbers. Search Garuda (garuda.kemdikbud.go.id), SINTA and Google Scholar for: *"perubahan garis pantai" Sayung Demak Landsat*, *abrasi Timbulsloko*, *shoreline change Demak DSAS*, *Bedono Sayung erosion*. Also cite the brief's Katadata news item (7 Oct 2026) for the sea-wall and mangrove announcement.
