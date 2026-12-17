# 02 — Processing Pipeline and Methods

Owners: **M2** (stages 1–3), **M3** (stages 4–5). Every technique below lists the **why**, the **parameters**, the **output**, and the **comparison** it feeds. The old rubric rewards "5+ techniques, implemented correctly", before/after figures, and a justified choice of the best technique.

Rule of thumb: implement the key algorithms **ourselves in NumPy** (Otsu, chain code, Fourier descriptors, transects, metrics) and **check them against the library version** (scikit-image or OpenCV). This shows understanding, which helps in Q&A, while staying correct.

---

## 0. Mapping to Sub-CPMK

Sub-CPMK 2 (spatial enhancement) and 3 (frequency domain) are confirmed by this semester's practicum modules. The labels for 4–6 follow the course RPS order and should be confirmed against the 2026/27 RPS.

| Sub-CPMK | Topic | Where it appears in our pipeline |
|---|---|---|
| 2 | Spatial enhancement: intensity transforms, histogram equalisation, spatial filtering | Percentile stretch, HE/CLAHE for display and labelling; Gaussian, median and bilateral denoising of the index image (E2) |
| 3 | Frequency domain: DFT, filtering (+ Hough in the RPS) | FFT low-pass vs spatial Gaussian (E2); **phase-correlation co-registration** (Fourier shift theorem); stretch: Hough for straight bunds and the sea wall |
| 4 (likely) | Colour image processing, pseudo-colour | True and false colour composites, SWIR composite, pseudo-colour index maps; stretch: IHS pan-sharpening |
| 5 (likely) | Restoration, registration, warping, zooming | Reprojection to one grid (warping), 20→10 m resampling comparison (zooming, E6), co-registration |
| 6 (likely) | Morphology | Opening and closing, small-object and hole removal, sea extraction by erosion, component and conditional dilation (E4), distance transform |
| **7** | **Segmentation** | Thresholding (Otsu own code, multi-Otsu, hysteresis), region growing and connected components, edge detection (Canny, Sobel), sub-pixel contour (E3, E5) |
| **8** | **Feature extraction and selection** | Spectral indices plus **separability-based selection** (E1); shape descriptors (area, perimeter, compactness, sinuosity); chain-code histogram; Fourier descriptors |
| **9** | **Representation, analysis, communication** | Chain code, polygon approximation, FD reconstruction; transects (NSM, EPR, LRR); change maps; evaluation; report and presentation |

---

## Stage 0 — Dataset exploration (graded item: "eksplorasi dataset")

Notebook section output, one subsection per item:
1. **AOI map** with the scene footprints, plus a table rendered from `scenes.csv`.
2. **Tide plot**: tide curve per acquisition day with the overpass time marked, and a bar chart of `tide_m` per scene.
3. **Cloud statistics**: `cloud_aoi_pct` per scene and the cloud masks shown.
4. **Band statistics and histograms** (reflectance) per band per scene, with valid-pixel counts.
5. **Spectral signatures**: mean ± std reflectance per band for hand-picked sample pixels of **open sea, turbid nearshore water, tambak water, wet mudflat, mangrove, settlement/road, agriculture**. This plot explains why MNDWI should beat NDWI on turbid water and wet mud.
6. **Composites** for visual orientation: true colour, NIR false colour, SWIR composite, for 2016 and 2026 side by side.

---

## Stage 1 — Preprocessing (Sub-CPMK 2–6)

