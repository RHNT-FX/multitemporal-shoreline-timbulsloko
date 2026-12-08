# 03 — Baseline, Evaluation and Analysis Plan

Owner: **M4** (with M2 and M3 for the metrics code). Baseline labelling runs **28 Nov – 1 Dec**, in parallel with segmentation.

The brief requires a baseline of 100–200 labelled points or polygons from visual interpretation or manual digitisation, a description of how it was made, and its limitations.

---

## 1. Baseline protocol (written up as `data/baseline/BASELINE_PROTOCOL.md`)

### 1a. Labelled points: evaluates water/land segmentation
| Item | Decision |
|---|---|
| Epochs | **2026** (MVP) and **2016** (Target); optionally 2020 |
| Count | **200 points per epoch** |
| Sampling design | Stratified random. **160 points in the coastal zone**, a buffer of about ±1.5 km around the 2016–2026 shoreline envelope, where errors actually happen. **40 points elsewhere** in the AOI. Within each zone, aim for about 50/50 water and land using a draft mask as the stratum (standard stratified sampling). Use QGIS *Random points inside polygons* with a minimum spacing of 30 m |
| Blind labelling | The annotator **does not see** the algorithm's mask. Hide that layer while labelling |
| Label sources | (1) Same-date Sentinel-2 or Landsat true, false and SWIR composites, stretched or CLAHE-enhanced for viewing. (2) High-res **Google Earth Pro historical imagery** or **Esri World Imagery Wayback** from the nearest date. Record the source and its date for every point |
| Fields | `id, year, label {water, land}, subclass {open_sea, tambak, mangrove, mudflat, built, other}, confidence {1, 2, 3}, source, source_date, annotator` |
| Ambiguous pixels | Mixed or unclear pixels get `confidence = 1`. Report the metrics both with and without them |
| Inter-annotator check | Two members label the **same 50 points** independently. Report **Cohen's kappa** between them as a reliability statement |
| Files | `data/baseline/points_2026.geojson`, `points_2016.geojson` |

### 1b. Reference shorelines: evaluates shoreline position
- Digitise the sea–land boundary by hand in QGIS at about 1:5 000, on the **same-date Sentinel-2 image** for 2016 and 2026, covering at least the Timbulsloko segment. Where available, check it against a near-date high-res image.
- Files: `data/baseline/ref_shoreline_2016.geojson`, `ref_shoreline_2026.geojson`.

### 1c. Training polygons: for feature selection and the optional classifier
These are kept **separate** from the evaluation points to avoid leakage. Use 10–20 small polygons per class per epoch, saved as `data/baseline/train_polygons_{year}.geojson`.

### 1d. Limitations to state in the report
- Visual interpretation is subjective, which the inter-annotator kappa quantifies.
- High-res imagery dates and tide states differ from the satellite scene.
- Mixed pixels at 10 m and especially 30 m. A point can be correct on the ground but sit in a mixed pixel.
- High-res imagery from 2016 may be sparse over the AOI.
- There is no field survey, so the baseline is itself an interpretation, not ground truth.

---

## 2. Segmentation accuracy (point-based)

For each scene and method, take the pixel that contains each baseline point (use the Landsat pixel for Landsat). Water is the positive class.

