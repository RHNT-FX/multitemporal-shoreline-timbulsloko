# 05 — Step-by-Step Runbook (Fri 20 Nov → week 16)

Files `00`–`04` explain **what** we do and **why**. This file is the **order of work**: every step says who does it, by when, exactly what to do, how to know it is finished, and what to commit. Work top to bottom. When in doubt about a parameter, `config/params.yaml` wins.

**How to read a step**

- `[M1]`…`[M4]` = owner (roles in `00` §6). `[All]` = everyone.
- **Done when** = the acceptance check. Do not start a step that depends on this one until it passes.
- **Commit** = a suggested commit message. Commit from **your own GitHub account**, because contribution history is graded.
- ⛔ = a **gate**: later work is blocked until it is done.
- The checkboxes render as tick boxes on GitHub, so tick them as you go.
- All code, whether written by hand or with an AI assistant, follows **`AGENTS.md`** in the repo root: readable names and plain steps over short code. The snippets below follow it too.

**Critical path** (a slip anywhere here delays everything after it):

```
AOI verified ⛔ → grids defined ⛔ → scenes chosen ⛔ → rasters exported → reflectance + masks
  → MVP sea masks (Progress 1) → baseline points + training polygons ⛔ → experiments E1–E4
  → final sea masks, all epochs → shorelines → transect baseline ⛔ → NSM/EPR/LRR + ha
  → evaluation + uncertainty → notebook + report → submit 7 Dec
```

| Phase | Dates | Ends with |
|---|---|---|
| 0 Kick-off | Fri 20 – Sun 22 Nov | Repo live, AOI verified, scenes chosen |
| 1 Data and preprocessing | Mon 23 – Wed 25 Nov | Reflectance stacks, masks, `scenes.csv`, exploration notebook |
| 2 First result | Thu 26 – Fri 27 Nov | **Progress 1** (week 14) |
| 3 Full pipeline and baseline | Sat 28 Nov – Tue 1 Dec | Shorelines for every epoch, baseline labelled, E1–E6 done |
| 4 Change and evaluation | Wed 2 – Thu 3 Dec | **Progress 2** (week 15), stretch go/no-go |
| 5 Analysis and writing | Fri 4 – Sun 6 Dec | Code freeze Sat 22:00, report freeze Sun 18:00 |
| 6 Submission | **Mon 7 Dec** | Drive folder and GitHub link submitted |
| 7 Final presentation | Week 16 (7–11 Dec) | Presentation to the dosen |

---

## Phase 0 — Kick-off (Fri 20 – Sun 22 Nov)

### Step 0.1 — Lock the team and roles `[All]` · Fri 20
- [ ] Decide who is M1 (data), M2 (segmentation), M3 (representation and change) and M4 (evaluation and report). With three people, M3 also takes M4's evaluation code and everyone shares the report.
- [ ] Each member sends their name, NIM and GitHub username to M1 for the README team table.
- [ ] Create a group-chat thread called `standup` and agree a daily time. The template is in Appendix A.
- [ ] Message the asisten: theme 8, AOI Timbulsloko, period 2016–2026. Ask the six open questions in `00` §9 in the same message.
- [ ] Create `docs/asisten_notes.md` and paste every answer there as it arrives.

**Done when:** roles are written down and the asisten message is sent.

### Step 0.2 — Create accounts `[each member]` · Fri 20
Some approvals take a day, so do this first.

| Account | Who | Where | Note |
|---|---|---|---|
| GitHub | All | github.com | Accept the collaborator invite from step 0.3 |
| Copernicus Data Space (CDSE) | M1, M2, M4 | dataspace.copernicus.eu | Copernicus Browser, for viewing and labelling Sentinel-2 |
| USGS ERS | M1 | ers.cr.usgs.gov | EarthExplorer, for Landsat |
| Google Earth Engine | M1 (plus one backup) | earthengine.google.com | Register a Cloud project for **noncommercial / academic** use. Approval can take time |
| Google Earth Pro (desktop) | M4 and the second annotator | google.com/earth | Historical imagery slider for baseline labelling |
| QGIS 3.34 LTR or newer | M3, M4 | qgis.org | Baseline points, reference shorelines, transect baseline |

Esri World Imagery Wayback (livingatlas.arcgis.com/wayback) needs no account.

**Done when:** each person can log in to their accounts.

### Step 0.3 — Move the skeleton into the GitHub repo `[M1]` · Fri 20
The local clone `PCD/multitemporal-shoreline-timbulsloko/` has no commits yet, so copying is safe.

- [ ] Copy the skeleton and the plan docs, then push:
```bash
cd "$HOME/Documents/Campus Stuff/Semester 5/PCD/multitemporal-shoreline-timbulsloko"
```
```bash
cp -r "../files/repo-skeleton/." . && mkdir -p docs && cp ../files/0[0-5]_*.md docs/
```
```bash
git add -A && git commit -m "Project skeleton: AOI, params, module stubs, notebooks, plan docs" && git branch -M main && git push -u origin main
```
- [ ] In `README.md`, change the status line so it says the plan docs are in `docs/`.
- [ ] On GitHub, go to Settings → Collaborators and invite M2–M4.
- [ ] Optional: under Settings → Branches, protect `main` and require one review.
- [ ] Every other member clones the repo:
```bash
git clone https://github.com/RHNT-FX/multitemporal-shoreline-timbulsloko.git
```

**Done when:** every member has a clone and `git log` shows the skeleton commit.

### Step 0.4 — Python environment `[each member]` · Fri 20 – Sat 21
- [ ] **Local setup:**
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt pytest
```
- [ ] **Smoke test**, run from the repo root:
```bash
PYTHONPATH=src python -c "from shoreline import config; p = config.load_params(); print(p['grid'], config.data_root())"
```
- [ ] **Colab:** File → Open notebook → GitHub tab → paste the repo URL → open `notebooks/Tubes_PCD_Timbulsloko.ipynb` and run the setup cell. If the repo is private, tick "Include private repos" and authorise.

**Done when:** the smoke test prints the grid settings and a data path, and the Colab setup cell runs without errors.

### Step 0.5 — Shared Drive folder `[M1]` · Sat 21
- [ ] Create this folder structure in M1's Drive:
```
MyDrive/pcd_timbulsloko/
  raw/landsat/   raw/sentinel2/   interim/   processed/   tide_models/   exports_inbox/
```
- [ ] Share `pcd_timbulsloko` with every member as **Editor**.
- [ ] **Every other member** must right-click the shared folder → Organize → **Add shortcut** → My Drive. Without the shortcut, Colab cannot see the folder at `/content/drive/MyDrive/pcd_timbulsloko`, and `DATA_ROOT` breaks for them.
- [ ] Put the folder link in the README, in place of `Link: _TODO_`.

**Done when:** every member runs `!ls /content/drive/MyDrive/pcd_timbulsloko` in Colab and sees the folders.

### Step 0.6 — Verify the AOI on real imagery ⛔ `[M1 + M3]` · Sat 21
The AOI box was fitted to the OSM coastline, which has an unknown mapping date. Check it once on real imagery before anything is exported.

1. [ ] Open Copernicus Browser. Use the AOI tool → **Upload** → `data/aoi/aoi_timbulsloko.geojson`.
2. [ ] Load one clear **2026** Sentinel-2 L2A scene (May–Oct) in false colour (B8-B4-B3), then one clear **2016** L1C scene.
3. [ ] Check the following, and write down what you see:
   - **Coast inside the box.** The Bedono–Timbulsloko–Surodadi coast is inside the box in both years, with about 1 km of margin landward of the 2026 line and seaward of the 2016 line.
   - **Sea seed.** The seed at (110.47, −6.875) is open sea in **both** years, at least 500 m from any land, mangrove or pond.
   - **Transect length.** 4 km transects from a baseline a little landward of the 2026 coast reach open sea. If not, raise `change.transect_length_m`.
   - **Man-made features.** Note anything that changes land and sea for reasons other than erosion: sea dikes, the Semarang–Demak toll-road embankment if it crosses the box, harbours. These go in the discussion.
4. [ ] **Footprints.** In EarthExplorer, enter the four corners under Search Criteria → Polygon → Coordinates, and check that path/row **120/065** covers the whole box. In Copernicus Browser, read the tile from a product name and check it is **T49MDN**. If the box straddles two rows or tiles, note both.
5. [ ] **If the box must change:** edit the coordinates in the GeoJSON, in the `ee.Geometry.Rectangle(...)` in notebook 01, and in `01` §1. Keep it ≤ 20 × 20 km. Then recompute the grids in step 1.1.
6. [ ] Save a screenshot as `outputs/figures/aoi_check_s2_2026.png`.
7. [ ] Change the README sentence to "verified on <date> against <scene>".

**Done when:** all four checks pass and are written down.
**Commit:** `AOI verified on S2 2016/2026; seed and footprints confirmed`

### Step 0.7 — List candidate scenes `[M1]` · Sat 21 – Sun 22
**Route A (GEE, fastest):** in `notebooks/01_acquisition_gee_search.ipynb`, list metadata only and write it to `metadata/candidates.csv`.

```python
import datetime

import ee
import pandas as pd

ee.Initialize(project="YOUR-NONCOMMERCIAL-PROJECT")

