"""Inspect local GeoTIFF rasters in DATA_ROOT and audit metadata/scenes.csv.

Usage:
    DATA_ROOT="/path/to/pcd_timbulsloko" PYTHONPATH=src python scripts/inspect_local_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from shoreline import config
from shoreline import io
from shoreline import radiometry


def audit_local_rasters(limit_count: int = 0) -> pd.DataFrame:
    """Check each scene in scenes.csv against GeoTIFF files in DATA_ROOT."""
    scenes_df = io.load_scenes_table()
    rows = []

    processed_count = 0
    for _, row in scenes_df.iterrows():
        scene_key = str(row["scene_key"])
        raster_path = config.resolve_scene_raster(scene_key)
        if not raster_path.exists():
            rows.append({
                "scene_key": scene_key,
                "exists": False,
                "crs": "",
                "res_m": np.nan,
                "bands": 0,
                "dtype": "",
                "cloud_aoi_pct": np.nan,
                "path": str(raster_path),
            })
            continue

        with rasterio.open(raster_path) as src:
            crs_str = str(src.crs)
            res_m = float(src.res[0])
            band_count = int(src.count)
            dtype_str = str(src.dtypes[0])
            descriptions = list(src.descriptions)

        stack, _ = io.read_stack(raster_path)
        aoi_mask = np.ones((stack.shape[1], stack.shape[2]), dtype=bool)
        cloud_pct = np.nan

        if "QA_PIXEL" in descriptions:
            qa_idx = descriptions.index("QA_PIXEL")
            invalid = radiometry.landsat_qa_mask(stack[qa_idx])
            cloud_pct = io.compute_aoi_cloud_pct(invalid, aoi_mask)
        elif "SCL" in descriptions:
            scl_idx = descriptions.index("SCL")
            invalid = radiometry.s2_scl_mask(stack[scl_idx])
            cloud_pct = io.compute_aoi_cloud_pct(invalid, aoi_mask)
        else:
            prob_path = config.resolve_scene_raster(scene_key, suffix="_cloud_prob.tif")
            if prob_path.exists():
                prob_stack, _ = io.read_stack(prob_path)
                invalid = radiometry.s2_cloud_prob_mask(prob_stack[0], max_prob=0.4)
                cloud_pct = io.compute_aoi_cloud_pct(invalid, aoi_mask)

        rows.append({
            "scene_key": scene_key,
            "exists": True,
            "crs": crs_str,
            "res_m": res_m,
            "bands": band_count,
            "dtype": dtype_str,
            "cloud_aoi_pct": round(float(cloud_pct), 2) if np.isfinite(cloud_pct) else np.nan,
            "path": str(raster_path),
        })

        processed_count = processed_count + 1
        if limit_count > 0 and processed_count >= limit_count:
            break

    audit_df = pd.DataFrame(rows)
    out_csv = config.output_dir("tables", create_folder=True) / "01_local_data_audit.csv"
    audit_df.to_csv(out_csv, index=False)
    print(f"Audit saved to {out_csv} ({len(audit_df)} rows)")
    return audit_df


# Python fills in __name__ automatically.
# If you run this file directly (python scripts/inspect_local_data.py), __name__ is "__main__",
# so the block below runs. If another file imports this file, it is skipped.
if __name__ == "__main__":
    audit_local_rasters()
