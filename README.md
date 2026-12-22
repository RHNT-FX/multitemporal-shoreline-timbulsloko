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

## Team (Kelompok A4)
| Role | Name | NIM | Notebooks (.ipynb) |
|---|---|---|---|
| M1 Data lead | Thisya Darmala | 11241083 | [01 · Acquisition](notebooks/01_acquisition_gee_search.ipynb), [02 · Exploration](notebooks/02_exploration.ipynb), [03 · Preprocessing](notebooks/03_preprocessing.ipynb) |
| M2 Segmentation lead | Muhammad Aditya Putra | 11241050 | [03 · Preprocessing](notebooks/03_preprocessing.ipynb), [04 · Segmentation](notebooks/04_segmentation_experiments.ipynb) |
| M3+M4 Representation, change & evaluation lead | Muhammad Rayhant Al Munawar | 11241059 | [05 · Representation & change](notebooks/05_representation_change.ipynb), [06 · Evaluation](notebooks/06_evaluation.ipynb), [07 · Optional factor analysis](notebooks/07_factor_analysis.ipynb), [Final notebook](notebooks/Tubes_PCD_Timbulsloko.ipynb) |

## Attribution
Every figure carries the attribution for the data it shows:
- "Contains modified Copernicus Sentinel data 2026"
- "Landsat imagery courtesy of the U.S. Geological Survey"