# Our AOI box as [west, south, east, north] in degrees. Keep it equal to the AOI GeoJSON.
aoi_box = ee.Geometry.Rectangle([110.45, -6.95, 110.55, -6.84])
epoch_years = [2016, 2018, 2020, 2022, 2024, 2026]
candidate_rows = []      # one dictionary per scene; turned into a table at the end

for year in epoch_years:
    start_date = f"{year}-05-01"      # dry season: from May ...
    end_date = f"{year}-10-31"        # ... to October

    # ---------- Landsat 8 and 9, Collection 2 Level-2 ----------
    landsat8_scenes = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
    landsat9_scenes = ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")
    landsat_scenes = landsat8_scenes.merge(landsat9_scenes)
    landsat_scenes = landsat_scenes.filterBounds(aoi_box)
    landsat_scenes = landsat_scenes.filterDate(start_date, end_date)
    landsat_scenes = landsat_scenes.filter(ee.Filter.lt("CLOUD_COVER", 40))

    # Ask GEE for five metadata fields of every scene.
    landsat_fields = ["LANDSAT_PRODUCT_ID", "SPACECRAFT_ID", "DATE_ACQUIRED", "SCENE_CENTER_TIME", "CLOUD_COVER"]
    landsat_columns = landsat_scenes.reduceColumns(ee.Reducer.toList(5), landsat_fields)
    landsat_metadata = landsat_columns.get("list").getInfo()     # getInfo() downloads the answer as a Python list

    for scene in landsat_metadata:
        product_id = scene[0]
        spacecraft = scene[1]              # "LANDSAT_8" or "LANDSAT_9"
        date_text = scene[2]               # "2016-08-15"
        time_text = scene[3]               # "02:51:37.1234560Z"
        cloud_percent = scene[4]
        satellite_number = spacecraft[-1]  # the last character: "8" or "9"
        scene_key = "L" + satellite_number + "_" + date_text.replace("-", "_")
        row = {
            "scene_key": scene_key,
            "mission": spacecraft,
            "product_id": product_id,
            "date_utc": date_text,
            "time_utc": time_text[0:8],    # keep only "02:51:37"
            "processing_level": "C2 L2 SR",
            "cloud_scene_pct": round(cloud_percent, 1),
        }
        candidate_rows.append(row)

    # ---------- Sentinel-2 ----------
    # L2A (surface reflectance) for every year. For 2016 and 2018 also list L1C (top of atmosphere),
    # because L2A may not exist yet for those years.
    sentinel2_sources = [("COPERNICUS/S2_SR_HARMONIZED", "S2 L2A")]
    if year <= 2018:
        sentinel2_sources.append(("COPERNICUS/S2_HARMONIZED", "S2 L1C"))

    for source in sentinel2_sources:
        collection_name = source[0]
        processing_level = source[1]

        sentinel2_scenes = ee.ImageCollection(collection_name)
        sentinel2_scenes = sentinel2_scenes.filterBounds(aoi_box)
        sentinel2_scenes = sentinel2_scenes.filterDate(start_date, end_date)
        sentinel2_scenes = sentinel2_scenes.filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 40))

        sentinel2_fields = ["PRODUCT_ID", "SPACECRAFT_NAME", "system:time_start", "CLOUDY_PIXEL_PERCENTAGE"]
        sentinel2_columns = sentinel2_scenes.reduceColumns(ee.Reducer.toList(4), sentinel2_fields)
        sentinel2_metadata = sentinel2_columns.get("list").getInfo()

        for scene in sentinel2_metadata:
            product_id = scene[0]
            spacecraft = scene[1]                  # "Sentinel-2A", "Sentinel-2B", ...
            milliseconds_since_1970 = scene[2]     # GEE stores time as milliseconds since 1 Jan 1970, UTC
            cloud_percent = scene[3]

            seconds_since_1970 = milliseconds_since_1970 / 1000
            acquisition_time = datetime.datetime.fromtimestamp(seconds_since_1970, datetime.timezone.utc)

            scene_key = "S2_" + acquisition_time.strftime("%Y_%m_%d")
            if processing_level == "S2 L1C":
                scene_key = scene_key + "_L1C"

            row = {
                "scene_key": scene_key,
                "mission": spacecraft,
                "product_id": product_id,
                "date_utc": acquisition_time.strftime("%Y-%m-%d"),
                "time_utc": acquisition_time.strftime("%H:%M:%S"),
                "processing_level": processing_level,
                "cloud_scene_pct": round(cloud_percent, 1),
            }
            candidate_rows.append(row)

# Save with the same columns, in the same order, as the template metadata/candidates.csv
template_columns = pd.read_csv("../metadata/candidates.csv").columns
candidates_table = pd.DataFrame(candidate_rows)
candidates_table = candidates_table.reindex(columns=template_columns)   # adds the empty columns too
candidates_table = candidates_table.drop_duplicates(subset="product_id")
candidates_table.to_csv("../metadata/candidates.csv", index=False)
print("Candidate scenes found:", len(candidates_table))
```

**Route B (no GEE):** search EarthExplorer (Landsat C2 L2, May–Oct, land cloud < 40%) and Copernicus Browser (S2 L2A or L1C, cloud < 40%) by hand. Copy each product ID, date and time (UTC) into `candidates.csv`.

**Then screen visually.** For every candidate, look at the true- and false-colour preview and fill in:
- `coast_clear`: `yes` or `no`
- `notes`: for example "haze east", "cloud on Bedono coast"
- `checked_by`

The provider's cloud % covers the whole scene, so a 30% scene can still have a perfectly clear coast.

**Done when:** each sensor has at least 3 `coast_clear = yes` candidates per epoch, or every one that exists, each with `time_utc`.

### Step 0.8 — Tide height for every candidate `[M1, M4 helps]` · Sun 22
**Route A: pyTMD with EOT20** (reproducible, and makes a good method paragraph)
1. [ ] Download the EOT20 ocean-tide files from SEANOE (DOI 10.17882/79489) into `pcd_timbulsloko/tide_models/EOT20/ocean_tides/`.
2. [ ] Install pyTMD:
```bash
pip install pyTMD
```
3. [ ] Evaluate the tide at an offshore point. EOT20 cells right at the coast can be empty, so use the sea seed or a point further offshore.
```python
import numpy as np
import pandas as pd
import pyTMD

candidates_table = pd.read_csv("../metadata/candidates.csv")

# Acquisition time of every scene (UTC), as numpy date-times
time_texts = candidates_table["date_utc"] + " " + candidates_table["time_utc"]
acquisition_times = pd.to_datetime(time_texts).to_numpy()

# The tide is computed at one offshore point (the sea seed), once per scene,
# so the same longitude and latitude are repeated once for every scene.
number_of_scenes = len(candidates_table)
longitudes = np.full(number_of_scenes, 110.47)
latitudes = np.full(number_of_scenes, -6.875)

tide_model_folder = config.data_root() / "tide_models"
tide_heights_m = pyTMD.compute.tide_elevations(
    longitudes,
    latitudes,
    acquisition_times,
    DIRECTORY=str(tide_model_folder),
    MODEL="EOT20",
    EPSG=4326,            # our coordinates are longitude/latitude
    TYPE="drift",         # "drift" = one time per point (not a whole time series at every point)
    TIME="datetime",      # the times are date-times, not "seconds since ..."
    EXTRAPOLATE=True,     # use the nearest model cell if our point falls just outside the model's sea
)

tide_heights_m = np.asarray(tide_heights_m)
candidates_table["tide_m"] = np.round(tide_heights_m, 3)
candidates_table.to_csv("../metadata/candidates.csv", index=False)
```
   The pyTMD argument names change between versions. If this call fails, check the `tide_elevations` docstring for your installed version. The `eo-tides` package wraps the same models with a simpler call.
4. [ ] For figure F2, also compute a 24-hour curve at 10-minute steps for each **chosen** scene's date.

**Route B: BIG prediction tables.** If pyTMD will not run, take predicted heights for the Semarang station from BIG and type them in. Record the station name.

- [ ] Write one row per scene to `metadata/tides.csv`: `scene_key, datetime_utc, tide_m, source, station_or_model, lon, lat`.
- [ ] Copy `tide_m` into `candidates.csv`.

**Done when:** every `coast_clear = yes` candidate has a `tide_m`.

### Step 0.9 — Choose the scenes ⛔ `[All, M1 leads]` · Sun 22 evening, 30-minute call
1. [ ] **Pick the reference tide level R** that lets the most epochs match within ±0.15 m:
```python
import numpy as np
import pandas as pd

candidates_table = pd.read_csv("../metadata/candidates.csv")

# Keep only scenes with a clear coast and a known tide
usable_scenes = candidates_table[candidates_table["coast_clear"] == "yes"]
usable_scenes = usable_scenes.dropna(subset=["tide_m"])

tolerance_m = 0.15
lowest_tide_m = usable_scenes["tide_m"].min()
highest_tide_m = usable_scenes["tide_m"].max()

best_reference_level_m = None
best_number_matched = -1