| Step | Technique | Parameters / detail | Output | Before/after figure |
|---|---|---|---|---|
| 1.1 | **Radiometric scaling** | Landsat C2 L2: ρ = DN·0.0000275 − 0.2, clip [0, 1]. S2 L2A: ρ = (DN + BOA_ADD_OFFSET)/10000, where the offset is −1000 for baseline ≥ 04.00 and 0 before. S2 L1C: the same idea with RADIO_ADD_OFFSET. Check whether a CDSE float export is already reflectance | `interim/*_refl.tif` (float32) | Histogram of DN vs reflectance |
| 1.2 | **Cloud, shadow and nodata mask** | Landsat `QA_PIXEL` bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 shadow. S2 `SCL` classes 0, 1, 3, 8, 9, 10 → invalid. S2 L1C 2016: QA60 or s2cloudless probability > 0.4. Dilate the mask by 1–2 px | `valid` boolean mask; `cloud_aoi_pct` | RGB with the mask overlay |
| 1.3 | **Reprojection and common grid** (warping) | All rasters to EPSG:32749 on an aligned grid: 10 m for S2, 30 m for Landsat (native). Use `rasterio.warp.reproject`. Snap to a common origin so pixels align across epochs | Aligned stacks | Overlay of grids |
| 1.4 | **Resampling SWIR 20 → 10 m** (zooming) | Nearest vs bilinear vs bicubic for B11 and B12 → **E6** | MNDWI at 10 m | Zoomed crop of the three methods |
| 1.5 | **Co-registration check** (frequency domain) | `skimage.registration.phase_cross_correlation(ref, mov, upsample_factor=10)` on the NIR band, or its gradient magnitude, over a **stable inland window** (roads, villages; not the eroding coast). Also implement it from the FFT ourselves (normalised cross-power spectrum → inverse FFT → peak). If the shift exceeds 0.5 px, correct it with `scipy.ndimage.shift`; report the shift in metres either way | Shift table (dx, dy, m) per epoch; feeds the uncertainty budget | Cross-power spectrum peak; difference image before/after |
| 1.6 | **Denoising the index image** | None / Gaussian σ = 1 / median 3×3 / bilateral (d = 5) / **FFT Gaussian low-pass** (the same σ in the frequency domain, showing equivalence) → **E2** | Smoothed index | Zoom on the noisy mudflat |
| 1.7 | **Contrast enhancement — display and labelling only** | 2–98% percentile stretch, histogram equalisation (implemented with our own CDF code), CLAHE (clip 2.0, 8×8 tiles) on composites | PNG previews for figures and for baseline labelling | Histograms before/after |
| 1.8 | **Colour representation** | True colour (R-G-B), NIR false colour, SWIR composite (SWIR1-NIR-Green), pseudo-colour MNDWI (diverging colormap centred at the threshold) | Figures | — |

> **Analysis point for the report.** Enhancement (1.7) is applied **only to visual products**. HE and CLAHE remap values non-linearly and differently per scene, so thresholding an equalised image is not comparable across years. Show it once as a negative example: the Otsu threshold and shoreline shift when computed on an equalised image.

---

## Stage 2 — Water indices and feature selection (Sub-CPMK 8)

| Index | Formula (Landsat bands / S2 bands) | Note |
|---|---|---|
| NDWI (McFeeters 1996) | (G − NIR)/(G + NIR) → (B3 − B5)/(…) / (B3 − B8)/(…) | Native 10 m on S2; weak on turbid water |
| **MNDWI** (Xu 2006) | (G − SWIR1)/(G + SWIR1) → (B3 − B6) / (B3 − B11) | Suppresses built-up and soil; SWIR is 20 m on S2 |
| AWEI_nsh (Feyisa 2014) | 4(G − SWIR1) − (0.25·NIR + 2.75·SWIR2) | Built for shadow-free scenes |
| AWEI_sh | B + 2.5G − 1.5(NIR + SWIR1) − 0.25·SWIR2 | Shadow-robust variant |
| NDVI | (NIR − R)/(NIR + R) | Auxiliary: flags mangrove and vegetation for the discussion and the optional classifier |

Do not confuse McFeeters NDWI with Gao's 1996 NIR–SWIR "NDWI", which measures vegetation water content.

**Feature selection (E1).** Use **training polygons** digitised separately from the evaluation baseline: about 10–20 small polygons per class (water, land) per evaluated epoch. For every candidate feature (each band, NDWI, MNDWI, AWEI_nsh, AWEI_sh), compute
- the separability index **M = |μ_w − μ_l| / (σ_w + σ_l)** (Kaufman & Remer 1994; M > 1 means good separation), and
- the Fisher ratio (μ_w − μ_l)² / (σ_w² + σ_l²).

Rank the features and pick the main index for the pipeline. MNDWI is expected to win, but **let the numbers decide**. Plot the class histograms for each index.

---

## Stage 3 — Segmentation (Sub-CPMK 7)

### 3.1 Thresholding → water mask `W`
- **Otsu, own implementation**: 256-bin histogram of valid index values, maximise the between-class variance σ_B²(k) = [μ_T·ω(k) − μ(k)]² / [ω(k)(1 − ω(k))]. Assert the result is within one bin of `skimage.filters.threshold_otsu`.
- **Variants (E3):** fixed 0; global Otsu; **coastal-buffer Otsu**, computed only inside a buffer of about 1–1.5 km around a first-pass shoreline so the histogram is balanced and bimodal (the CoastSat idea); **multi-Otsu (3 classes)** for water / wet mud or mixed / land; **hysteresis** (`apply_hysteresis_threshold`, low and high around Otsu).
- Report the threshold value per scene. The table makes a nice figure because it shows how the threshold drifts between years and sensors.

