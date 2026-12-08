# 01 — Data Acquisition Plan

Owner: **M1 (data lead)**. Due: candidate list by **Sun 22 Nov**, all data plus `scenes.csv` by **Wed 25 Nov**.

---

## 1. Area of Interest (AOI)

- **Location:** Desa Timbulsloko, Kec. Sayung, Kab. Demak, Jawa Tengah, on the north coast east of Semarang. The neighbouring coastal villages Bedono (west/south-west) and Surodadi (east/north-east) are inside the buffer.
- **AOI box:** lon **110.45 – 110.55 °E**, lat **−6.95 – −6.84 °N**, about **11.1 × 12.2 km**, within the brief's 20 × 20 km limit. It is already saved as `repo-skeleton/data/aoi/aoi_timbulsloko.geojson`.
  - It was fitted on 20 Nov around the **OSM coastline**, which runs south-west to north-east from about (110.45, −6.94) to (110.53, −6.84) with the sea to the north-west, and around the **OSM Timbulsloko village node** (110.518, −6.914), about 1.5 km inland of that line.
  - Check it once on Sentinel-2 or high-res imagery. The OSM coastline has an unknown mapping date, so the 2026 coast may already lie further inland.
  - Check plot: `repo-skeleton/outputs/figures/aoi_check_osm.png`.
- **Working CRS:** **UTM zone 49S, EPSG:32749** (metres, so distances and areas come out directly). The GeoJSON is stored in EPSG:4326, as the spec requires.
- **Village boundary:** OSM has **no desa boundary polygon** for Timbulsloko, Bedono or Surodadi (checked via Overpass). Options are a BIG batas desa layer, if one can be obtained, or segment-based reporting with transect ranges assigned to each village by hand.
- **Other vectors in `repo-skeleton/data/vectors/`:**
  - `sea_seed.geojson`: offshore point (110.47, −6.875), about 4 km from the coast, used to pick the sea component
  - `timbulsloko_village_point.geojson`
  - `osm_coastline_ref.geojson`: OSM coastline clipped to the AOI. A rough first-pass line only, used for the coastal buffer and for drawing the transect baseline. It is not a result. © OpenStreetMap contributors, ODbL

Pixel counts: Sentinel-2 at 10 m gives about 1110 × 1220 px. Landsat at 30 m gives about 370 × 405 px. Both are small, which keeps everything fast on Colab.

---

## 2. Sensors and products

| Sensor | Product | Years | Bands we use | Pixel | Source |
|---|---|---|---|---|---|
| Landsat 8 OLI | Collection 2 **Level-2** Surface Reflectance (Tier 1) | 2016–2026 | B2 blue, **B3 green**, B4 red, **B5 NIR**, **B6 SWIR1**, B7 SWIR2, **QA_PIXEL** (+ B8 pan from L1 for optional pan-sharpening) | 30 m (pan 15 m) | USGS EarthExplorer or GEE `LANDSAT/LC08/C02/T1_L2` |
| Landsat 9 OLI-2 | Same | 2022–2026 | Same band numbers | 30 m | USGS or GEE `LANDSAT/LC09/C02/T1_L2` |
| Sentinel-2A/B/C MSI | **L2A** BOA reflectance | about 2017/2018–2026 | B2, **B3**, B4, **B8** (10 m); **B11**, B12, **SCL** (20 m) | 10 / 20 m | CDSE Copernicus Browser (Analytical export) or GEE `COPERNICUS/S2_SR_HARMONIZED` |
| Sentinel-2 MSI | **L1C** TOA reflectance (only option for 2016) | 2016 | Same bands, no SCL (use QA60 or s2cloudless) | 10 / 20 m | CDSE or GEE `COPERNICUS/S2_HARMONIZED` |

Likely footprints (verify in the search UI):
- Landsat WRS-2 **path 120 / row 065**
- Sentinel-2 MGRS tile **T49MDN**

Overpass times: Landsat is about 02:50 UTC (09:50 WIB) and Sentinel-2 about 03:00–03:10 UTC. Both are mid-morning, so their tide states are comparable.