# Try every reference level from the lowest to the highest tide, in steps of 5 cm
for reference_level_m in np.arange(lowest_tide_m, highest_tide_m + 0.05, 0.05):

    # Which sensor-year combinations (e.g. "L_2016", "S_2026") have a scene close enough to it?
    matched_combinations = []
    for row_number, scene in usable_scenes.iterrows():     # iterrows() gives the table one row at a time
        difference_m = abs(scene["tide_m"] - reference_level_m)
        if difference_m <= tolerance_m:
            sensor_letter = scene["mission"][0]             # "L" for Landsat, "S" for Sentinel-2
            year_text = scene["date_utc"][0:4]
            combination = sensor_letter + "_" + year_text
            if combination not in matched_combinations:
                matched_combinations.append(combination)

    number_matched = len(matched_combinations)
    print(f"R = {reference_level_m:.2f} m -> {number_matched} sensor-year combinations matched")

    if number_matched > best_number_matched:
        best_number_matched = number_matched
        best_reference_level_m = reference_level_m

print(f"Best R = {best_reference_level_m:.2f} m ({best_number_matched} combinations).")
print("If several R values give the same count, choose the one closest to mid-tide.")
```
2. [ ] For each epoch and sensor, choose a **primary** scene: within R ± 0.15 m, coast clear, lowest cloud, and a month similar to the other epochs. Also choose one **backup**.
3. [ ] Lock the **MVP four** first: Landsat 2016, Landsat 2026, S2 2016 (L1C) and S2 2026.
4. [ ] **E8 pair:** one Landsat scene and one S2 scene within ±3 days of each other with a similar tide. Mark both as `pair-check`.
5. [ ] **E9 pair:** one year with two clear scenes from the same sensor and season whose tides differ by at least 0.3 m. Mark the second one `tide-check`.
6. [ ] Copy every chosen row into `metadata/scenes.csv` with its `role` (`primary`, `backup`, `pair-check` or `tide-check`). Fill `reference_level_m` (= R) and `delta_m` (= tide − R) in `tides.csv`. Write the chosen R and any epoch that missed tolerance into `docs/asisten_notes.md`; it goes in the report.

**Done when:** `scenes.csv` holds at least the MVP four, and ideally all 12 primaries plus the pair-check and tide-check scenes.
**Commit:** `Scene selection: candidates, tides, chosen scenes (R = x.xx m)`

### Step 0.10 — Literature `[M4]` · Fri 20 – Sun 22
- [ ] Collect 5–8 papers in a shared Zotero group or folder, starting from `04` §6.
- [ ] Find **1–2 SINTA-accredited** papers on Sayung or Demak shoreline change, using the search terms in `04` §6.
- [ ] Create `docs/literature_numbers.md` as a table with columns paper, period, data, method, reported retreat (m/yr) and land loss (ha). The discussion compares our numbers against it.
- [ ] Look for a published **mudflat slope (tan β)** for the Demak coast. The tide error term needs it if E9 fails.

**Phase 0 checkpoint (Sun 22 night):** accounts ✓ · repo pushed ✓ · Drive shared ✓ · AOI verified ✓ · scenes chosen ✓

---

## Phase 1 — Data, I/O and preprocessing (Mon 23 – Wed 25 Nov)

### Step 1.1 — Define the pixel grids ⛔ `[M1]` · Mon 23 morning
**Why.** Every epoch of one sensor must sit on **exactly the same pixels**. If they don't, the loss/gain masks compare pixels shifted by up to half a pixel, which is 5 m for Sentinel-2 or 15 m for Landsat, and that offset would show up as fake change. Landsat and Sentinel-2 are only compared as vectors (shorelines) and as hectare totals, so each sensor can keep its own grid.

**Sentinel-2 grid (10 m).** Snap the origin to a multiple of 60 m, so each 20 m band pixel covers exactly 2 × 2 of the 10 m pixels. That keeps the resampling experiment E6 clean. For the current AOI, whose UTM extent is x 439 230.6–450 291.3 and y 9 231 743.2–9 243 915.3:

| | Value |
|---|---|
| x range | 439 200 → 450 300 m (**1110 columns**) |
| y range | 9 231 720 → 9 243 960 m (**1224 rows**) |
| affine | `Affine(10, 0, 439200, 0, -10, 9243960)` |

**Landsat grid (30 m).** Match the native USGS pixel corners so Landsat never needs resampling. Read them from the first scene:

```python
import math

import rasterio


def snap_down(value_m, phase_m, pixel_size_m):
    """Nearest pixel edge at or below value_m. Pixel edges lie at phase_m + (whole number) * pixel_size_m."""
    number_of_whole_pixels = math.floor((value_m - phase_m) / pixel_size_m)
    return number_of_whole_pixels * pixel_size_m + phase_m


def snap_up(value_m, phase_m, pixel_size_m):
    """Nearest pixel edge at or above value_m."""
    number_of_whole_pixels = math.ceil((value_m - phase_m) / pixel_size_m)
    return number_of_whole_pixels * pixel_size_m + phase_m


# 1. Where do the pixels of a real Landsat file start?
#    (In GEE you can get the same numbers with: image.select("SR_B3").projection().getInfo())
with rasterio.open(first_landsat_band_path) as landsat_file:
    print("CRS:", landsat_file.crs)
    print("Transform:", landsat_file.transform)
    left_edge_x = landsat_file.transform.c      # x of the left edge of the first pixel column
    top_edge_y = landsat_file.transform.f       # y of the top edge of the first pixel row
    landsat_epsg = landsat_file.crs.to_epsg()

# USGS often delivers southern-hemisphere scenes in UTM zone 49 NORTH (EPSG:32649), where y is
# negative. Our CRS is UTM zone 49 SOUTH (EPSG:32749), where y is exactly 10,000,000 m larger.
if landsat_epsg == 32649:
    top_edge_y = top_edge_y + 10_000_000

# 2. The "phase": where the pixel edges fall inside each 30 m step (a number from 0 to 30).
#    % is the remainder after division, e.g. 439215 % 30 = 15.
pixel_size_m = 30
x_phase_m = left_edge_x % pixel_size_m
y_phase_m = top_edge_y % pixel_size_m

# 3. The AOI extent in EPSG:32749, from the corners of the AOI GeoJSON
aoi_left_x = 439230.6
aoi_right_x = 450291.3
aoi_bottom_y = 9231743.2
aoi_top_y = 9243915.3

# 4. Grow the AOI outwards to the nearest Landsat pixel edges
grid_left_x = snap_down(aoi_left_x, x_phase_m, pixel_size_m)
grid_right_x = snap_up(aoi_right_x, x_phase_m, pixel_size_m)
grid_bottom_y = snap_down(aoi_bottom_y, y_phase_m, pixel_size_m)
grid_top_y = snap_up(aoi_top_y, y_phase_m, pixel_size_m)

grid_width = int((grid_right_x - grid_left_x) / pixel_size_m)
grid_height = int((grid_top_y - grid_bottom_y) / pixel_size_m)
print("x0 =", grid_left_x, "| y_top =", grid_top_y, "| width =", grid_width, "| height =", grid_height)
# Expect about 370 x 407
```

- [ ] Add both grids to `config/params.yaml`:
```yaml
grid:
  crs: EPSG:32749
  res_s2: 10
  res_landsat: 30
  s2_grid:      {x0: 439200, y_top: 9243960, res: 10, width: 1110, height: 1224}
  landsat_grid: {x0: <from file>, y_top: <from file>, res: 30, width: <~370>, height: <~407>}
```
- [ ] If the AOI changed in step 0.6, recompute the Sentinel-2 numbers with the same 60 m rule.

**Done when:** both grids are in `params.yaml` and `config.load_params()["grid"]` shows them.
**Commit:** `params: fixed S2 and Landsat pixel grids`

### Step 1.2 — Export or download the rasters `[M1]` · Mon 23 – Tue 24
Do the MVP four first, then the remaining primaries, then the backup, pair-check and tide-check scenes.

**Route A: GEE export of raw bands onto our grid.**
- Pass `crsTransform` and **not** `scale`. With `scale`, GEE picks its own pixel alignment and resamples with nearest neighbour without telling you.
- Export into the Drive folder `exports_inbox`. Afterwards, move each file to `raw/<sensor>/<scene_key>/`.

```python
def grid_rectangle(grid):
    """The outline of one of our grids, as a GEE rectangle in EPSG:32749."""
    left_x = grid["x0"]
    top_y = grid["y_top"]
    right_x = left_x + grid["width"] * grid["res"]
    bottom_y = top_y - grid["height"] * grid["res"]
    return ee.Geometry.Rectangle([left_x, bottom_y, right_x, top_y], "EPSG:32749", False)


def export_to_drive(image, band_names, grid, pixel_size_m, file_name):
    """Start a GEE export of raw bands, placed exactly on our grid.

    crsTransform = [pixel width, 0, left x, 0, -pixel height, top y]. It fixes where the
    pixels are. Do not pass scale=... instead: then GEE picks its own pixel positions and
    silently resamples.
    """
    selected_bands = image.select(band_names)
    same_type_bands = selected_bands.toUint16()     # all bands in one file need the same data type
    pixel_positions = [pixel_size_m, 0, grid["x0"], 0, -pixel_size_m, grid["y_top"]]

    export_task = ee.batch.Export.image.toDrive(
        image=same_type_bands,
        description=file_name,
        folder="exports_inbox",
        region=grid_rectangle(grid),
        crs="EPSG:32749",
        crsTransform=pixel_positions,
        fileFormat="GeoTIFF",
        maxPixels=1e9,
    )
    export_task.start()
    print("Export started:", file_name)