### 3.2 Morphological cleaning (Sub-CPMK 6)
- Opening with `disk(1)` removes isolated water speckles. Closing with `disk(1)` closes one-pixel gaps.
- `remove_small_objects` and `remove_small_holes`: minimum about **10 px** on S2 (0.1 ha) and about **3 px** on Landsat (0.27 ha). Justify the choice from the pixel area.

### 3.3 Sea extraction: separating the sea from tambak ponds (key step)
Thin pond bunds (1–3 m) are not resolved at 10–30 m, so ponds can connect to the sea through mixed pixels.
1. **Seed**: a fixed offshore point that is open sea in every epoch, stored in `config`.
2. `E = erosion(W, disk(r))` cuts connections narrower than about 2r + 1 px.
3. Label `E` with 8-connectivity and keep the component `S0` that contains the seed.
4. `Sea = dilation(S0, disk(r)) ∧ W` restores the sea's own edge without re-flooding cut-off ponds. Plain morphological reconstruction would re-flood them, which is worth explaining in the report.
5. `Land = valid ∧ ¬Sea`. Inland ponds and tambak count as land (non-sea) by our definition.
6. **E4**: r ∈ {0, 1, 2, 3}. For each, measure F1 against the baseline and the "leaked sea" area inland of the reference shoreline. Inspect the result over Sentinel-2 and Google Earth imagery.

Alternative to compare: **region growing** (own BFS flood fill) from the seed with a tolerance rule (index > T_low and neighbour difference < τ). It behaves much like hysteresis; discuss the similarity.

### 3.4 Boundary and edge extraction
- **Pixel boundary**: the edge of the `Sea` mask (`find_boundaries`, or `cv2.findContours` with `CHAIN_APPROX_NONE`, which also feeds the chain code).
- **Sub-pixel contour**: `skimage.measure.find_contours(index_smoothed, level=T)`, restricted to the band within ±2 px of the Sea boundary. This keeps the coastline and drops pond edges.
- **Canny** on the smoothed index (σ ∈ {1, 2, 3}, hysteresis thresholds from gradient-magnitude percentiles), plus a Sobel magnitude map for illustration. Canny also fires on pond bunds, so we only keep edges within 2 px of the Sea boundary.
- **E5**: compare the three boundaries against the digitised reference shoreline (mean distance and RMSE).
- Remove contour pieces that touch the AOI edge or the cloud mask. Keep the longest continuous coastline segment(s).

---

## Stage 4 — Representation and description (Sub-CPMK 8–9)

| Step | Technique | Detail | Output and interpretation |
|---|---|---|---|
| 4.1 | **Pixel → map coordinates** | Apply the raster affine transform to (row, col) contour points, giving a `shapely.LineString` in EPSG:32749 | `outputs/vectors/shoreline_{sensor}_{year}.geojson` |
| 4.2 | **Polygon approximation (Douglas–Peucker)** | `cv2.approxPolyDP` or `shapely.simplify`, ε ∈ {0.5, 1, 2} px | Plot of vertex count vs ε and error; ε = 0.5 px used for transects |
| 4.3 | **Freeman 8-direction chain code** (own code) | From the pixel boundary sequence. Also the first difference (rotation invariant) and the minimum-magnitude rotation (start-point invariant) to demonstrate normalisation | **Direction histogram** per year shows the dominant coast orientation. **Entropy** of the histogram measures irregularity, expected to rise as the tambak coast fragments. Chain-code length (√2 for diagonals) × pixel size gives a perimeter estimate |
| 4.4 | **Fourier descriptors** (own code, `np.fft`) | Clip each year's shoreline to the **same alongshore window** (between two fixed transects). Resample to N = 512 points by arc length, as complex z = x + iy. The open curve is closed by mirroring (z followed by reversed z) so the DFT is valid. Normalise: drop a₀ (translation), divide by |a₁| (scale), use magnitudes (rotation and start point) | Reconstruction with K = 4, 8, 16, 32 harmonics (figure). **Roughness index** = 1 − (energy in the first K harmonics / total energy), compared per year. Euclidean distance between FD vectors as a "shape change" score |
| 4.5 | **Shape and region descriptors** | Land and sea area, shoreline length, **sinuosity** (path length / endpoint distance in the same window), compactness 4πA/P² of land patches; optional box-counting fractal dimension | Table per epoch |
| 4.6 | **Loss-patch descriptors** | Label the `loss` mask (stage 5.3) and compute `regionprops` per patch: area (ha), perimeter, eccentricity, orientation, major-axis length | Number of separate erosion patches and their size distribution. Do the patches elongate along the coast? |
| 4.7 | (stretch) Skeleton or medial axis of the eroded land strip; Hough lines for bunds and the sea wall | — | — |

