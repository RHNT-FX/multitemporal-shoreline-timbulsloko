# Master Plan — Tugas Besar PCD 2026/2027

**Judul:** Analisis Perubahan Garis Pantai dan Estimasi Kehilangan Daratan Menggunakan Citra Satelit Multitemporal Landsat dan Sentinel-2 di Desa Timbulsloko, Demak (2016–2026)

| Item | Value |
|---|---|
| Course | Pengolahan Citra Digital (3 SKS), Rizky Amelia, S.Si., M.Han. |
| Theme | **#8 Abrasi dan rob pesisir Demak** (Tabel 1 of the brief) |
| Weight | 55% of final grade (UAS replacement) |
| Team | 3–4 people |
| Work weeks | Week 13–15; progress presentations to asisten in **week 14 and week 15** |
| Final | Presentation to dosen in **week 16** |
| Hard deadline | **Monday, 7 December 2026** |
| Repo | `multitemporal-shoreline-timbulsloko` (GitHub `RHNT-FX/...`, currently empty) |
| Tools allowed | Python (NumPy, OpenCV, scikit-image, rasterio) on Colab or a local machine |

Document map (read in this order):

| File | What it covers |
|---|---|
| `00_PLAN_OVERVIEW.md` | (this file) research questions, scope, timeline, roles, risks, checklist |
| `01_DATA_ACQUISITION.md` | AOI, sensors, scene selection, tide matching, download steps, scene table |
| `02_PIPELINE_METHODS.md` | Every processing stage, the parameters to use, the comparisons to run, mapping to Sub-CPMK |
| `03_EVALUATION_ANALYSIS.md` | Baseline labelling protocol, metrics, uncertainty budget, discussion guide |
| `04_DELIVERABLES_STRUCTURE.md` | Repo layout, notebook outline, report and slide outlines, Q&A prep, references |
| `05_STEP_BY_STEP.md` | **The runbook**: every step from today to the final presentation in order, with owner, date, exact actions, acceptance tests and commit messages |
| `repo-skeleton/` | Staging copy of the repo, ready to copy into the GitHub project: AOI + vectors, `params.yaml`, documented `src/shoreline/` stubs with owners, 7 notebook skeletons, CSV templates, baseline protocol |
| `repo-skeleton/AGENTS.md` | Coding rules for every member and every AI assistant: readable names and plain steps over short or clever code (`CLAUDE.md` points to it) |

---

## 1. What the brief requires (and how we satisfy it)

| # | Requirement (from the 2026/27 brief) | Our answer | Where |
|---|---|---|---|
| R1 | One remote-sensing pipeline that answers **one measurable question** about a 2026 Indonesian issue | Shoreline retreat (m, m/yr) and land loss (ha) at Timbulsloko, 2016 to 2026 | §2 |
| R2 | Graded on acquisition, dataset exploration, preprocessing, processing, feature extraction, representation, analysis and discussion | Each one is its own notebook section, with before/after figures | `02`, `04` |
| R3 | Sub-CPMK-7 segmentation, Sub-CPMK-8 feature extraction and selection, Sub-CPMK-9 representation, analysis and communication; preprocessing uses Sub-CPMK 2–6 | Every technique is tagged with its Sub-CPMK | `02` §0 |
| R4 | Theme 8 hint: Landsat 8/9 + Sentinel-2; NDWI/MNDWI; threshold; edge detection; shoreline as contour (chain code, Fourier descriptor); distance between lines | All of these are in the pipeline, and each has a comparison experiment | `02` |
| R5 | Risk named in the brief: shoreline position depends on tide, so record acquisition time and compare similar tide states | Tide lookup for every scene, a tide-matching rule, and a tide term in the uncertainty budget | `01` §4, `03` §4 |
| R6 | Data downloaded **by us** from Copernicus, GEE or USGS EarthExplorer. Kaggle and similar are only allowed as a comparison | Primary data: USGS (Landsat C2 L2) and CDSE or GEE (Sentinel-2) | `01` |
| R7 | GEE may only be used to search scenes and export AOI clips; **core processing must be our own Python** | Export raw bands only. No index or threshold computed in GEE | `01` §5 |
| R8 | AOI no larger than ~20 × 20 km, saved as **GeoJSON** in the repo | ~11 × 12 km box, `data/aoi/aoi_timbulsloko.geojson` (done, in `repo-skeleton/`) | `01` §1 |
| R9 | At least 2 acquisition dates (2 different years) | Minimum 2016 and 2026; target 6 Landsat epochs plus 4–5 Sentinel-2 epochs | `01` §3 |
| R10 | Scene table: mission, product ID, date and time (UTC), processing level, **cloud % within the AOI**, bands, pixel size, CRS | `metadata/scenes.csv`, filled in automatically where possible | `01` §6 |
| R11 | Analysis uses original band values (reflectance). PNG/JPG only for illustration | Reflectance GeoTIFFs. PNGs only for figures | `02` Stage 1 |
| R12 | Baseline of **100–200 labelled points or polygons**, with how they were made and their limitations | 200 stratified points per evaluated epoch plus digitised reference shorelines | `03` §1 |
| R13 | Repo submitted as a Drive folder (README may link it); large content (>100 MB) may go to GitHub | Code on GitHub, raw data on Drive, cross-linked from the README | `04` §1 |
| R14 | Attribution on **every figure** | Text stamped on every figure by a helper in `viz.py` | `01` §8 |
| R15 | ML/DL is optional and only earns extra points | Stretch tier: RF/SVM pixel classifier plus a confusion matrix | §4 |

