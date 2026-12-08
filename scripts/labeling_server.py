"""Lightweight local web server for blind baseline point labelling (no algorithm mask shown).

Inspired by Kelompok 9B's labeling server, adapted to Timbulsloko's 200-point protocol
(data/baseline/BASELINE_PROTOCOL.md): displays dual panels (True Colour + False Colour NIR/SWIR)
from the GeoTIFF raster and lets an annotator step through points and save water/land + subclass.

Usage:
    DATA_ROOT="/path/to/pcd_timbulsloko" PYTHONPATH=src python scripts/labeling_server.py \
        --scene 2026_sentinel-2_20260914 \
        --points data/baseline/points_2026_unlabelled.geojson \
        --annotator M1 \
        --port 8765
"""
import argparse
import base64
import io as std_io
import json
from http.server import BaseHTTPRequestHandler
from http.server import HTTPServer
from pathlib import Path

import geopandas as gpd
import numpy as np
from PIL import Image
from rasterio import transform as rtransform

from shoreline import config
from shoreline import enhance
from shoreline import io
from shoreline import radiometry


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<title>Blind Baseline Labelling — Timbulsloko</title>
<style>
  body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 16px; }
  .wrap { display: grid; grid-template-columns: 1fr 320px; gap: 16px; max-width: 1200px; margin: auto; }
  .panels { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .card { background: #1e293b; border-radius: 8px; padding: 12px; }
  canvas { width: 100%; border: 1px solid #334155; border-radius: 4px; image-rendering: pixelated; }
  button { padding: 8px 12px; margin: 4px 2px; border: none; border-radius: 6px; cursor: pointer; font-weight: 600; }
  .btn-water { background: #0284c7; color: white; }
  .btn-land { background: #16a34a; color: white; }
  .btn-nav { background: #475569; color: white; }
  select, input { width: 100%; padding: 6px; margin: 4px 0 10px 0; border-radius: 4px; border: 1px solid #475569; background: #0f172a; color: #e2e8f0; }
  .meta { font-size: 13px; color: #94a3b8; }
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h3 style="margin-top:0">Pelabelan Buta Baseline (Tanpa Masker Algoritma)</h3>
    <div class="panels">
      <div><div class="meta">True Colour (R-G-B)</div><canvas id="cvTrue" width="420" height="420"></canvas></div>
      <div><div class="meta">False Colour (NIR-SWIR1-Red)</div><canvas id="cvFalse" width="420" height="420"></canvas></div>
    </div>
    <p class="meta" id="statusLine">Memuat data...</p>
  </div>
  <div class="card">
    <h4 style="margin-top:0">Titik #<span id="ptId">-</span> (<span id="ptIdx">0/0</span>)</h4>
    <div class="meta" id="ptInfo">-</div>
    <hr style="border-color:#334155">
    <label>Subclass</label>
    <select id="subclass">
      <option value="open_sea">open_sea</option>
      <option value="tambak">tambak</option>
      <option value="mangrove">mangrove</option>
      <option value="mudflat">mudflat</option>
      <option value="built">built</option>
      <option value="other">other</option>
    </select>
    <label>Confidence (1=unsure, 2=likely, 3=certain)</label>
    <select id="confidence">
      <option value="3">3 - Certain</option>
      <option value="2">2 - Likely</option>
      <option value="1">1 - Unsure / Mixed</option>
    </select>
    <div>
      <button class="btn-water" onclick="saveLabel('water')">1: WATER</button>
      <button class="btn-land" onclick="saveLabel('land')">2: LAND</button>
    </div>
    <div style="margin-top:10px">
      <button class="btn-nav" onclick="step(-1)">&larr; Prev</button>
      <button class="btn-nav" onclick="step(1)">Next &rarr;</button>
    </div>
  </div>
</div>
<script>
let state = { points: [], idx: 0, width: 1, height: 1 };
const imgTrue = new Image();
const imgFalse = new Image();

function draw() {
  const pt = state.points[state.idx];
  if (!pt) return;
  document.getElementById('ptId').innerText = pt.id;
  document.getElementById('ptIdx').innerText = (state.idx + 1) + '/' + state.points.length;
  document.getElementById('ptInfo').innerText = 'Stratum: ' + pt.stratum + ' | Label: ' + (pt.label || 'belum') + ' (' + (pt.subclass || '-') + ')';
  if (pt.subclass) document.getElementById('subclass').value = pt.subclass;
  if (pt.confidence) document.getElementById('confidence').value = String(pt.confidence);

  for (const [cvId, im] of [['cvTrue', imgTrue], ['cvFalse', imgFalse]]) {
    const cv = document.getElementById(cvId);
    const ctx = cv.getContext('2d');
    ctx.clearRect(0, 0, cv.width, cv.height);
    const zoom = 4;
    const cropW = cv.width / zoom;
    const cropH = cv.height / zoom;
    const sx = Math.max(0, Math.min(state.width - cropW, pt.col - cropW / 2));
    const sy = Math.max(0, Math.min(state.height - cropH, pt.row - cropH / 2));
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(im, sx, sy, cropW, cropH, 0, 0, cv.width, cv.height);
    const px = (pt.col - sx) * zoom;
    const py = (pt.row - sy) * zoom;
    ctx.strokeStyle = '#facc15';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(px, py, 8, 0, Math.PI * 2);
    ctx.stroke();
  }
}

function step(delta) {
  state.idx = Math.max(0, Math.min(state.points.length - 1, state.idx + delta));
  draw();
}

async function saveLabel(label) {
  const pt = state.points[state.idx];
  pt.label = label;
  pt.subclass = document.getElementById('subclass').value;
  pt.confidence = parseInt(document.getElementById('confidence').value, 10);
  await fetch('/api/save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(pt)
  });
  document.getElementById('statusLine').innerText = 'Tersimpan titik #' + pt.id + ' -> ' + label;
  step(1);
}

async function init() {
  const res = await fetch('/api/state');
  const data = await res.json();
  state.points = data.points;
  state.width = data.width;
  state.height = data.height;
  imgTrue.src = 'data:image/png;base64,' + data.true_png;
  imgFalse.src = 'data:image/png;base64,' + data.false_png;
  imgTrue.onload = draw;
  imgFalse.onload = draw;
  document.getElementById('statusLine').innerText = 'Siap: ' + state.points.length + ' titik dimuat.';
}
init();
</script>
</body>
</html>
"""


def _encode_rgb_to_base64(rgb_float: np.ndarray) -> str:
    """Convert a (rows, cols, 3) float [0..1] array to base64 PNG string."""
    uint8_img = np.round(np.clip(np.nan_to_num(rgb_float, nan=0.0), 0.0, 1.0) * 255.0).astype(np.uint8)
    pil_img = Image.fromarray(uint8_img)
    buf = std_io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _load_scene_composites(scene_key: str) -> tuple[str, str, dict]:
    """Read raw GeoTIFF and build True Colour and False Colour base64 PNGs."""
    raster_path = config.resolve_scene_raster(scene_key)
    stack, profile = io.read_stack(raster_path)
    bands = io.read_band_descriptions(raster_path)

    if "sentinel-2" in scene_key:
        blue = radiometry.s2_to_reflectance(stack[bands.index("B2")], offset_dn=0)
        green = radiometry.s2_to_reflectance(stack[bands.index("B3")], offset_dn=0)
        red = radiometry.s2_to_reflectance(stack[bands.index("B4")], offset_dn=0)
        nir = radiometry.s2_to_reflectance(stack[bands.index("B8")], offset_dn=0)
        swir1 = radiometry.s2_to_reflectance(stack[bands.index("B11")], offset_dn=0)
    else:
        blue = radiometry.landsat_to_reflectance(stack[bands.index("SR_B2")])
        green = radiometry.landsat_to_reflectance(stack[bands.index("SR_B3")])
        red = radiometry.landsat_to_reflectance(stack[bands.index("SR_B4")])
        nir = radiometry.landsat_to_reflectance(stack[bands.index("SR_B5")])
        swir1 = radiometry.landsat_to_reflectance(stack[bands.index("SR_B6")])

    true_rgb = enhance.percentile_stretch(np.stack([red, green, blue], axis=2), 2, 98)
    false_rgb = enhance.percentile_stretch(np.stack([nir, swir1, red], axis=2), 2, 98)
    return _encode_rgb_to_base64(true_rgb), _encode_rgb_to_base64(false_rgb), profile


def run_server(scene_key: str, points_path: Path, annotator: str, port: int) -> None:
    """Start local blind-labelling HTTP server."""
    true_b64, false_b64, profile = _load_scene_composites(scene_key)
    gdf = gpd.read_file(points_path)
    gdf_utm = gdf.to_crs(profile["crs"])
    out_path = points_path.parent / f"points_{scene_key[:4]}_{annotator}.geojson"
    if out_path.exists():
        gdf = gpd.read_file(out_path)
        gdf_utm = gdf.to_crs(profile["crs"])

    point_records = []
    for idx, row in gdf_utm.iterrows():
        r_idx, c_idx = rtransform.rowcol(profile["transform"], float(row.geometry.x), float(row.geometry.y))
        point_records.append({
            "id": int(row["id"]),
            "stratum": str(row.get("stratum", "")),
            "label": str(row.get("label", "")),
            "subclass": str(row.get("subclass", "")),
            "confidence": int(row.get("confidence", 0)) if row.get("confidence") else 0,
            "row": int(r_idx),
            "col": int(c_idx),
        })

    # Local dictionary holds server state without using global variables in src/
    server_state = {
        "gdf": gdf,
        "out_path": out_path,
        "scene_key": scene_key,
        "annotator": annotator,
        "payload": {
            "true_png": true_b64,
            "false_png": false_b64,
            "width": int(profile["width"]),
            "height": int(profile["height"]),
            "points": point_records,
        },
    }

    def _make_handler(*args, **kwargs):
        return _LabelHandler(server_state, *args, **kwargs)

    httpd = HTTPServer(("127.0.0.1", int(port)), _make_handler)
    print(f"Blind labelling server running at http://127.0.0.1:{port} (output -> {out_path})")
    httpd.serve_forever()


class _LabelHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the local blind-labelling UI (scripts/ only)."""

    def __init__(self, server_state: dict, *args, **kwargs):
        self.server_state = server_state
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == "/":
            body = HTML_TEMPLATE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/state":
            body = json.dumps(self.server_state["payload"]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/save":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        update = json.loads(raw)

        gdf = self.server_state["gdf"]
        mask = gdf["id"] == int(update["id"])
        gdf.loc[mask, "label"] = str(update["label"])
        gdf.loc[mask, "subclass"] = str(update["subclass"])
        gdf.loc[mask, "confidence"] = int(update["confidence"])
        gdf.loc[mask, "source"] = self.server_state["scene_key"]
        gdf.loc[mask, "annotator"] = self.server_state["annotator"]
        gdf.to_file(self.server_state["out_path"], driver="GeoJSON")

        resp = json.dumps({"ok": True}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)


# Python fills in __name__ automatically.
# If you run this file directly (python scripts/labeling_server.py), __name__ is "__main__",
# so the block below runs. If another file imports this file, it is skipped.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run local blind baseline labelling tool")
    parser.add_argument("--scene", required=True, help="scene_key e.g. 2026_sentinel-2_20260914")
    parser.add_argument("--points", type=Path, required=True, help="input GeoJSON points file")
    parser.add_argument("--annotator", required=True, help="annotator name or role e.g. M1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    run_server(args.scene, args.points, args.annotator, args.port)