---

## Stage 5 — Change quantification ("jarak antargaris" plus area)

### 5.1 Transect method (DSAS-style), primary metric
1. **Baseline**: a smooth line drawn in QGIS **landward** of every shoreline, roughly parallel to the 2016 coast, saved as `data/vectors/baseline.geojson`. Fallback: smooth the 2016 shoreline heavily and offset it 1–2 km inland with `shapely.offset_curve`.
2. **Transects**: every **50 m** along the baseline, perpendicular to it, about 3–4 km long and pointing seaward. Number them and tag each with a segment name (Bedono / Timbulsloko / Surodadi).
3. **Intersections**: for each epoch, the distance d from the baseline to the shoreline along each transect. If there are several crossings, use the **most seaward** one and flag the transect.
4. Metrics per transect, with negative values meaning landward retreat:
   - **NSM** = d₂₀₂₆ − d₂₀₁₆ (m)
   - **SCE** = max d − min d over all epochs (m)
   - **EPR** = NSM / Δt (m/yr), with Δt in decimal years from the actual dates
   - **LRR** = OLS slope of d vs t over all epochs (m/yr), with R², standard error and 95% CI. This needs at least 3 epochs; we target 6
5. Summaries: mean, median, max retreat, and % of transects retreating, for the whole AOI and **for Timbulsloko alone**.
6. Figures: transect map coloured by EPR, an alongshore NSM profile, and d(t) scatter plots with the LRR line for selected transects.

### 5.2 Distance-transform and Hausdorff check (E7)
- Rasterise shoreline t₀ and run `scipy.ndimage.distance_transform_edt` on it, multiplied by pixel size. Sample the EDT at the vertices of shoreline t₁ to get the distribution of displacement (mean, median, P95).
- Sign the displacement with the t₀ land mask: a t₁ vertex lying on t₀ land means retreat.
- **Hausdorff distance** (`skimage.metrics.hausdorff_distance`, or our own max-min) gives the worst-case displacement.
- Compare with the transect statistics. They should agree on mean retreat; discuss where they don't, such as complex shapes and multiple crossings.

### 5.3 Area change (answers "berapa hektare daratan yang hilang")
- `loss = Land_t0 ∧ Sea_t1 ∧ valid_both`; `gain = Sea_t0 ∧ Land_t1 ∧ valid_both`.
- Area (ha) = n_px × pixel area / 10 000. One S2 pixel is 0.01 ha and one Landsat pixel is 0.09 ha.
- Outputs:
  - loss, gain and net per period (2016→18, 18→20, …) and cumulative 2016→2026
  - a **transition matrix** (land/sea × land/sea)
  - a cumulative land-loss chart over time
  - a change map (loss in red, gain in blue, stable land and stable sea muted)
- Cross-check with the polygon method: the area between the 2016 and 2026 shorelines via `shapely.ops.polygonize`.
- Report the result for Timbulsloko village (if the boundary is available) and for the whole AOI.

### 5.4 Cross-sensor consistency (E8)
On the near-same-date Landsat/S2 pair: mean offset between the two shorelines, difference in area, and a scatter of NSM per transect for each sensor's 2016→2026 result.

---

## Stage 6 (stretch, bonus) — Classifier and UI
- **Pixel classifier**: Random Forest and/or SVM (scikit-learn) on per-pixel features: bands, NDWI, MNDWI, AWEI, NDVI, and optionally GLCM texture (contrast, homogeneity from `skimage.feature.graycomatrix` in a 7×7 window). Classes are sea, tambak/inland water, vegetation/mangrove, built-up/bare/mud. Train on the training polygons and **test on the baseline points**, with a spatial split to avoid leakage. Report the confusion matrix, accuracy, precision, recall and F1, and compare with threshold-based segmentation (**E10**).
- **UI**: a Streamlit app that loads processed GeoTIFFs and shorelines, with a year slider, before/after swipe, the transect EPR map and a metrics table.

---

## 7. Comparison experiments (the core of "analisis komparatif")