> The V1 brief says "lihat komponen penilaian", but it **does not include** the rubric or the report format. Until a V2 appears, we follow the 2025/26 brief's format: Colab notebook structure, a 4–6 page PDF report, rubric 60% group (implementation 25, analysis 25, code and documentation 25, report 15, teamwork 10) and 40% individual (presenting 30, answering questions 70). Late penalty there was −5% per day. **Ask the asisten for the 2026/27 rubric.**

---

## 2. Problem statement

**Context (for the Latar Belakang).** The Sayung coast in Demak, which includes Bedono, Timbulsloko and Surodadi, is one of the most severely eroding coasts in Java. Land subsidence, tidal flooding (rob) and the loss of mangrove buffers have turned fish ponds (tambak) and settlements into open sea. On 7 October 2026 the government announced that the 575 km north-coast sea-wall project would start with mangrove planting in Desa Timbulsloko (Katadata, cited in the brief). A measured baseline of how much land was lost over the last decade is therefore timely.

### Rumusan masalah (ready to paste into the report)
1. Berapa jarak (meter) dan laju (m/tahun) mundurnya garis pantai Desa Timbulsloko antara tahun 2016 dan 2026?
2. Berapa luas daratan (hektare) yang hilang, dan yang bertambah, selama periode tersebut, serta bagaimana sebarannya per segmen pantai?
3. Kombinasi indeks air (NDWI, MNDWI, AWEI) dan metode segmentasi mana yang paling akurat untuk mengekstraksi garis pantai di pesisir berlumpur dan bertambak seperti Timbulsloko, diukur terhadap baseline hasil digitasi manual?
4. Seberapa konsisten hasil dari Landsat 8/9 (30 m) dibandingkan Sentinel-2 (10 m), dan bagaimana deskriptor bentuk (kode rantai, deskriptor Fourier) menggambarkan perubahan kompleksitas garis pantai?

### Tujuan
1. Membangun pipeline PCD (pra-pemrosesan, segmentasi, representasi, ekstraksi fitur, analisis) untuk mengekstraksi garis pantai dari citra multitemporal.
2. Mengukur Net Shoreline Movement (NSM), End Point Rate (EPR), Linear Regression Rate (LRR), dan luas kehilangan daratan 2016–2026.
3. Mengevaluasi akurasi segmentasi dan posisi garis pantai terhadap baseline, termasuk analisis ketidakpastian (pasang surut, registrasi, resolusi).

### Batasan
- AOI: the coast of Desa Timbulsloko plus a buffer that takes in the neighbouring Bedono and Surodadi segments for context (about 11 × 12 km).
- Period: 2016–2026, dry-season scenes (May–October).
- The shoreline is the **instantaneous water–land boundary** (waterline) at acquisition time. It is not a tidal-datum shoreline such as MSL or MHW, and we do no field survey.
- "Land" means non-water pixels. Drowned tambak that became open sea counts as land loss. Mangrove canopy counts as land.
- Subsidence is discussed from the literature only and is not measured.

---

## 3. Approach at a glance