| Metric | Formula |
|---|---|
| Confusion matrix | TP, FP, FN, TN |
| Overall accuracy | (TP + TN) / N, with a 95% CI of ± 1.96·√(p(1−p)/N), about ±3–4% for N = 200 |
| Precision (user's accuracy, water) | TP / (TP + FP) |
| Recall (producer's accuracy, water) | TP / (TP + FN) |
| F1 | 2PR / (P + R) |
| Cohen's kappa | (p_o − p_e) / (1 − p_e) |

Report these for every variant in experiments E1–E6 and E10, and a breakdown **by subclass** (which subclasses fail: tambak? wet mud?). The subclass breakdown is the most useful analysis output.

## 3. Shoreline positional accuracy (line-based)

Along each transect, compare the extracted shoreline with the reference shoreline:
- **Bias** (mean signed distance; positive = extracted line is seaward)
- **MAE**, **RMSE**, **P95** of the absolute distance
- The same numbers via EDT sampling (`02` §5.2) as a cross-check

Used in E2, E5, E6 and E8, and as `E_pos` in the uncertainty budget.

---

## 4. Uncertainty budget (per shoreline, combined in quadrature, DSAS-style)

| Term | Source | How to get it |
|---|---|---|
| `E_pos` | Shoreline extraction and positional error | **Measured RMSE** against the reference shoreline (§3). If there is no reference for an epoch, use half a pixel (5 m S2, 15 m Landsat) or the RMSE from a similar epoch |
| `E_reg` | Co-registration residual | Phase-correlation shift after correction (`02` stage 1.5), in metres |
| `E_tide` | Tide difference from the reference level | \|Δh\| / tan β, where tan β comes from **E9** (tan β ≈ Δh / Δx between two same-season scenes at different tides) or from the literature for the Demak mudflats |
| `E_ref` | Digitising error of the reference line | About 0.5 px; only used when the line is the reference |

- **Shoreline uncertainty**: E = √(E_pos² + E_reg² + E_tide²).
- **Rate uncertainty**: U_EPR = √(E_t0² + E_t1²) / Δt. LRR uses the regression's standard error and 95% CI.
- **Area uncertainty**: about shoreline length × E, the area of a buffer of half-width E around the line. Report it as ± ha.
- **Significance**: a transect's change counts as real when |NSM| > √(E_t0² + E_t1²). Report the **% of transects with significant retreat**.

---

## 5. Analysis and discussion guide (what the report must say)

1. **Magnitude.** How many metres has the Timbulsloko shoreline retreated (mean, median, max NSM) and at what rate (EPR, LRR ± CI)? How many hectares were lost, and what is the net change? How does Timbulsloko compare with the Bedono and Surodadi segments?
2. **Spatial pattern.** Which stretches retreated most? Is there any accretion, for example behind mangrove belts or where former coastal-protection structures stood? Show the NDVI or mangrove presence next to the EPR. The literature mentions "Building with Nature" permeable structures in Demak; verify whether any were in our AOI before discussing them.
3. **Temporal pattern.** Is the loss steady or accelerating? Compare the per-period area loss and per-period EPR with the overall LRR.
4. **Drivers, from the literature.** These are hypotheses, not measurements: land subsidence (Abidin et al. 2013; Chaussard et al. 2013), mangrove loss from tambak conversion, wave exposure, and rob. Our images show the *effect* (land becoming sea), not the cause.
5. **Method.** Summarise E1–E10: which index, filter, threshold, sea-extraction radius and boundary method won, and **why**, in terms of spectral behaviour of turbid water, wet mud, mixed pixels and pond bunds. Show the failure cases with crops.
6. **Sensor.** What does Landsat (30 m) miss or overstate compared with Sentinel-2 (10 m)? Is Landsat good enough for decadal rates?
7. **Uncertainty and limitations.** Tide, an instantaneous waterline rather than a datum shoreline, mixed pixels, L1C (2016) vs L2A, subjective baseline, no field validation, and few epochs.
8. **Relevance.** The October 2026 sea-wall and mangrove programme starts at Timbulsloko. Our 2016–2026 numbers give a pre-intervention baseline that the same pipeline could monitor in later years.
9. **Future work.** Sentinel-1 SAR for cloud-free dates; a tide-corrected datum shoreline using all available scenes; denser time series; deep-learning segmentation; InSAR subsidence alongside shoreline change.

---

## 6. Figures and tables for the results (shared by notebook, report and slides)

| ID | Figure | Stage |
|---|---|---|
| F1 | Location and AOI map with village boundary and transect segments | 0 |
| F2 | Tide curves with the overpass times marked | 0 |
| F3 | Spectral signatures of the 7 surface types | 0 |
| F4 | Preprocessing before/after: DN vs reflectance, cloud mask, 20→10 m resampling crop | 1 |
| F5 | Index maps (NDWI, MNDWI, AWEI) with class histograms and Otsu threshold | 2–3 |
| F6 | Segmentation steps: W → cleaned → eroded → seed component → Sea | 3 |
| F7 | Boundary comparison zoom: pixel, sub-pixel, Canny, reference | 3 |
| F8 | All shorelines (2016→2026) overlaid on the 2026 image | 4 |
| F9 | Transect map coloured by EPR, plus the alongshore NSM profile | 5 |
| F10 | Change map (loss, gain, stable) with ha totals | 5 |
| F11 | Cumulative land-loss chart over time | 5 |
| F12 | Chain-code direction histograms 2016 vs 2026 | 4 |
| F13 | Fourier-descriptor reconstruction (K = 4…32) and roughness per year | 4 |
| F14 | Confusion matrices for the best and the baseline method | eval |
| F15 | Landsat vs Sentinel-2 shoreline comparison | E8 |

| ID | Table |
|---|---|
| T1 | Scene metadata (`scenes.csv`) |
| T2 | Separability (M, Fisher) per feature |
| T3 | Threshold value per scene and method |
| T4 | Experiment summary E1–E10 with the winner of each |
| T5 | Accuracy metrics (OA, P, R, F1, kappa) per method and epoch |
| T6 | NSM, EPR, LRR summary per segment |
| T7 | Land loss, gain and net (ha) per period |
| T8 | Uncertainty budget per shoreline |

Every figure carries the attribution line or lines (`viz.add_attribution`).