landsat_grid = params["grid"]["landsat_grid"]
sentinel2_grid = params["grid"]["s2_grid"]

# Landsat: one file with SR_B2 ... SR_B7 and QA_PIXEL
landsat_image = ee.Image("LANDSAT/LC08/C02/T1_L2/LC08_120065_YYYYMMDD")
landsat_bands = ["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7", "QA_PIXEL"]
export_to_drive(landsat_image, landsat_bands, landsat_grid, 30, "L8_YYYY_MM_DD")

# Sentinel-2: two files (10 m bands and 20 m bands), so that the 20 m -> 10 m resampling is OUR code
sentinel2_image = ee.Image("COPERNICUS/S2_SR_HARMONIZED/<system:index>")
export_to_drive(sentinel2_image, ["B2", "B3", "B4", "B8"], sentinel2_grid, 10, "S2_YYYY_MM_DD_10m")
export_to_drive(sentinel2_image, ["B11", "B12", "SCL"], sentinel2_grid, 20, "S2_YYYY_MM_DD_20m")
```

Scene-specific notes:
- **2016 L1C scenes** have no SCL band. Export `QA60` as well, and also the `probability` band of the matching `COPERNICUS/S2_CLOUD_PROBABILITY` image as a separate file.
- The `*_HARMONIZED` collections have the baseline-04.00 offset **already removed**. Write `source = GEE HARMONIZED` in `scenes.csv` so that step 1.4 does not subtract it a second time.

**Route B: USGS or CDSE files.**
- Download only the bands needed and the metadata (`MTL.json`, or the product's XML). Put them in `raw/<sensor>/<scene_key>/`.
- Step 1.5 snaps them onto the grid.
- Read the S2 processing baseline from the product name: `N0509` means 05.09.

- [ ] **Check every file:**
```python
import rasterio

raw_folder = config.data_dir("raw")
all_tif_files = sorted(raw_folder.rglob("*.tif"))     # rglob searches this folder and every sub-folder

for tif_path in all_tif_files:
    with rasterio.open(tif_path) as raster_file:
        print(tif_path.name)
        print("   EPSG:", raster_file.crs.to_epsg())
        print("   size:", raster_file.width, "x", raster_file.height, "| bands:", raster_file.count)
        print("   data type:", raster_file.dtypes[0])
        print("   left x:", raster_file.transform.c, "| top y:", raster_file.transform.f)

        first_band = raster_file.read(1)
        only_zeros = (first_band == 0).all()
        if only_zeros:
            print("   WARNING: this file contains only zeros")
```

**Done when:** every GEE export shows EPSG:32749, the grid's width and height, and the grid's `x0` and `y_top`. Files from Route B only need to open and not be empty, since step 1.5 puts them on the grid.

### Step 1.3 — `io.py` `[M1]` · Mon 23
Implement the functions below. Put each test in `tests/test_io.py` and run `pytest -q`.

| Function | Notes | Test |
|---|---|---|
| `read_stack(raster_path, band_numbers)` | Returns `(image_stack, profile)`, where `image_stack` has shape (bands, rows, cols) | Shape and CRS match `rasterio.open` |
| `write_geotiff(output_path, array, profile)` | Accepts 2D or 3D input. float32, `compress="deflate"`, nodata = NaN | Write, read back, `np.array_equal` |
| `clip_to_aoi(input_raster_path, aoi_geojson_path, output_raster_path)` | `rasterio.mask.mask(crop=True)` with the AOI reprojected to the raster's CRS | The output bounds sit inside the AOI bounds plus 1 pixel |
| `load_scenes_table()` | Parse dates and add a **`decimal_year`** column, which step 4.1 needs | 2016-07-02 gives ≈ 2016.50 |
| `compute_aoi_cloud_pct(invalid_mask, aoi_mask)` | 100 × (invalid ∧ AOI) / AOI | All False gives 0. All True gives 100 |

**Commit:** `io: raster read/write, AOI clip, scenes table, AOI cloud %`

### Step 1.4 — `radiometry.py` `[M1]` · Mon 23

| Function | Rule | Tests |
|---|---|---|
| `landsat_to_reflectance` | ρ = DN·0.0000275 − 0.2. The valid DN range is 7273–43636; values outside it and DN 0 (fill) become NaN. float32 | DN 10000 gives 0.075. DN 43636 gives ≈ 1.0. DN 0 gives NaN |
| `s2_offset_for_baseline` | Parse `"N0509"` or `"05.09"` into the tuple (5, 9) and compare it with (4, 0) as numbers. **Never compare the strings.** | "02.07" gives 0. "04.00", "N0509" and "05.11" give −1000 |
| `s2_to_reflectance` | (DN + offset) / 10000, with DN 0 as NaN. Clip to [0, 1] and count the clipped pixels; report the count if it exceeds 1% | DN 2000 with offset −1000 gives 0.1 |
| `landsat_qa_mask` | Invalid where `(qa & 0b11111) != 0`, which covers fill, dilated cloud, cirrus, cloud and shadow | 21824 (clear land) and 21952 (clear water) are valid. 22280 (cloud) and 1 (fill) are invalid |
| `s2_scl_mask` | `np.isin(scl, [0, 1, 3, 8, 9, 10])` | 6 (water) is valid. 9 and 0 are invalid |
| `dilate_mask` | `binary_dilation` with `disk(grow_by_px)` | A single True pixel grows to the 5-pixel `disk(1)` cross when `grow_by_px = 1` |

**Plausibility check** on every scene: the NIR reflectance at the sea-seed pixel should be about 0.00–0.08.
- Around 0.1 or higher on a 2022+ Sentinel-2 scene means the −1000 offset is missing.
- Negative values mean it was applied twice.

**Commit:** `radiometry: Landsat C2 L2 scaling, S2 baseline offset, QA/SCL masks`

### Step 1.5 — `geometry.py`: grid and resampling `[M1]` · Tue 24
- `reproject_to_grid`: use `rasterio.warp.reproject` onto the grid from `params.yaml`.
  - Masks and categorical bands (QA_PIXEL, SCL) always use `Resampling.nearest`.
  - Reflectance also uses `nearest` when the source already shares the grid's pixel phase, because that is an exact copy. Otherwise use `bilinear`, and log that it was resampled.
- If a Landsat file is in **EPSG:32649** with negative y, convert it by shifting the transform by +10 000 000 m in y and labelling it EPSG:32749. That is an exact relabel, so do not resample.
- `resample(array, zoom_factor, method)` handles the 20 → 10 m step. `nearest` is `np.repeat` on both axes; `bilinear` and `cubic` use `skimage.transform.resize(order=1 or 3)`.
  - **Test:** resample a 20 m image with a sharp vertical edge using all three methods. The 50% crossing must fall at the same column within 0.5 px. Otherwise there is a half-pixel shift bug.

**Commit:** `geometry: snap rasters to the fixed grids; 20->10 m resampling`

### Step 1.6 — Preprocess every scene into `interim/` `[M1]` · Tue 24 – Wed 25
In `notebooks/03_preprocessing.ipynb`, loop over `scenes.csv` and write two files per scene:
- `interim/<scene_key>_refl.tif`: float32 in a **fixed band order**: blue, green, red, nir, swir1, swir2, with NaN where invalid.

  | Order | blue | green | red | nir | swir1 | swir2 |
  |---|---|---|---|---|---|---|
  | Landsat 8/9 | SR_B2 | SR_B3 | SR_B4 | SR_B5 | SR_B6 | SR_B7 |
  | Sentinel-2 | B2 | B3 | B4 | B8 | B11 | B12 |

- `interim/<scene_key>_valid.tif`: uint8 (1 = usable). Build it from the QA/SCL mask, dilated by `masks.dilate_px`, AND the finite reflectance pixels.

For Sentinel-2, build the 10 m stack with SWIR resampled by `preprocessing.swir_resampling`. Keep the 20 m originals, because E6 needs them.

- [ ] Fill these columns in `scenes.csv` from the data:
  - `cloud_aoi_pct`
  - `bands_used`
  - `pixel_size_m`
  - `crs`
  - `processing_baseline`
- [ ] If a primary scene has `cloud_aoi_pct > 10`, or cloud on the coast itself, swap in its backup and record the swap in `notes`.
- [ ] Save a quick-look figure: `outputs/figures/quicklook_all.png`, a grid of true-colour composites with attribution for every scene.

**Done when:** every primary scene has `_refl.tif` and `_valid.tif`, and `scenes.csv` has every column the brief lists, filled.
**Commit:** `preprocessing: reflectance stacks and valid masks for all scenes; scenes.csv complete`

### Step 1.7 — `enhance.py` and `viz.py` helpers `[M2]` · Mon 23
- `percentile_stretch` (2–98%) and `hist_equalize`. Write `hist_equalize` ourselves: histogram → CDF → lookup. Test: correlation with `skimage.exposure.equalize_hist` is above 0.99.
- `clahe`: use OpenCV, `cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))`, on a uint8 image. The `clahe_clip: 2.0` in `params.yaml` follows the **OpenCV** convention. skimage's `equalize_adapthist` uses a 0–1 clip limit, typically 0.01, so passing 2.0 to it would be wrong.
- `viz.show_rgb`, `before_after` and `save_figure`. `save_figure(fig, file_name)` writes `outputs/figures/<file_name>.png` at 200 dpi. Every plotting helper calls `add_attribution` itself, so nobody can forget it.

**Commit:** `enhance/viz: stretch, own histogram equalisation, CLAHE, figure helpers`

### Step 1.8 — `indices.py` `[M2]` · Mon 23 – Tue 24
- `normalized_difference(first_band, second_band)` returns NaN where the sum is 0 or either input is NaN. Wrap it in `np.errstate(divide="ignore", invalid="ignore")`.
- Tests:
  - `ndwi(green=0.1, nir=0.3)` = −0.5
  - `mndwi(0.1, 0.1)` = 0
  - `awei_nsh(green=0.1, nir=0.05, swir1=0.02, swir2=0.01)` = 4(0.08) − (0.0125 + 0.0275) = **0.28**
- `separability_m` and `fisher_ratio` are tested on two synthetic normal samples with known means and standard deviations.
- [ ] Write `interim/<scene_key>_{ndwi,mndwi,awei_nsh,awei_sh,ndvi}.tif` for the MVP four.

**Commit:** `indices: NDWI, MNDWI, AWEI, NDVI, separability M and Fisher ratio`

### Step 1.9 — Exploration notebook `[M2 leads, M1 helps]` · Tue 24 – Wed 25
In `notebooks/02_exploration.ipynb`, every figure is followed by a short Markdown **Analisis** with real numbers.

1. [ ] **F1**: AOI map showing the box, OSM coastline, seed and village over the 2026 true colour.
2. [ ] **T1**: the scene table, rendered from `scenes.csv`.
3. [ ] **F2**: tide curves with the overpass marked. The fallback is a bar chart of `tide_m` per scene with the R ± 0.15 m band shaded.
4. [ ] Bar chart of `cloud_aoi_pct` per scene, with the masks shown for one scene.
5. [ ] Per-band reflectance histograms for the MVP four, with valid-pixel counts.
6. [ ] **F3**: spectral signatures.
   - In QGIS, draw about 5 small polygons on the 2026 S2 image for each of the 7 classes: open sea, turbid nearshore, tambak water, wet mudflat, mangrove, settlement or road, agriculture.
   - Save them **as the start of `data/baseline/train_polygons_2026.geojson`**, with fields `class` (water or land) and `subclass`. They then also count as training polygons for E1.
   - Plot the mean ± standard deviation per band for each class.
7. [ ] Composites for 2016 and 2026 side by side: true colour, NIR false colour and the SWIR composite.

**Done when:** the notebook runs top to bottom, and every figure is saved with attribution.

**Phase 1 checkpoint (Wed 25 night):** every primary scene preprocessed ✓ · `scenes.csv` complete ✓ · indices ✓ · exploration figures ✓

---

## Phase 2 — First result and Progress 1 (Thu 26 – Fri 27 Nov)

### Step 2.1 — Own Otsu `[M2]` · Thu 26 morning
1. Take the finite index values `v` and build a histogram of `bins` bins over [min, max]. p = counts / sum. Keep the bin centres.
2. ω(k) = cumsum(p) and μ(k) = cumsum(p · centre). μ_T is the last value of μ.
3. σ_B²(k) = (μ_T·ω − μ)² / (ω(1 − ω)). Ignore bins where ω is 0 or 1.
4. Return the **bin centre** at argmax σ_B². This is the same convention as `skimage.filters.threshold_otsu`, where pixels **above** the threshold are the foreground.

**Tests:**
- Two synthetic normal distributions, N(−0.4, 0.05) and N(0.3, 0.05), give a threshold of about −0.05.
- On a real MNDWI image, `|otsu(v) − threshold_otsu(v)|` is less than one bin width.

**Commit:** `segment: own Otsu, checked against skimage`

### Step 2.2 — MVP segmentation chain `[M2]` · Thu 26
For each of the MVP four scenes:
1. `water_mask, thresholds_used = segment.threshold(mndwi_image, method="otsu_buffer", valid_mask=valid_mask, buffer_mask=coastal_buffer_mask)`. For this first pass, the coastal buffer is the **OSM coastline buffered by 1500 m and rasterised**. Later passes use our own shoreline.
2. `segment.clean_mask(water_mask, min_object_px=...)` with the value from `params.yaml`: 10 for S2, 3 for Landsat.
3. Find the seed pixel and extract the sea:
```python
import rasterio
from pyproj import Transformer