```
 ACQUISITION          EXPLORATION        PREPROCESSING                 SEGMENTATION (Sub-CPMK 7)
 USGS / CDSE / GEE -> histograms,     -> DN to reflectance          -> NDWI / MNDWI / AWEI
 + tide lookup        spectral           cloud/shadow mask             feature selection (separability)
 + scene table        signatures,        reproject/resample (warp)     Otsu (own code) vs fixed vs multi-Otsu
                      composites         co-registration (phase        morphology + sea extraction
                                         correlation, FFT)             (connected components, seed)
                                         denoise (median/Gaussian/     Canny / sub-pixel contour
                                         bilateral)
                                         stretch/CLAHE (display only)
                                                     |
                                                     v
 REPRESENTATION & FEATURES (Sub-CPMK 8–9)        CHANGE ANALYSIS                 EVALUATION
 contour -> polyline (Douglas–Peucker)       ->  transects: NSM, EPR, LRR   ->  confusion matrix vs 200 pts
 Freeman chain code + direction histogram        distance transform/Hausdorff   shoreline RMSE vs digitised line
 Fourier descriptors (roughness)                 land loss/gain (ha), patches   Landsat vs S2, tide sensitivity
 area, perimeter, compactness, sinuosity         per-segment maps & charts      uncertainty budget
```

---

## 4. Scope tiers (build MVP first, then widen)

| Tier | Contents | Done by |
|---|---|---|
| **MVP (must have)** | Landsat 2016 + 2026 and Sentinel-2 2016/17 + 2026, scenes chosen with tide matching. Reflectance plus cloud mask. MNDWI → Otsu → morphology → sea extraction → contour. Transects (NSM, EPR), land-loss ha. 200-point baseline for 2026 with a confusion matrix. | Progress 1 (week 14) shows a first version |
| **Target (what we present)** | 6 Landsat epochs (2016, 2018, 2020, 2022, 2024, 2026) plus 4–5 Sentinel-2 epochs. LRR + R². Comparison experiments E1–E9 (`02` §7). Phase-correlation co-registration. Chain code and Fourier descriptors. Distance-transform and Hausdorff check. Baseline for 2016 **and** 2026. Reference shorelines. Uncertainty budget. | Progress 2 (week 15) |
| **Stretch (bonus)** | Random Forest or SVM pixel classifier (sea, tambak, vegetation/mangrove, built-up/bare) with confusion matrix, precision, recall, F1. Streamlit UI (year slider, map overlay, metrics). Hough transform for straight tambak bunds and the sea wall. IHS pan-sharpening of Landsat to 15 m. Annual median composites. | Only if Target is done by 3 Dec |

---

## 5. Timeline

> **Assumed calendar:** week 13 = 16–22 Nov, week 14 = 23–29 Nov, week 15 = 30 Nov–6 Dec, week 16 = 7–11 Dec. Today is **Fri 20 Nov**, which leaves **17 days**. Move the progress dates once the asisten announces them.

| Dates | Phase | Key outputs | Owner |
|---|---|---|---|
| **Fri 20 – Sun 22 Nov** (wk 13) | Kick-off | Theme 8 claimed in class and AOI/period clash checked with other groups. CDSE, USGS ERS and GEE accounts created. AOI GeoJSON committed. Repo skeleton, `requirements.txt` and `README`. Candidate scene list with tide heights. 5–8 papers collected. | All (M1 leads data) |
| **Mon 23 – Wed 25 Nov** | Data and exploration | Every scene downloaded or exported, with `scenes.csv` filled. Exploration notebook (histograms, spectral signatures, composites). `preprocess.py` (scaling, masks, reprojection). | M1, M2 |
| **Thu 26 – Fri 27 Nov** (wk 14) | **Progress 1** | Slides: AOI, scene table, tide matching, exploration, first MNDWI + Otsu mask for 2016 and 2026, problems found | All present |
| **Sat 28 Nov – Tue 1 Dec** | Core pipeline | Segmentation and sea extraction for every epoch. Contours as GeoJSON. Baseline points and reference shorelines digitised. Comparison experiments E1–E6. | M2 (seg), M3 (contours), M4 (baseline) |
| **Wed 2 – Thu 3 Dec** (wk 15) | **Progress 2** + features | Transects (NSM, EPR, LRR), land-loss ha, chain code, Fourier descriptors, confusion matrices, uncertainty. Slides with preliminary numbers. | M3, M4 |
| **Fri 4 – Sun 6 Dec** | Analysis and writing | Comparative analysis and recommendation. Final figures with attribution. Report PDF. Code cleanup, docstrings, README. **Code freeze Sat 5 Dec 22:00**, report frozen Sun 6 Dec. | All (M4 leads report) |
| **Mon 7 Dec** | **Submission** | Drive folder (data, notebook, report) plus the GitHub link | M1 submits |
| **Week 16 (7–11 Dec)** | **Final presentation** | 10–15 min deck. Rehearse twice. Each member can explain **every** stage, since the individual grade leans on Q&A. | All |

Daily: a 15-minute stand-up in the group chat (done, next, blocked). Every member commits under their own GitHub account, because contribution history is graded.

---

## 6. Roles (adjust to the real team; with 3 people, merge M4 into M3)

