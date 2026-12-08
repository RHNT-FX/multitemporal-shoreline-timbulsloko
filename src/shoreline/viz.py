"""Figures. Shared by everyone.

Brief rule: EVERY figure must show the data attribution text. Every plotting function in this
file calls add_attribution(), so a figure made with these helpers always has it.
"""
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from shoreline import config


# Attribution text per data source, exactly as the brief asks.
ATTRIBUTION = {
    "S2": "Contains modified Copernicus Sentinel data 2026",
    "L8": "Landsat imagery courtesy of the U.S. Geological Survey",
    "L9": "Landsat imagery courtesy of the U.S. Geological Survey",
    "OSM": "© OpenStreetMap contributors (ODbL)",
}


def add_attribution(ax: Axes, sensors: list[str], font_size: float = 6) -> None:
    """Write the attribution text in the bottom-right corner of a plot.

    Inputs:
        ax: the matplotlib plot area (axes) to write on.
        sensors: which data the plot shows, using the keys of ATTRIBUTION,
            for example ["S2"] or ["L8", "L9", "OSM"].
        font_size: text size in points.

    Landsat 8 and Landsat 9 have the same text; it is written only once.
    """
    texts_to_write = []
    for sensor_name in sensors:
        text = ATTRIBUTION[sensor_name]
        if text not in texts_to_write:
            texts_to_write.append(text)

    if len(texts_to_write) == 0:
        return

    all_text = "\n".join(texts_to_write)
    background_box = {
        "boxstyle": "round,pad=0.2",
        "facecolor": "black",
        "alpha": 0.45,
        "linewidth": 0,
    }

    ax.text(
        0.99,
        0.01,
        all_text,
        transform=ax.transAxes,
        horizontalalignment="right",
        verticalalignment="bottom",
        fontsize=font_size,
        color="white",
        bbox=background_box,
    )


def show_rgb(ax: Axes, rgb_image: np.ndarray, sensors: list[str], title: str = "") -> None:
    """Show a colour composite with its attribution.

    Inputs:
        ax: plot area to draw on.
        rgb_image: shape (rows, cols, 3), values already stretched to 0..1.
        sensors: data shown, for the attribution, e.g. ["S2"].
        title: plot title.
    """
    display_img = np.clip(np.nan_to_num(rgb_image, nan=0.0), 0.0, 1.0)
    ax.imshow(display_img)
    if title != "":
        ax.set_title(title, fontsize=10)
    ax.set_axis_off()
    add_attribution(ax, sensors)


def before_after(before_image: np.ndarray, after_image: np.ndarray, before_title: str,
                 after_title: str, sensors: list[str], colormap: str | None = None) -> Figure:
    """Side-by-side "before" and "after" images, each with its histogram underneath.

    The brief wants a before/after comparison for every technique.

    Returns:
        The matplotlib figure, so the notebook can save it with save_figure().
    """
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), gridspec_kw={"height_ratios": [2.2, 1.0]})

    ax_img_before = axes[0, 0]
    ax_img_after = axes[0, 1]
    ax_hist_before = axes[1, 0]
    ax_hist_after = axes[1, 1]

    if before_image.ndim == 3:
        ax_img_before.imshow(np.clip(np.nan_to_num(before_image, nan=0.0), 0.0, 1.0))
    else:
        ax_img_before.imshow(before_image, cmap=colormap)
    ax_img_before.set_title(before_title, fontsize=10)
    ax_img_before.set_axis_off()
    add_attribution(ax_img_before, sensors)

    if after_image.ndim == 3:
        ax_img_after.imshow(np.clip(np.nan_to_num(after_image, nan=0.0), 0.0, 1.0))
    else:
        ax_img_after.imshow(after_image, cmap=colormap)
    ax_img_after.set_title(after_title, fontsize=10)
    ax_img_after.set_axis_off()
    add_attribution(ax_img_after, sensors)

    before_valid = before_image[np.isfinite(before_image)].ravel()
    after_valid = after_image[np.isfinite(after_image)].ravel()

    if len(before_valid) > 0:
        ax_hist_before.hist(before_valid, bins=64, color="#3B82F6", alpha=0.8)
    ax_hist_before.set_title("Histogram (Sebelum)", fontsize=9)
    ax_hist_before.set_xlabel("Nilai piksel")
    ax_hist_before.set_ylabel("Frekuensi")

    if len(after_valid) > 0:
        ax_hist_after.hist(after_valid, bins=64, color="#F97316", alpha=0.8)
    ax_hist_after.set_title("Histogram (Sesudah)", fontsize=9)
    ax_hist_after.set_xlabel("Nilai piksel")
    ax_hist_after.set_ylabel("Frekuensi")

    fig.tight_layout()
    return fig