# Convert the sea seed from longitude/latitude (EPSG:4326) to UTM metres (EPSG:32749).
# always_xy=True means: give the coordinates as (longitude, latitude), i.e. (x, y).
degrees_to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32749", always_xy=True)
seed_x, seed_y = degrees_to_utm.transform(110.47, -6.875)

# Which pixel contains that point?
seed_row, seed_col = rasterio.transform.rowcol(profile["transform"], seed_x, seed_y)

sea_mask = segment.extract_sea(cleaned_water_mask, seed_row, seed_col, erosion_radius=2)
land_mask = valid_mask & ~sea_mask      # & means AND, ~ means NOT: usable pixels that are not sea
```
4. Check the numbers: `print(thresholds_used, sea_mask.sum(), land_mask.sum())`.
5. Write `processed/<scene_key>_sea.tif` (uint8) and append the threshold to `outputs/tables/thresholds.csv`.
6. **F6**: a panel showing W → cleaned → eroded → seed component → Sea for the 2026 S2 scene.

**Done when:**
- In all four scenes, the open sea is a single component.
- Zooming into three known tambak areas shows the ponds are **not** included in the sea.
- The thresholds are recorded.

**Commit:** `segment: MNDWI -> buffer Otsu -> morphology -> sea extraction (MVP)`

### Step 2.3 — First change number `[M3]` · Thu 26
- [ ] Compute the preliminary loss in hectares as (Land₂₀₁₆ ∧ Sea₂₀₂₆ ∧ valid in both) × pixel area / 10 000, for each sensor.
- [ ] Make an overlay figure of the 2016 and 2026 Sea-mask boundaries on the 2026 image. Label everything **"preliminary"**.

### Step 2.4 — Progress 1 slides `[M4 merges; each member makes their own slides]` · Thu 26
Follow the outline in `04` §4:

| Slide content | Made by |
|---|---|
| Problem and questions | M4 |
| AOI | M1 |
| Scene table and tide matching | M1 |
| Exploration | M2 |
| MVP masks and first number | M2 and M3 |
| Problems and plan | M4 |

- [ ] Rehearse once with a 7-minute timer on Thursday night.
- [ ] Update `CONTRIBUTIONS.md`.

### Step 2.5 — Present and record feedback `[All]` · Fri 27, or the announced date
- [ ] Immediately after presenting, write `docs/feedback_progress1.md` as a table of comment → action → owner → due date. Fold any change into the plan before Saturday.

**Phase 2 checkpoint:** first result presented ✓ · feedback logged ✓

---

## Phase 3 — Full pipeline and baseline (Sat 28 Nov – Tue 1 Dec)

These four lanes run **in parallel**:

| Lane | Sat 28 | Sun 29 | Mon 30 | Tue 1 |
|---|---|---|---|---|
| M1 | Co-registration (3.1) | Remaining scenes (3.2) | Remaining scenes, support M2 | Phase-correlation figure, help M4 |
| M2 | E1 (3.4) | E3 | E4, E2, then final masks (3.5) | E6 |
| M3 | Contour functions (3.6) | Contours on MVP | Transect baseline (3.7), all shorelines | E5, Douglas–Peucker |
| M4 | Points and training polygons (3.3a–b) | Label 2026 (3.3c) | Label 2016, kappa check (3.3d) | Reference shorelines (3.3e) |

### Step 3.1 — Co-registration `[M1]` · Sat 28
1. [ ] Implement `phase_correlation(reference_image, moving_image, upsample_factor)`:
   - Multiply both images by a 2D Hann window.
   - F = fft2(ref), G = fft2(mov).
   - R = F·conj(G) / |F·conj(G)|, adding a small epsilon to the denominator.
   - r = real(ifft2(R)). The integer shift is the argmax, with values past N/2 wrapped to negative.
   - For the sub-pixel part, fit a parabola through the peak and its neighbours on each axis.
2. [ ] **Tests:**
   - `np.roll(img, (3, -2))` recovers (3, −2) with the correct sign.
   - On real data, the result is within 0.1 px of `skimage.registration.phase_cross_correlation(ref, mov, upsample_factor=10)`. Note that skimage returns the shift that registers *mov* onto *ref*, so check the sign.
3. [ ] Draw a **stable window** of about 2 × 2 km in QGIS, inland (villages and roads), well away from the eroding coast. Save it as `data/vectors/coreg_window.geojson`.
4. [ ] Use the Sobel gradient magnitude of NIR inside that window, which is more stable across seasons than raw NIR. Use 2026 as the reference for each sensor.
5. [ ] If |shift| > 0.5 px, apply `apply_shift` to every band (order 1) and every mask (order 0).
6. [ ] Write `outputs/tables/coreg_shifts.csv` with columns `scene_key, dx_px, dy_px, shift_m, applied`.
7. [ ] Cross-sensor check: reproject the S2 2026 NIR onto the **Landsat grid** with `Resampling.average`, then phase-correlate it against Landsat 2026.

**Done when:** every scene has a row in the shift table, and the largest shift (in metres) is known. It becomes `E_reg`.
**Commit:** `geometry: own FFT phase correlation; co-registration table`

### Step 3.2 — Remaining scenes `[M1]` · Sat 28 – Sun 29
- [ ] Run steps 1.2–1.6 and 3.1 for every remaining primary, pair-check and tide-check scene.

### Step 3.3 — Baseline `[M4, plus a second annotator]` · Sat 28 – Tue 1
**3.3a — Generate the evaluation points (Sat morning, before anyone draws more training polygons)**

1. [ ] Set the QGIS project CRS to EPSG:32749. Load the AOI, the OSM coastline and the draft MVP Sea masks.
2. [ ] Polygonise the draft 2026 Sea mask (Raster → Conversion → Polygonize) and dissolve it into one *water* polygon. *Land* = AOI minus water.
3. [ ] **Coastal zone:** buffer the OSM coastline and the 2016 and 2026 draft boundaries by 1500 m, dissolve, and clip to the AOI. **Other zone** = AOI minus the coastal zone.
4. [ ] Intersect the zones with water and land to get **4 strata**, each dissolved into one feature.
5. [ ] Processing Toolbox → **Random points in polygons**:
   - points per stratum: coastal-water 80, coastal-land 80, other-water 20, other-land 20
   - minimum distance: 30 m
   - random seed: 2026
6. [ ] Merge the four outputs, add an `id` field, and save `id` → `stratum` as `data/baseline/strata_2026.csv`.
7. [ ] **Delete the `stratum` field** from the copy that will be labelled. The labeller must not see the algorithm's opinion.
8. [ ] Add the protocol fields: `year, label, subclass, confidence, source, source_date, annotator`.
9. [ ] Under Layer Properties → Attributes Form, set **Value Map** widgets for `label`, `subclass` and `confidence` so they become drop-downs.
10. [ ] Repeat with the 2016 draft mask and **seed 2027** to make the 2016 set.

**3.3b — Training polygons (Sat)**
1. [ ] Extend `train_polygons_2026.geojson` (started in step 1.9) and create `train_polygons_2016.geojson` to **10–20 polygons per class**.
2. [ ] Include the hard cases: turbid nearshore water, tambak water, wet mudflat and mangrove fringe.
3. [ ] Stay **at least 50 m away from every evaluation point**. Buffer the points by 50 m and use the buffer as a no-draw layer.

**3.3c — Blind labelling (Sun 2026, Mon 2016)**
- **Imagery in QGIS:**
  - the same-date S2 image in false colour (NIR-R-G), SWIR composite and true colour, with a 2–98% stretch
  - an XYZ tile layer of Esri World Imagery, for the current view only
- **Historical imagery:** export the points to KML and open them in **Google Earth Pro** to use the historical slider. Use Esri **Wayback** for near-date high-resolution imagery.
- **For each point,** set `label`, `subclass` and `confidence`, plus `source` and `source_date` for the image you actually used, and `annotator`.
- **Expected effort:** about 30 s per point, so roughly 2 hours per epoch.
- **2016:** high-resolution coverage is sparse. Rely on the S2 and Landsat composites and expect more points at `confidence = 1`.
- **Save** as `data/baseline/points_2026.geojson` and `points_2016.geojson` in EPSG:4326.

**3.3d — Inter-annotator check (Mon)**
1. [ ] Take 50 random point ids (seed 2026).
2. [ ] Give the second annotator a copy with the label fields **emptied**.
3. [ ] They label it independently and save it as `points_2026_annotator2.geojson`. Kappa is computed in step 4.3.

**3.3e — Reference shorelines (Tue)**
1. [ ] Create a line layer in EPSG:32749 and work at 1:5000.
2. [ ] Trace the **open-sea** edge on the same-date S2 false colour. Do not trace pond edges. Cover at least the Timbulsloko segment, and the whole AOI coast if time allows.
3. [ ] Save as `ref_shoreline_2016.geojson` and `ref_shoreline_2026.geojson`.
4. [ ] Log the image date and how long it took in `BASELINE_PROTOCOL.md` §6.

**Done when:**
- 200 labelled points exist for 2026 and for 2016.
- The 50 double-labelled points exist.
- Reference shorelines exist for both years.
- The training polygons are separate from the evaluation points.

**Commit:** `baseline: 2026/2016 points, training polygons, reference shorelines`

### Step 3.4 — Segmentation experiments `[M2]` · Sat 28 – Tue 1
**Common template, used by every experiment:**
- One function per experiment in `notebooks/04_segmentation_experiments.ipynb`. It loops over variants and scenes and returns a table.
- Every table is saved as `outputs/tables/E#_<name>.csv` with these columns:
  - `experiment, variant, scene_key, threshold, OA, F1, kappa, leaked_ha, rmse_m, notes`