| ID | Question | Variants | Metric(s) | Owner |
|---|---|---|---|---|
| E1 | Which feature separates water from land best? | Bands, NDWI, MNDWI, AWEI_nsh, AWEI_sh | M index, Fisher ratio, F1 after Otsu | M2 |
| E2 | Does denoising help, and which filter? | None, Gaussian, median, bilateral, FFT-LPF | Small-component count, shoreline sinuosity, F1, shoreline RMSE | M2 |
| E3 | Which threshold rule? | Fixed 0, global Otsu, buffer Otsu, multi-Otsu, hysteresis | Threshold value per scene, F1, kappa | M2 |
| E4 | How to separate sea from tambak? | Erosion radius r = 0, 1, 2, 3 (+ region growing) | F1, leaked-sea area | M2 |
| E5 | Which boundary is most accurate? | Pixel boundary, sub-pixel contour, Canny | Mean distance and RMSE to the reference shoreline | M3 |
| E6 | Does SWIR resampling matter? | Nearest, bilinear, bicubic; MNDWI (20→10) vs NDWI (10 native) | Shoreline RMSE, F1 | M2 |
| E7 | Do the distance methods agree? | Transects vs EDT vs Hausdorff | Mean and P95 displacement | M3 |
| E8 | Landsat vs Sentinel-2? | Near-same-date pair; 2016→2026 results | Offset (m), Δarea (ha), NSM correlation | M3 |
| E9 | How sensitive is the result to tide? | Same-year scenes at different tides | Shoreline shift (m) per cm of tide, giving an implied slope | M4 |
| E10 | (bonus) Threshold vs ML? | Otsu pipeline vs RF/SVM | Confusion-matrix metrics | M2 |

The final section, "Rekomendasi teknik terbaik", picks the winner of each experiment and explains why, with a single summary table.

---

## 8. Code layout (`src/shoreline/`)

| Module | Main functions |
|---|---|
| `config.py` | Paths (Drive and local), AOI path, CRS, seed point, all parameters in one dict (thresholds, radii, ε, transect spacing) |
| `io.py` | `read_stack`, `clip_to_aoi`, `write_geotiff`, `load_scenes_table`, `compute_aoi_cloud_pct` |
| `radiometry.py` | `landsat_to_reflectance`, `s2_offset_for_baseline`, `s2_to_reflectance`, `landsat_qa_mask`, `s2_scl_mask`, `dilate_mask` |
| `geometry.py` | `reproject_to_grid`, `resample`, `phase_correlation` (own), `apply_shift` |
| `enhance.py` | `percentile_stretch`, `hist_equalize` (own), `clahe`, `denoise`, `fft_lowpass` (own) |
| `indices.py` | `normalized_difference`, `ndwi`, `mndwi`, `awei_nsh`, `awei_sh`, `ndvi`, `separability_m`, `fisher_ratio` |
| `segment.py` | `otsu` (own), `threshold`, `clean_mask`, `extract_sea(water_mask, seed_row, seed_col, erosion_radius)`, `region_grow` (own) |
| `contour.py` | `pixel_boundary`, `subpixel_shoreline`, `canny_boundary`, `to_linestring`, `simplify` |
| `descriptors.py` | `freeman_chain_code`, `chain_first_difference`, `chain_min_rotation`, `chain_histogram`, `chain_length`, `resample_curve`, `fourier_descriptors`, `reconstruct_fd`, `fd_roughness`, `shape_metrics`, `patch_props` |
| `change.py` | `make_transects`, `intersect_transects`, `change_metrics` (NSM, SCE, EPR, LRR), `edt_displacement`, `hausdorff`, `area_change` (includes the transition matrix) |
| `evaluate.py` | `confusion`, `classification_metrics`, `cohen_kappa`, `shoreline_errors`, `tide_error`, `uncertainty_budget`, `epr_uncertainty`, `significant_change` |
| `viz.py` | `add_attribution` (called by everything), `show_rgb`, `before_after`, `change_map`, `transect_map`, `save_figure` |

The coding style for all of these is set in `AGENTS.md` at the repository root: readable names and plain steps over short code.

`requirements.txt` (pin versions after the first working Colab run): `numpy`, `scipy`, `rasterio`, `geopandas`, `shapely>=2`, `scikit-image`, `opencv-python-headless`, `matplotlib`, `pandas`, `pyproj`, plus optional `earthengine-api`, `pyTMD`, `scikit-learn`, `streamlit`.
