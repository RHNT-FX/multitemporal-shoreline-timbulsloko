"""Build blind-label reference panels and the presentation photo from DN rasters."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import image, pyplot as plt
import numpy as np
import rasterio

def stretch(rgb, gamma):
    """Percentile display transform. The analysis uses calibrated bands separately."""
    low, high = np.percentile(rgb, [2, 98], axis=(0, 1))
    return np.clip((rgb - low) / (high - low), 0, 1) ** gamma

def make_panels(data, output):
    """Plot the exact RGB and false-colour panels used by the first interpreter."""
    fig, axes = plt.subplots(2, 2, figsize=(13, 11))
    for row, key in enumerate(["2016_sentinel-2_20160613", "2026_sentinel-2_20260914"]):
        with rasterio.open(data / (key + ".tif")) as source:
            for col, triplet in enumerate([("B4", "B3", "B2"), ("B11", "B8", "B4")]):
                names = [source.descriptions.index(band) + 1 for band in triplet]
                rgb = source.read(names).transpose(1, 2, 0)
                plot = axes[row, col]
                plot.imshow(stretch(rgb, .7))
                plot.set_xticks(np.arange(0, 370, 25))
                plot.set_yticks(np.arange(0, 408, 25))
                plot.grid(alpha=.27)
                labels = ("RGB", "SWIR–NIR–merah")
                plot.set_title(key + " " + labels[col])
            if row == 1:
                cover = source.read([3, 2, 1]).transpose(1, 2, 0)
                image.imsave(output / "timbulsloko_sentinel_2026.png", stretch(cover, .72)[78:346, 71:350])
    fig.text(.5, .01, "Contains modified Copernicus Sentinel data 2026", ha="center")
    fig.tight_layout(rect=(0, .026, 1, 1))
    fig.savefig(output / "interpretasi_2016_2026.png", dpi=145)
    plt.close(fig)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--data", type=Path, required=True)
parser.add_argument("--figures", type=Path, required=True)
args = parser.parse_args()
make_panels(args.data, args.figures)