- Each experiment ends with one Markdown **Analisis** paragraph and a decision. Write the winner into `params.yaml`.
- **Tune on 2026, test on 2016.** Choose variants using the 2026 points (until they are labelled, use the training polygons and visual checks). Report 2016 as the independent check. This avoids "we tuned on our own test set".

| Order | Experiment | What to run | Decision written to |
|---|---|---|---|
| 1 (Sat–Sun) | **E1** feature selection | Each band and each index: M and Fisher ratio from the training polygons, class histograms, and F1 after Otsu → **T2** | `indices.main` |
| 2 (Sun) | **E3** threshold rule | fixed 0, global Otsu, buffer Otsu, multi-Otsu (3 classes, water = top class), hysteresis (low/high = Otsu ∓ 0.05) → **T3** threshold per scene | `segmentation.threshold_method` |
| 3 (Mon) | **E4** sea extraction | r = 0, 1, 2, 3, plus `region_grow`. `leaked_ha` = Sea area landward of the reference shoreline. Until that exists, use the inland side of the OSM coastline minus 500 m | `segmentation.sea_erosion_radius` |
| 4 (Mon) | **E2** denoising | none, Gaussian σ = 1, median 3, bilateral d = 5, FFT low-pass. Add the count of small components and the sinuosity | `preprocessing.denoise` |
| 5 (Tue) | **E6** SWIR resampling (S2 only) | nearest, bilinear and cubic MNDWI at 10 m, plus NDWI at native 10 m. Use F1, plus RMSE once the reference shoreline exists | `preprocessing.swir_resampling` |

- [ ] One extra figure for the report: Otsu on a **histogram-equalised** image vs on the raw index, showing why enhancement is for display only (`02` §1).

**Commit, after each experiment:** `E3: buffer Otsu wins (F1 0.xx vs 0.yy); set as default`

### Step 3.5 — Final sea and land masks for every epoch `[M2]` · Mon 30
- [ ] Re-run the winning chain on every scene with the coastal buffer **rebuilt from our own MVP shoreline** instead of OSM.
- [ ] Write `processed/<scene_key>_{sea,land}.tif`.
- [ ] Tell M3 in `standup` as soon as these are written.

### Step 3.6 — Boundaries and vectors `[M3]` · Sat 28 – Tue 1
| Function | How | Pitfall |
|---|---|---|
| `pixel_boundary(sea_mask)` | `cv2.findContours(sea_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)` | OpenCV returns **(x, y) = (col, row)**. Swap to (row, col) |
| `subpixel_shoreline(index_image, threshold_value, sea_mask, band_width_px)` | `skimage.measure.find_contours(smoothed_index, level=threshold_value)` returns (row, col) floats. Keep points within `band_width_px` of the Sea boundary, using the EDT of the boundary sampled at each point | Pond edges also produce contours. That is what the band filter removes |
| `canny_boundary(index_image, sigma, sea_mask, band_width_px)` | `skimage.feature.canny(index_image, sigma=sigma)` AND the band around the Sea boundary | Canny fires on bunds. The same band filter applies |
| `to_linestring(row_col_points, transform)` | `rasterio.transform.xy(transform, rows, cols, offset="center")` | Using corners instead of centres shifts every line by half a pixel: **5 m on S2, 15 m on Landsat** |
| `simplify(line, tolerance_m)` | `line.simplify(tolerance_m, preserve_topology=False)` | The tolerance is in metres. 0.5 px is 5 m on S2 and 15 m on Landsat |

- [ ] Remove pieces that touch the AOI edge or invalid pixels (invalid dilated by 1). Keep the longest segment or segments, at least 1 km each.
- [ ] Save `outputs/vectors/shoreline_{sensor}_{year}.geojson`. Write files in EPSG:4326 (`gdf.to_crs(4326)`) and compute in EPSG:32749.
- [ ] **F8:** every shoreline from 2016 to 2026 overlaid on the 2026 image.
- [ ] **E5 (Tue)**, once the reference shorelines exist: pixel boundary vs sub-pixel vs Canny. Report the mean distance and RMSE to the reference along transects (or by EDT sampling until transects exist), and make the **F7** zoom figure.
- [ ] Douglas–Peucker: plot vertex count and error against ε ∈ {0.5, 1, 2} px.

