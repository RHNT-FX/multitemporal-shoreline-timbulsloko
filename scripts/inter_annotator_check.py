"""Compare two annotators' labelled baseline GeoJSON files using Cohen's kappa.

Usage:
    PYTHONPATH=src python scripts/inter_annotator_check.py \
        --first data/baseline/points_2026_m1.geojson \
        --second data/baseline/points_2026_m2.geojson
"""
import argparse
from pathlib import Path

import geopandas as gpd
import numpy as np

from shoreline import evaluate


def compare_annotations(first_path: Path, second_path: Path) -> float:
    """Load two labelled GeoJSON files, match by id, and print Cohen's kappa."""
    first_gdf = gpd.read_file(first_path)
    second_gdf = gpd.read_file(second_path)

    merged = first_gdf.merge(second_gdf, on="id", suffixes=("_first", "_second"))
    valid_mask = (merged["label_first"].astype(str) != "") & (merged["label_second"].astype(str) != "")
    merged_valid = merged[valid_mask]

    if len(merged_valid) == 0:
        raise ValueError("No overlapping labelled points found between the two files")

    labels_1 = merged_valid["label_first"].to_numpy()
    labels_2 = merged_valid["label_second"].to_numpy()

    matches = int(np.sum(labels_1 == labels_2))
    total = int(len(labels_1))
    agreement_pct = 100.0 * float(matches) / float(total)
    kappa = evaluate.cohen_kappa(labels_1, labels_2)

    print(f"Shared points: {total}")
    print(f"Raw agreement: {matches}/{total} ({agreement_pct:.1f}%)")
    print(f"Cohen's kappa: {kappa:.4f}")
    return kappa


# Python fills in __name__ automatically.
# If you run this file directly (python scripts/inter_annotator_check.py), __name__ is "__main__",
# so the block below runs. If another file imports this file, it is skipped.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check inter-annotator Cohen's kappa")
    parser.add_argument("--first", type=Path, required=True)
    parser.add_argument("--second", type=Path, required=True)
    args = parser.parse_args()
    compare_annotations(args.first, args.second)