| Role | Owns | Also helps with |
|---|---|---|
| **M1 – Data lead** | AOI, accounts, scene search, tide lookup, downloads and exports, `scenes.csv`, I/O and reprojection code, Drive structure | Exploration notebook, final submission |
| **M2 – Segmentation lead** | Preprocessing filters, water indices, feature selection, Otsu (own code), morphology, sea extraction, Canny and contours, experiments E1–E6 | Optional ML classifier |
| **M3 – Representation and change lead** | Polyline conversion, chain code, Fourier descriptors, shape descriptors, transects, NSM/EPR/LRR, distance transform and Hausdorff, area change, maps and charts | Optional Streamlit UI |
| **M4 – Evaluation and report lead** | Baseline protocol and labels (QGIS), confusion matrices, shoreline RMSE, uncertainty budget, report, slides, references | Literature review, Q&A prep |

---

## 7. Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| **Tide differences between scenes** | On a mudflat with a slope of about 1:100–1:1000, a 10 cm tide difference moves the waterline 10–100 m | Choose scenes within ±0.15 m predicted tide of each other, report the tide per scene, add a tide term to the uncertainty, and run a sensitivity experiment (E9) |
| **Clouds** (wet season Nov–Apr) | Gaps or no usable 2026 scene | Use dry-season scenes (May–Oct 2026 are already in the archive). Keep 2–3 backup dates per epoch. Compute cloud % within the AOI, not the scene-wide figure |
| **Tambak ponds read as sea** | Water mask joins the ponds to the sea, inflating land loss | Sea extraction by a morphological opening plus connected component from an offshore seed (`02` §3.3), checked against high-res imagery |
| **Turbid coastal water / wet mudflat** | NDWI fails, threshold biased | Prefer MNDWI. Compute Otsu on a coastal buffer so the histogram is bimodal. Compare indices with a separability score |
| **Sentinel-2 2016 is only L1C (TOA)**; L2A starts in 2017–2018 | Radiometry differs between epochs | Otsu is computed per scene, so it adapts. Use Landsat L2 as the consistent long series and Sentinel-2 for detail. Document the difference |
| **Sentinel-2 processing baseline 04.00** (from 25 Jan 2022) adds a −1000 DN offset | Wrong reflectance from 2022 onwards | Apply `BOA_ADD_OFFSET`, or use GEE `S2_SR_HARMONIZED`. Verify that the water-pixel reflectance is plausible |
| Misregistration between epochs or sensors | False change of 10–30 m | Phase-correlation check. If the shift exceeds 0.5 px, correct it or report it |
| GEE quota or account setup delays | Slow start | CDSE Browser and USGS EE do not need GEE. Have one member set up GEE early as a fallback |
| Time (17 days) | Unfinished Target tier | MVP by 27 Nov. Stretch items only after 3 Dec |
| Uneven contribution | Teamwork score, −10% penalty in the old brief | Ownership table above, commits per member, `CONTRIBUTIONS.md` log |

---

## 8. Deliverables checklist

- [ ] `data/aoi/aoi_timbulsloko.geojson` (EPSG:4326)
- [ ] `metadata/scenes.csv`, every column the brief lists, for every scene used
- [ ] `data/baseline/` with labelled points (≥100–200), reference shorelines, and `BASELINE_PROTOCOL.md` describing method and limitations
- [ ] Notebook(s) runnable from start to finish on Colab, with before/after figures for every technique
- [ ] `src/` package with docstrings, plus `requirements.txt` and `README.md` (how to run, Drive link)
- [ ] Output vectors (shorelines per epoch, transects, loss polygons) as GeoJSON, plus result tables as CSV
- [ ] Every figure carries its attribution line(s)
- [ ] Report PDF (4–6 pages unless V2 says otherwise)
- [ ] Slides: progress 1, progress 2, final
- [ ] `CONTRIBUTIONS.md` and a commit history from every member
- [ ] Optional: classifier section, Streamlit app

## 9. Open questions to ask the asisten or dosen this week
1. Is there a 2026/27 rubric or report template (page limit, font)? The V1 brief points to "komponen penilaian", which is missing.
2. Exact dates and length of the week-14 and week-15 progress presentations.
3. Is Sentinel-2 **L1C** acceptable for 2016, since L2A does not exist yet for that year?
4. Attribution wording when the data spans 2016–2026: keep "Contains modified Copernicus Sentinel data 2026" verbatim, or use the year range?
5. Submission format: is a Drive folder the main deliverable and GitHub optional?
6. Is a second group in our class taking theme 8? If so, agree on a different AOI or period.
