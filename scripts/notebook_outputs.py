"""Read and display the reproducible outputs used by the final PCD notebooks."""
from io import BytesIO
from pathlib import Path
import os
import subprocess
import sys

import pandas as pd
from IPython.display import Image, Markdown, display
from PIL import Image as PillowImage


def project_paths(repo):
    """Resolve the team dataset and reproducible output directory."""
    default_data = repo.parent / "pcd_timbulsloko"
    data = Path(os.environ.get("DATA_ROOT", str(default_data))).expanduser().resolve()
    return data, repo / "data/interim/final-a4"


def prepare_outputs(repo, data, output):
    """Generate the shared analysis when its results have not been built."""
    if (output / "tables/ringkasan.json").is_file():
        print("Membaca hasil dari pipeline final A4.")
        return
    if not (data / "scenes.csv").is_file() and not (repo / "metadata" / "scenes.csv").is_file():
        raise FileNotFoundError("Atur DATA_ROOT ke folder GeoTIFF dan scenes.csv, atau sediakan metadata/scenes.csv.")
    runner = repo / "scripts/run_final_analysis.py"
    run = subprocess.run(
        [sys.executable, str(runner), "--repo", str(repo), "--data", str(data),
         "--output", str(output)],
        check=True,
        capture_output=True,
        text=True,
    )
    print(run.stdout, end="")


def show_table(rows, columns, digits=3):
    """Select result columns and use an em dash for a missing measurement."""
    selected = rows[list(columns)].rename(columns=columns).round(digits)
    display(selected.fillna("—").reset_index(drop=True))


def show_figure(figure_path, caption):
    """Embed a compact preview while leaving the full-resolution figure intact."""
    with PillowImage.open(figure_path) as source:
        preview = source.convert("RGB")
        preview.thumbnail((920, 780), PillowImage.Resampling.LANCZOS)
        encoded = BytesIO()
        preview.save(encoded, format="JPEG", quality=80)
    display(Markdown(f"**{caption}**"))
    display(Image(data=encoded.getvalue(), format="jpeg", embed=True, alt=caption))