**Why both sensors.** Landsat gives a consistent 30 m series across the whole decade (the theme's "deret waktu panjang"). Sentinel-2 gives 10 m detail, enough to resolve tambak bunds and narrow mangrove belts. Comparing the two answers rumusan masalah no. 4.

---

## 3. Epochs and scene-selection rules

| Epoch | Landsat (target) | Sentinel-2 (target) |
|---|---|---|
| 2016 | L8 | **L1C** (MVP) |
| 2018 | L8 | L2A if available, else L1C |
| 2020 | L8 | L2A |
| 2022 | L8 or L9 | L2A (baseline 04.00, mind the offset) |
| 2024 | L8 or L9 | L2A |
| 2026 | L8 or L9 | L2A (MVP) |

MVP is 2016 and 2026 for both sensors. Target is all rows.

**Selection rules**, applied in this order and recorded in `scenes.csv`:
1. **Season:** dry season, **May–October**. This avoids clouds and keeps seasonal water levels and sediment comparable. Prefer the same months across years.
2. **Cloud within the AOI ≤ 10%,** with no cloud on the shoreline zone itself. Compute this from QA_PIXEL or SCL clipped to the AOI. The scene-wide `CLOUD_COVER` value is only a pre-filter (< 40%).
3. **Tide matching:** predicted tide height at acquisition time within **±0.15 m** of a common reference level. Pick the reference level that most epochs can meet; mid-tide is usually easiest. If none fits, take the closest one and flag it.
4. **Same-date pairs:** where possible, include at least one Landsat and Sentinel-2 pair within ±3 days of each other with a similar tide. This is used for the cross-sensor experiment E8.
5. Keep **2–3 backup scenes** per epoch in `metadata/candidates.csv`.

---

## 4. Tide handling (brief: "catat jam akuisisi dan bandingkan kondisi pasang yang mirip")

1. Take the **UTC acquisition time** of each scene: Landsat `SCENE_CENTER_TIME` with `DATE_ACQUIRED`; Sentinel-2 `system:time_start` or `SENSING_TIME` from the metadata.
2. Get the **predicted tide height** at that time near Semarang/Demak. In order of preference:
   - **BIG (Badan Informasi Geospasial) tide prediction** for the Semarang station. Check the current URL on big.go.id (SRGI / pasang surut service).
   - **pyTMD with the EOT20 model** (openly downloadable), evaluated at an offshore point of the AOI. This is reproducible in Python and makes a nice method section.
   - The IOC Sea Level Station Monitoring Facility, for observed (not predicted) data, if a nearby station has data.
3. Store `tide_m` and `tide_source` in `scenes.csv`.
4. Write a helper to produce a **tide plot**: tide curve for each acquisition day with the overpass marked. This goes into the exploration section and the report.
5. Estimate the horizontal error from a tide difference as Δx ≈ Δh / tan β. Use a tan β estimate for the mudflat from the literature or from two scenes at different tides (`03` §4).

---

## 5. How to acquire

### 5a. USGS EarthExplorer (Landsat, primary for the long series)
1. Create a USGS ERS account (free).
2. Search criteria: upload the AOI GeoJSON (or draw it); dates May–Oct of each year.
3. Datasets: *Landsat → Landsat Collection 2 Level-2 → Landsat 8–9 OLI/TIRS C2 L2*.
4. Additional criteria: path 120, row 065, land cloud cover < 40%.
5. Download only the **band GeoTIFFs** we need (SR_B2–B7, QA_PIXEL) plus `MTL.txt`/`MTL.json`. The full bundle is not needed.
6. Clip to the AOI in Python (`rasterio.mask`). Never upload full scenes to the repo.

### 5b. Copernicus Browser / CDSE (Sentinel-2, primary)
1. Create a free CDSE account (dataspace.copernicus.eu).
2. Draw or upload the AOI. Pick Sentinel-2 L2A (or L1C for 2016). Filter cloud < 40% and dates May–Oct.
3. Inspect each candidate in true colour and false colour (B8-B4-B3) to check that the coast is clear.
4. Use **Download → Analytical**: format **TIFF (32-bit float)**, CRS **UTM 49S (EPSG:32749)**, resolution 10 m. Select the raw bands B2, B3, B4, B8, B11, B12 and SCL (L2A). This gives reflectance, but **check** whether the values are already scaled 0–1.
5. Record the **product ID** (e.g. `S2B_MSIL2A_2026xxxxTxxxxxx_N05xx_Rxxx_T49MDN_...`) from the product info panel.

### 5c. Google Earth Engine (allowed for search and export only)
Use it to list candidates with their metadata and export AOI clips of **raw bands**. Do not compute indices or thresholds in GEE (brief: "Pemrosesan inti tetap ditulis sendiri dengan Python").

The full, readable code is in `05_STEP_BY_STEP.md`: **step 0.7** lists the candidate scenes with their
metadata, and **step 1.2** exports raw bands placed exactly on our fixed pixel grid (`crsTransform`, not `scale`).

Notes:
- `S2_SR_HARMONIZED` already removes the baseline-04.00 offset. Raw CDSE products from 2022 onward **do not**, so apply `BOA_ADD_OFFSET` (−1000) from the metadata before dividing by 10 000.
- Bands in one export must share a data type, hence `.toUint16()`.
- Landsat C2 L2 DN to reflectance: **ρ = DN × 0.0000275 − 0.2** (done in our Python code).

---

## 6. Scene table — `metadata/scenes.csv`

One row per scene actually used. These columns cover everything the brief requires, plus our extras:

| Column | Example / note |
|---|---|
| `scene_key` | `L8_2016_08_15` (our short ID, used in file names) |
| `mission` | Landsat 8 / Landsat 9 / Sentinel-2A / 2B / 2C |
| `product_id` | Full product ID from the provider |
| `date_utc` | `2016-08-15` |
| `time_utc` | `02:51:37` |
| `processing_level` | C2 L2 SR / S2 L2A / S2 L1C |
| `processing_baseline` | S2 only, e.g. `N0509` |
| `cloud_scene_pct` | Provider's value |
| `cloud_aoi_pct` | **Computed by us** from QA_PIXEL or SCL within the AOI |
| `bands_used` | `B3,B5,B6,QA_PIXEL` |
| `pixel_size_m` | 30 / 10 (20 for B11) |
| `crs` | EPSG:32749 |
| `tide_m`, `tide_source` | `0.42`, `BIG pred. Semarang` / `pyTMD EOT20` |
| `source` | USGS EE / CDSE / GEE |
| `role` | `primary` / `backup` / `pair-check` |
| `notes` | Haze, partial cloud on the east segment, etc. |

Fill `cloud_aoi_pct` with a small helper in `src/shoreline/io.py` (`compute_aoi_cloud_pct(invalid_mask, aoi_mask)`).

---

## 7. Storage and naming

```
Drive: pcd_timbulsloko/
  raw/landsat/L8_2016_08_15/*.TIF + MTL.json     (clipped to AOI)
  raw/sentinel2/S2_2026_07_20/{10m,20m}.tif + metadata xml/json
  interim/   reflectance, masks, reprojected stacks  (.tif)
  processed/ water masks, sea masks, shorelines      (.tif / .geojson)
```

- Raw data lives on **Drive** and is mounted in Colab. The repo holds only the AOI, the CSV metadata, the baseline vectors, small outputs and code. Raw rasters are git-ignored.
- File names follow `{sensor}_{yyyy}_{mm}_{dd}_{product}.tif`, e.g. `S2_2026_07_20_mndwi.tif`.

## 8. Attribution (on every figure)

- Sentinel-2: **"Contains modified Copernicus Sentinel data 2026"**. This is the brief's exact text; ask whether to use the year range when 2016–2025 data is shown.
- Landsat: **"Landsat imagery courtesy of the U.S. Geological Survey"**
- Implement it once as `viz.add_attribution(ax, sensors=["S2", "L8"])` and call it from every plotting function.

## 9. Acquisition pitfalls checklist
- [ ] Landsat reflectance scaling applied (×0.0000275 − 0.2) and clipped to [0, 1]
- [ ] Sentinel-2 offset handled for baseline ≥ 04.00 (2022+), unless using the HARMONIZED collection
- [ ] 2016 Sentinel-2 is L1C (TOA). Flag this in the table and the report
- [ ] B11 (SWIR) is 20 m. Resampling to 10 m is our own documented step
- [ ] All times in **UTC** (WIB = UTC+7) in the table
- [ ] Cloud % computed **within the AOI**
- [ ] Every scene used appears in `scenes.csv`, and none appears there without being used
