# Multitemporal Shoreline Change — Desa Timbulsloko, Demak (2016–2026)

**Analisis Perubahan Garis Pantai dan Estimasi Kehilangan Daratan Menggunakan Citra Satelit Multitemporal Landsat dan Sentinel-2 di Desa Timbulsloko, Demak (2016–2026)**

Tugas Besar Pengolahan Citra Digital, Semester Gasal 2026/2027, Program Studi Informatika, Institut Teknologi Kalimantan.

> **Results:** [submission notebook](notebooks/Tubes_PCD_Timbulsloko.ipynb) contains executed outputs. Notebooks 01–06 trace the analysis by stage. Notebook 07 describes the optional factor analysis. See the [reproduction guide](docs/NOTEBOOK_FINAL_A4.md) for data requirements and study limitations.

## Questions this project answers
1. How many metres (and m/yr) has the Timbulsloko shoreline retreated between 2016 and 2026?
2. How many hectares of land were lost (and gained), and where?
3. Which water index and segmentation method extracts the shoreline most accurately on this muddy, tambak-dominated coast?
4. How consistent are Landsat 8/9 (30 m) and Sentinel-2 (10 m)?

## Area of interest
`data/aoi/aoi_timbulsloko.geojson` is a box of lon 110.45–110.55 °E, lat −6.95 to −6.84 °N, about 11 × 12 km. Processing uses **EPSG:32749** (UTM 49S). The box was fitted around the OpenStreetMap coastline and the Timbulsloko village node, and still needs a check on imagery.

## Coding rules
Before writing code, by hand or with an AI assistant, read [`AGENTS.md`](AGENTS.md). In short: full-word names with units, one step per line, plain loops instead of tricks, no unexplained "magic". Readable beats short. `CLAUDE.md` points Claude Code to the same rules.

## Repository layout
```
AGENTS.md               coding rules (read first)
config/params.yaml      all tunable parameters
docs/                   00–05 plan docs, BACKLOG_TIM.md, REVIEW_CHECKLIST.md
data/aoi/               AOI GeoJSON (required by the brief)
data/vectors/           sea seed, village point, OSM reference coastline, transect baseline (TODO)
data/baseline/          labelled points, reference shorelines, training polygons, BASELINE_PROTOCOL.md
data/raw|interim/       git-ignored, lives on Google Drive
metadata/               scenes.csv (brief's scene table), candidates.csv, tides.csv
src/shoreline/          the pipeline as importable functions
scripts/                data inspection, baseline point generator, blind labeling tool, kappa check
notebooks/              01–07 working notebooks + Tubes_PCD_Timbulsloko.ipynb (submission)
tests/                  pytest unit tests for all modules
outputs/                figures (PNG with attribution), tables (CSV), vectors (GeoJSON)
reports/                proposal, laporan and slides
```

## How to run
**Colab**
1. Mount Drive: the raw data lives in `MyDrive/pcd_timbulsloko/`. Link: _TODO (lihat docs/BACKLOG_TIM.md)_.
2. `!git clone <repo-url> && cd multitemporal-shoreline-timbulsloko && pip install -r requirements.txt`
3. `import os; os.environ["DATA_ROOT"] = "/content/drive/MyDrive/pcd_timbulsloko"`
4. Open `notebooks/Tubes_PCD_Timbulsloko.ipynb` → Runtime → Run all.

**Local**
```bash
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt pytest
PYTHONPATH=src pytest -q
```

## Data sources
| Data | Source | Notes |
|---|---|---|
| Landsat 8/9 C2 L2 SR | USGS EarthExplorer / GEE | WRS-2 path/row 120/065 (terverifikasi di `scenes.csv`) |
| Sentinel-2 L2A (L1C for 2016) | Copernicus Data Space Ecosystem / GEE | MGRS tile T49MDN (terverifikasi di `scenes.csv`) |
| Tide prediction | BIG / pyTMD (EOT20) | stored in `metadata/tides.csv` |
| Reference coastline, village point | OpenStreetMap | © OpenStreetMap contributors, ODbL 1.0 (reference only) |

GEE is used **only** to search for scenes and export AOI clips. All processing is our own Python, as the brief requires.

## Contributions

| NIM | Member | Contributions | Key outputs |
|---|---|---|---|
| 11241083 | Thisya Darmala | Acquired satellite imagery, explored data characteristics, and cleaned the data for processing. Trained the machine learning model, wrote the final report, and cleaned the notebooks and final outputs. | Notebooks 01, 02, 03, and 08; metadata/scenes.csv; data/aoi/aoi_timbulsloko.geojson; final report; Tubes_PCD_Timbulsloko.ipynb |
| 11241050 | Muhammad Aditya Putra | Designed the project folder structure, ran preprocessing, segmented sea and land, extracted features for each epoch, and prepared the final presentation. | Project folder structure; Notebooks 03 and 04; sea-land masks and per-epoch features; final presentation |
| 11241059 | Muhammad Rayhant Al Munawar | Audited work results, set project rules and documentation, built shoreline contour representation, evaluated results, and wrote the proposal. | Audit results; rule documents (docs/rules, AGENTS.md); Notebooks 05 and 06; Proposal_Tubes_PCD_KelA4_Timbulsloko.docx |

## Applied pipeline stages

| No | Pipeline stage | How it is applied in the project |
|---|---|---|
| 1 | Image acquisition | Satellite scenes are searched and exported, then loaded as GeoTIFF files. Notebook 01; io.py; radiometry.py. |
| 2 | Data exploration | The area, histograms, and spectral characteristics are checked before processing. Notebook 02. |
| 3 | Preprocessing | Radiometric scaling, masking, reprojection, and enhancement are applied. Notebook 03; radiometry.py; geometry.py; enhance.py. |
| 4 | Processing and segmentation | Water indices and Otsu thresholds are used to separate sea and land. Notebook 04; indices.py; segment.py. |
| 5 | Feature extraction | Per-epoch masks, contours, and change features are extracted. Notebooks 04 and 05; change.py. |
| 6 | Representation and description | Shoreline contours are converted to chain code and Fourier descriptors. Notebook 05; contour.py; descriptors.py. |
| 7 | Analysis and discussion | Transects, area change, evaluation, and factor analysis are computed and discussed. Notebooks 06 and 07; evaluate.py; change.py; factors.py. |
| 8 | Machine learning | Logistic Regression and Random Forest are compared with the MNDWI threshold. Notebook 08. |

## Report files (Google Drive)

The proposal file is large, so it is shared through Google Drive.

| Document | Google Drive link |
|---|---|
| Proposal | https://drive.google.com/file/d/1EEFkHEnp_tPlsoudMdoDJffeB4lVN6Q2/view?usp=drive_link |
| Final presentation (PPT) | https://drive.google.com/file/d/1u6qdVvFkxi7od7EyS9uKQG-AncKLnxXv/view?usp=drive_link |
| Final report | https://drive.google.com/file/d/1zuXVM1OpILFCGlrM5I8sYMgM3lcZxOFe/view?usp=drive_link |
| Logbook | https://drive.google.com/file/d/1Hh1g_zHQQ6jryMwVCikPEzYg7eRDSDJA/view?usp=drive_link |

## Attribution
Every figure carries the attribution for the data it shows:
- "Contains modified Copernicus Sentinel data 2026"
- "Landsat imagery courtesy of the U.S. Geological Survey"