**Commit:** `contour: pixel/sub-pixel/Canny boundaries, shorelines as GeoJSON`

### Step 3.7 — Transect baseline ⛔ `[M3]` · Mon 30
1. [ ] In QGIS, load every shoreline and find the most landward one (probably 2026).
2. [ ] Create a new line layer in EPSG:32749. Draw a smooth line **200–500 m landward** of that shoreline, roughly parallel to the coast, and **from south-west to north-east**. Drawn in that direction, the sea is on the **left**, which matches `make_transects(..., seaward_side="left")`.
3. [ ] Run Processing → **Smooth** (3–5 iterations) to remove kinks. Sharp bends make neighbouring transects cross.
4. [ ] Check that the baseline never crosses a shoreline, and that 4 km transects reach open sea.
5. [ ] Save as `data/vectors/baseline.geojson` (EPSG:4326).
6. [ ] **Village segments.** OSM has no village polygons, so decide the transect-id ranges for Bedono, Timbulsloko and Surodadi:
   - **Preferred:** a BIG batas-desa layer, if one can be obtained.
   - **Otherwise:** midpoints between the village centres, using the OSM or Google Maps village points.

   Write the ranges into `params.yaml` and document the choice in the report:
```yaml
change:
  segments: {bedono: [0, 0], timbulsloko: [0, 0], surodadi: [0, 0]}   # transect id ranges, fill in
```

**Fallback** if QGIS time runs out: heavily smooth the 2016 shoreline and offset it 1–2 km inland with `shapely`'s `offset_curve`.
**Commit:** `vectors: transect baseline and village segment ranges`

**Phase 3 checkpoint (Tue 1 night):**
- shorelines for every epoch and both sensors ✓
- baseline points, kappa set and reference shorelines ✓
- E1–E6 tables with decisions ✓
- co-registration table ✓
- transect baseline ✓

---

## Phase 4 — Change, descriptors, evaluation and Progress 2 (Wed 2 – Thu 3 Dec)

### Step 4.1 — `change.py` `[M3]` · Wed 2
| Function | How | Test |
|---|---|---|
| `make_transects` | Points every 50 m with `baseline.interpolate(d)`. The tangent comes from the points at d ± 1 m. Rotate it +90° for the left normal and build `LineString([p, p + n·L])` | A baseline from (0,0) to (1000,0) gives 21 transects pointing +y |
| `intersect_transects` | `transect.intersection(shoreline)` → Point or MultiPoint. Distance = `transect.project(pt)`. Rule `seaward` = the largest. Flag transects with several crossings | A shoreline at y = 300 gives 300 for every transect |
| `change_metrics` | Decimal years from `load_scenes_table`. NSM, SCE, EPR, and LRR via `scipy.stats.linregress`, with CI = slope ± t₀.₉₇₅,ₙ₋₂ · stderr | d = 1000 − 10(t − 2016) gives EPR = LRR = −10 and R² = 1 |
| `edt_displacement`, `hausdorff` | `distance_transform_edt(~shore0_raster) · pixel` sampled at the t₁ vertices, negative on t₀ land. Hausdorff = max of `scipy.spatial.distance.directed_hausdorff` in both directions | Two parallel lines 30 m apart give 30 for both |
| `area_change` | loss = land₀ ∧ sea₁ ∧ valid, gain = sea₀ ∧ land₁ ∧ valid. ha = n · pixel² / 10 000. 2 × 2 transition matrix | One S2 pixel = 0.01 ha. One Landsat pixel = 0.09 ha |

**Outputs:**
- `outputs/tables/transects_{sensor}.csv`
- `outputs/vectors/transects_{sensor}.geojson`, carrying NSM, EPR and LRR
- **T6**, summarised per segment
- **T7**, loss, gain and net per period and cumulative
- **F9**, **F10** and **F11**
- **E7**: transects vs EDT vs Hausdorff, with a sentence on where and why they disagree

**Commit:** `change: transects, NSM/SCE/EPR/LRR, EDT/Hausdorff, area change`

### Step 4.2 — `descriptors.py` `[M3]` · Wed 2 – Thu 3
| Function | How | Test |
|---|---|---|
| `freeman_chain_code` | Step between consecutive ordered boundary pixels → code using `FREEMAN_DIRECTIONS`. Rows increase **downwards**, so "north" is drow = −1 | A 3 × 3 square traced clockwise gives the expected 8 codes |
| `chain_first_difference` | (c[i+1] − c[i]) mod 8 | Rotating a shape 90° leaves it unchanged |
| `chain_min_rotation` | The lexicographically smallest cyclic rotation (the shape number) | Changing the start point leaves it unchanged |
| `chain_histogram` | Normalised 8-bin histogram plus Shannon entropy in bits (maximum 3) | A straight E–W line gives entropy 0 |
| `chain_length` | (even codes + √2 · odd codes) · pixel size | A diagonal of n steps gives n·√2·px |
| `resample_curve` | `np.interp` of x and y over cumulative arc length, giving N = 512 points | Equal segment lengths |
| `fourier_descriptors` | z = x + iy, **mirror** to `concat(z, z[::-1])`, FFT / len. Drop a₀, divide by \|a₁\|, take magnitudes | Reconstruction with all harmonics returns the input (error < 1e-9) |
| `reconstruct_fd`, `fd_roughness` | Keep harmonics −K…K. Roughness = 1 − energy(\|k\| ≤ K) / total, excluding a₀ | A smooth arc gives roughness near 0 |
| `shape_metrics`, `patch_props` | Length, sinuosity, compactness. `skimage.measure.regionprops` on the labelled loss mask | Values in the expected range |

- [ ] Clip every year's shoreline to the **same alongshore window**, between two fixed transects of the Timbulsloko segment, before computing descriptors.
- [ ] Figures **F12** (direction histograms 2016 vs 2026) and **F13** (reconstructions with K = 4, 8, 16, 32, and roughness per year), plus a per-epoch descriptor table.

**Commit:** `descriptors: chain code + invariants, Fourier descriptors, shape and patch metrics`

### Step 4.3 — `evaluate.py` and the evaluation `[M4, with M2]` · Wed 2 – Thu 3
1. [ ] Implement `confusion`, `classification_metrics` and `cohen_kappa`. **Test** with TP = 90, FP = 10, FN = 5, TN = 95, which must give OA 0.925, P 0.900, R 0.947, F1 0.923 and κ 0.850.
2. [ ] **Sample masks at the points.** Convert the points from lon/lat to UTM, then `rowcol`. Use the Landsat pixel for Landsat masks.
3. [ ] **Metrics:**
   - per method and epoch → **T5**
   - per subclass, showing which surface types fail
   - with and without `confidence = 1`
   - **inter-annotator κ** on the 50 double-labelled points
4. [ ] **Stratified sampling note.** Water and land were sampled 50/50 whatever their area, so also give the **area-weighted** overall accuracy, using the stratum areas from `strata_*.csv` (Olofsson et al. 2014). Expect this to come up in Q&A.
5. [ ] **Shoreline errors.** Compute the signed distance, extracted minus reference, along each transect. Report bias, MAE, RMSE and P95. That RMSE becomes `E_pos`.
6. [ ] **E8:** for the near-same-date Landsat/S2 pair, report the mean offset, Δha, and the correlation of NSM per transect between sensors → **F15**.
7. [ ] **E9:** from the tide-check pair, Δx per transect gives tan β = Δh / median Δx, and that gives `E_tide = |Δh| / tan β` for every scene. If E9 is unusable, use the literature slope from step 0.10.
8. [ ] **Uncertainty T8:** E = √(E_pos² + E_reg² + E_tide²) per shoreline. U_EPR = √(E₀² + E₁²) / Δt. Area ± shoreline length × E. Report the **% of transects with significant retreat**.
9. [ ] **F14:** confusion matrices for the best method and for the plain baseline method.

**Commit:** `evaluate: confusion metrics, kappa, shoreline RMSE, E8/E9, uncertainty budget`

### Step 4.4 — Progress 2 `[All]` · Wed 2 – Thu 3
- [ ] Prepare the slides from `04` §4. Show preliminary numbers **with uncertainty**, for example "−xx ± yy m".
- [ ] Present, then write `docs/feedback_progress2.md` in the same comment → action → owner → due format as Progress 1.

### Step 4.5 — Stretch go/no-go `[All]` · Thu 3 evening
- **Go** only if every item in the Phase 3 and Phase 4 checklists is ticked.
- If go: M2 builds the RF/SVM classifier (**E10**, at most one day) and M3 builds the Streamlit app (at most half a day).
- If anything is missing: **no stretch**. Spend the time on analysis and writing.

---

## Phase 5 — Analysis, notebook and report (Fri 4 – Sun 6 Dec)