def change_map(ax: Axes, loss_mask: np.ndarray, gain_mask: np.ndarray, land_mask: np.ndarray,
               sensors: list[str], pixel_size_m: float = 30.0) -> None:
    """Change map (figure F10): land loss in red, land gain in blue, stable land and sea in grey.

    The legend shows the hectares of loss and gain.
    """
    rows, cols = land_mask.shape
    # Class codes: 0 = sea (light slate), 1 = stable land (muted grey), 2 = loss (red), 3 = gain (blue)
    class_grid = np.zeros((rows, cols), dtype=np.int32)
    class_grid[land_mask] = 1
    class_grid[loss_mask] = 2
    class_grid[gain_mask] = 3

    cmap = mcolors.ListedColormap(["#E2E8F0", "#94A3B8", "#DC2626", "#2563EB"])
    ax.imshow(class_grid, cmap=cmap, vmin=0, vmax=3, interpolation="nearest")

    pixel_ha = (float(pixel_size_m) * float(pixel_size_m)) / 10000.0
    loss_ha = float(np.sum(loss_mask)) * pixel_ha
    gain_ha = float(np.sum(gain_mask)) * pixel_ha

    patches = [
        mpatches.Patch(color="#DC2626", label=f"Daratan hilang: {loss_ha:.1f} ha"),
        mpatches.Patch(color="#2563EB", label=f"Daratan bertambah: {gain_ha:.1f} ha"),
        mpatches.Patch(color="#94A3B8", label="Daratan stabil"),
        mpatches.Patch(color="#E2E8F0", label="Laut terbuka"),
    ]
    ax.legend(handles=patches, loc="lower left", fontsize=8, framealpha=0.85)
    ax.set_title("Peta Perubahan Daratan (Loss / Gain)", fontsize=10)
    ax.set_axis_off()
    add_attribution(ax, sensors)


def transect_map(ax: Axes, transects: list, values: np.ndarray, sensors: list[str],
                 label: str = "EPR (m/yr)") -> None:
    """Transects coloured by a value such as EPR (figure F9).

    Use a red-white-blue colour scale with white at 0, so retreat and advance are easy to tell apart.
    """
    valid = values[np.isfinite(values)]
    if len(valid) > 0:
        max_abs = max(1.0, float(np.max(np.abs(valid))))
    else:
        max_abs = 1.0

    norm = mcolors.TwoSlopeNorm(vmin=-max_abs, vcenter=0.0, vmax=max_abs)
    cmap = plt.get_cmap("RdBu")

    for idx, line in enumerate(transects):
        val = float(values[idx])
        xs, ys = line.xy
        if np.isfinite(val):
            color = cmap(norm(val))
            ax.plot(xs, ys, color=color, linewidth=1.3)
        else:
            ax.plot(xs, ys, color="#CBD5E1", linewidth=0.6, linestyle="--")

    scalar_mappable = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    scalar_mappable.set_array([])
    plt.colorbar(scalar_mappable, ax=ax, label=label, fraction=0.035, pad=0.02)

    ax.set_aspect("equal")
    ax.set_xlabel("Easting (m, EPSG:32749)")
    ax.set_ylabel("Northing (m, EPSG:32749)")
    ax.set_title(f"Peta Transek — {label}", fontsize=10)
    add_attribution(ax, sensors)


def bland_altman_plot(ax: Axes, values_landsat: np.ndarray, values_s2: np.ndarray,
                      agreement_stats: dict, sensors: list[str]) -> None:
    """Bland-Altman plot comparing paired Landsat vs Sentinel-2 measurements (Proposal 6.6)."""
    valid = np.isfinite(values_landsat) & np.isfinite(values_s2)
    mean_vals = 0.5 * (values_landsat[valid] + values_s2[valid])
    diff_vals = values_landsat[valid] - values_s2[valid]

    ax.scatter(mean_vals, diff_vals, s=16, alpha=0.7, color="#1D4ED8")
    ax.axhline(agreement_stats["bias_m"], color="#DC2626", linestyle="-", label=f"Bias: {agreement_stats['bias_m']:.2f} m")
    ax.axhline(agreement_stats["loa_high_m"], color="#64748B", linestyle="--", label=f"+1.96 SD: {agreement_stats['loa_high_m']:.2f} m")
    ax.axhline(agreement_stats["loa_low_m"], color="#64748B", linestyle="--", label=f"-1.96 SD: {agreement_stats['loa_low_m']:.2f} m")
    ax.axhline(0.0, color="#0F172A", linewidth=0.7, alpha=0.5)

    ax.set_xlabel("Rerata Landsat & Sentinel-2 (m)")
    ax.set_ylabel("Selisih (Landsat − Sentinel-2) (m)")
    ax.set_title("Bland–Altman Konsistensi Antarsensor", fontsize=10)
    ax.legend(loc="upper right", fontsize=8)
    add_attribution(ax, sensors)


def save_figure(fig: Figure, file_name: str, dpi: int = 200) -> Path:
    """Save a figure as outputs/figures/<file_name>.png (PNG, as the brief recommends)."""
    figures_folder = config.output_dir("figures", create_folder=True)
    clean_name = file_name
    if clean_name.endswith(".png"):
        clean_name = clean_name[:-4]
    output_path = figures_folder / f"{clean_name}.png"
    fig.savefig(output_path, dpi=int(dpi), bbox_inches="tight")
    return output_path