### Step 5.1 — Assemble the submission notebook `[each owner fills their section; M1 integrates]` · Fri 4
- [ ] Copy the cells from the working notebooks into `Tubes_PCD_Timbulsloko.ipynb`, sections 0–11 (`04` §2). Every technique follows the pattern: Markdown *why* → code → before/after figure → **Analisis** with numbers.
- [ ] Put `RECOMPUTE = False` at the top. Slow steps then load cached results from Drive, while the code that produced them is still shown.
- [ ] Run **Runtime → Restart and run all** on a fresh Colab runtime. Fix every error, and record the runtime, which should be under about 10 minutes.
- [ ] `grep -rn "NotImplementedError" src/` must return nothing, except unused stretch functions, and those should be deleted.

### Step 5.2 — Final figures and tables `[M3 figures, M4 tables]` · Fri 4
- [ ] Regenerate F1–F15 and T1–T8 (`03` §6) from the final parameters, with the same style, 200 dpi, and **attribution visible on every figure**. Check each one by eye.
- [ ] Save each table as a CSV in `outputs/tables/` and also as a formatted copy for the report.

### Step 5.3 — Comparative analysis and conclusion `[M4 leads; everyone writes their part]` · Fri 4 – Sat 5
- [ ] **T4:** E1–E10 → the winner of each, the metric, and **why**, in terms of the spectral or geometric reason. This is the "Rekomendasi teknik terbaik" section.
- [ ] Answer each rumusan masalah with numbers. Template:
  > Garis pantai Desa Timbulsloko mundur rata-rata **X m** (median Y m, maksimum Z m) selama 2016–2026, dengan laju EPR **A ± B m/tahun** dan LRR **C m/tahun** (95% CI D–E). Luas daratan yang hilang **F ± G ha**, yang bertambah H ha, sehingga neto −I ha. Sebanyak J% transek menunjukkan kemunduran yang signifikan.
- [ ] Compare against `docs/literature_numbers.md` and explain any differences: period, data, method, tide.

### Step 5.4 — Report `[M4 leads]` · Fri 4 – Sun 6
| Section | Writer |
|---|---|
| Abstrak, Pendahuluan, Tinjauan Pustaka, Kesimpulan | M4 |
| Data & Metodologi: data and preprocessing | M1 |
| Data & Metodologi: indices and segmentation | M2 |
| Data & Metodologi: representation and change | M3 |
| Hasil & Pembahasan | Each owner writes their own results. M4 writes the discussion (`03` §5) |

- [ ] **Sat 5, 18:00:** every section drafted in the shared doc.
- [ ] **Sat 5, night:** M4 merges the sections and cuts them to the page limit.
- [ ] **Sun 6, morning:** everyone proofreads, checking that the numbers match the final tables.
- [ ] **Sun 6, 18:00:** report freeze. Export to `reports/laporan.pdf`.
- [ ] **References:** 3–5 or more accredited papers, including the SINTA ones, plus the Katadata item from 7 Oct 2026. Use one citation style, whichever the asisten specifies. Check every DOI.

### Step 5.5 — Code and repo cleanup, code freeze `[M1 leads]` · Sat 5, freeze at 22:00
- [ ] Every function has a full docstring, `pytest -q` passes, and dead code is removed.
- [ ] **Pin the versions** from the final Colab run:
```bash
pip freeze | grep -iE "^(numpy|scipy|pandas|matplotlib|pyyaml|rasterio|pyproj|shapely|geopandas|scikit-image|opencv-python-headless)=="
```
  Paste the output into `requirements.txt`.
- [ ] **README:** set the status to final, add the key numbers and one result figure, the Drive link, run instructions and the team table.
- [ ] Finish `CONTRIBUTIONS.md`.
- [ ] **Tag** the frozen state:
```bash
git tag v1.0-submission && git push origin v1.0-submission
```

### Step 5.6 — Final slides and mock Q&A `[All]` · Sun 6
- [ ] Build the final deck from `04` §4. Each member presents their own part.
- [ ] **Mock Q&A.** Each member draws 5 random questions from the `04` §5 table and answers each in at most 1 minute, without notes. Anyone who stalls studies that stage tonight. The individual grade depends heavily on Q&A.
- [ ] Rehearsal #1 with a timer.

---

## Phase 6 — Submission (Mon 7 Dec) `[M1 submits, all verify]`
1. [ ] Create the Drive submission folder with:
   - the notebook (`.ipynb` **with outputs**)
   - `laporan.pdf`
   - the slides
   - `data/` (AOI, baseline, raw AOI clips and the key interim and processed rasters)
   - a `README` holding the GitHub link
2. [ ] Set the sharing to what the asisten specified: "anyone with the link can view", or shared with the dosen's address.
3. [ ] **Test as an outsider.** Another member, using their own account, opens the link and runs the notebook from top to bottom.
4. [ ] Submit the link on the course platform **before the deadline**, and screenshot the confirmation.
5. [ ] Push nothing to `main` after submitting. The `v1.0-submission` tag marks what was graded.

## Phase 7 — Final presentation (week 16) `[All]`
- [ ] Rehearsal #2: 10–15 minutes with a timer and slide timings per member.
- [ ] Bring a backup: the PDF of the slides on Drive **and** on a USB stick, plus a laptop with the notebook already run, in case of a live-demo question.
- [ ] In Q&A, answer with **our** numbers, for example "the co-registration shift was 0.2 px, which is 2 m, far below the 40 m retreat". If unsure, say what you would check and how.

---

## Appendix A — Daily stand-up (group chat, 15 minutes)
```
[name] [date]
Done:     ...
Next:     ...
Blocked:  ... (who can unblock?)
```
M4 keeps a running list of blockers and raises anything older than a day.

## Appendix B — Git routine
```bash
git switch main && git pull
```
```bash
git switch -c feat/<module>-<thing>
```
```bash
git add <files> && git commit -m "<module>: <what changed>"
```
```bash
git push -u origin feat/<module>-<thing>
```
Then open a pull request on GitHub. Another member reviews it, it is merged, and the branch is deleted.

- **Working notebooks:** one owner per notebook. Clear the outputs before committing (Edit → Clear all outputs), because notebook outputs cause merge conflicts.
- **Submission notebook:** only M1 commits it, and its outputs are committed **once**, at the code freeze.
- Small, frequent commits are better than one huge commit. They make the contribution history visible.
- Never commit rasters. `.gitignore` already blocks `*.tif` outside `data/processed/`.

## Appendix C — Function build order
| Due | M1 | M2 | M3 | M4 |
|---|---|---|---|---|
| Mon 23 | `io.*`, `radiometry.*` | `enhance.*`, `viz` helpers | Read up on contours and DSAS; QGIS ready | Literature, `evaluate.confusion/metrics/kappa` |
| Tue 24 | `geometry.reproject_to_grid`, `resample` | `indices.*` | `contour.to_linestring`, `simplify` | Baseline protocol dry run in QGIS |
| Thu 26 | — | `segment.otsu`, `threshold`, `clean_mask`, `extract_sea` | `change.area_change` (preliminary) | Progress 1 slides |
| Sat 28 | `geometry.phase_correlation`, `apply_shift` | `indices.separability_m`, `fisher_ratio` (E1) | `contour.pixel_boundary`, `subpixel_shoreline`, `canny_boundary` | Points, training polygons |
| Mon 30 | — | `segment.region_grow` (E4), `enhance.denoise`, `fft_lowpass` (E2) | Transect baseline | Labelling |
| Wed 2 | — | Stretch, only if go | `change.*`, `descriptors.*` | `evaluate.shoreline_errors`, `tide_error`, `uncertainty_budget`, `epr_uncertainty`, `significant_change` |

## Appendix D — Troubleshooting
| Problem | What to do |
|---|---|
| No clear 2026 dry-season scene | Widen to Apr–Nov 2026 and flag it. Otherwise use 2025 as the end epoch and rename the period honestly |
| No scene within ±0.15 m tide for an epoch | Take the closest, flag it in `scenes.csv`, and make sure its E_tide is in the uncertainty budget |
| GEE access not approved | Use Route B (USGS and CDSE) for everything. Step 1.5 handles the grid |
| Reflectance looks wrong (sea NIR > 0.1, or negatives) | Check for the S2 offset being missing or applied twice, and the Landsat scale/offset. Re-run step 1.4's plausibility check |
| Sea floods into the tambak | Raise the erosion radius r. Check that the seed is really in the open sea. Inspect where the leak happens and look at the bund width there |
| Otsu threshold far from 0 or jumping between years | The histogram is unbalanced. Use buffer Otsu and check the buffer covers both water and land. Plot the histogram with the threshold marked |
| Shoreline has many crossings on one transect | Use the `seaward` rule and flag the transect. Exclude flagged transects from the statistics, and say how many |
| Two epochs show 20–30 m of change on the stable inland window | Misregistration. Re-run step 3.1 and apply the shift |
| Colab runs out of RAM | Process one scene at a time and `del` the large arrays. The AOI is small, so this means a leak, such as keeping every stack in a list |
| A member is absent for 2+ days | Their next item goes to the person who reviewed their last PR. Note it in `CONTRIBUTIONS.md` |
| Behind schedule | **Cut in this order:** stretch → E6 → E2 → Landsat epochs 2018 and 2022 → FD reconstruction figure. **Never cut:** tide handling, sea extraction, transects, baseline evaluation, uncertainty |
