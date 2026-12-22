# Panduan Review Kode Satu per Satu (Tim Kelompok A4)

Dokumen ini dipakai saat kita bertiga memeriksa seluruh isi repositori secara berurutan sebelum dijalankan penuh di data nyata dan sebelum tanya jawab presentasi.

---

## 1. Pemeriksaan Lingkungan & Unit Test (Jalankan Pertama)
```bash
cd multitemporal-shoreline-timbulsloko
source .venv/bin/activate
PYTHONPATH=src pytest -v
```
- Pastikan seluruh **25 tes** pada `tests/test_*.py` berstatus `PASSED` tanpa error.
- Cek aturan kode di [`AGENTS.md`](../AGENTS.md): nama penuh + satuan (`_m`, `_ha`, `_px`), tidak ada `lambda`/ternary/`*args`/`__main__` di `src/`, tidak ada modifikasi array *in-place*.

---

## 2. Urutan Review Modul (`src/shoreline/`) & Pertanyaan Cek Pemahaman

### A. Bagian M1 — Data, Radiometri, & Geometri (*Thisya Darmala*)
1. **[`src/shoreline/config.py`](../src/shoreline/config.py):**
   - Cek [`load_params()`](../src/shoreline/config.py), [`data_dir()`](../src/shoreline/config.py), dan [`resolve_scene_raster()`](../src/shoreline/config.py) (mendukung `DATA_ROOT/raw/` dan folder datar `DATA_ROOT/`).
2. **[`src/shoreline/io.py`](../src/shoreline/io.py):**
   - Cek `read_stack`, `read_band_descriptions`, `write_geotiff`, `load_scenes_table` (kolom `decimal_year` untuk EPR/LRR), dan `compute_aoi_cloud_pct`.
3. **[`src/shoreline/radiometry.py`](../src/shoreline/radiometry.py):**
   - Cek rumus USGS Landsat C2 L2 (`DN * 0.0000275 - 0.2`, fill `DN=0` → `NaN`), fungsi `s2_offset_for_baseline`, dan catatan mengapa GEE `*_HARMONIZED` memakai `offset_dn=0`.
   - Cek masking `QA_PIXEL` (bit 0–4), `SCL`, dan `s2_cloud_prob_mask` (skala `0..100` vs `0..1`).
4. **[`src/shoreline/geometry.py`](../src/shoreline/geometry.py):**
   - Cek `reproject_to_grid` (`nearest` untuk masker/label vs `bilinear` untuk reflektans).
   - Cek implementasi **FFT `phase_correlation` mandiri** (jendela Hann, spektrum daya silang ternormalisasi, puncak sub-piksel).
   - *Pertanyaan Q&A:* Mengapa masker tidak boleh di-resample dengan `bilinear` atau `cubic`?

### B. Bagian M2 — Enhancement, Indeks, & Segmentasi
1. **[`src/shoreline/enhance.py`](../src/shoreline/enhance.py):**
   - Cek `hist_equalize` (CDF mandiri) vs `skimage.exposure.equalize_hist`.
   - Cek `fft_lowpass` (domain frekuensi) vs Gaussian spasial dan `flat_patch_noise_stats` (cek std & bias pada tambalan laut datar).
   - *Pertanyaan Q&A:* Mengapa `hist_equalize` dan `clahe` hanya boleh untuk visualisasi/pelabelan dan tidak untuk *thresholding*?
2. **[`src/shoreline/indices.py`](../src/shoreline/indices.py):**
   - Cek formula `NDWI`, `MNDWI`, `AWEI_nsh`, `AWEI_sh`, `NDVI`, serta metrik separabilitas (`separability_m`, `fisher_ratio`).
   - *Pertanyaan Q&A:* Mengapa `MNDWI` (Green vs SWIR1) unggul di air keruh dan lumpur basah Timbulsloko dibanding `NDWI`?
3. **[`src/shoreline/segment.py`](../src/shoreline/segment.py):**
   - Cek implementasi **Otsu mandiri** (`otsu_with_separability` dengan rata-rata puncak ganda dan $\eta^*$), `adaptive_threshold` (Gonzalez Eq. 10-78/10-80), dan `threshold` (`otsu_buffer` ±1,5 km).
   - Cek `clean_mask` (padding tepi `mode="edge"` agar objek di tepi AOI tidak terkikis) dan `extract_sea` (erosi + 8-connected component dari `sea_seed` + dilasi terkondisi).
   - Cek **BFS `region_grow` mandiri** dan `region_grow_area_curve` untuk mendeteksi kebocoran tambak.
   - *Pertanyaan Q&A:* Mengapa kita tidak memakai rekonstruksi morfologi penuh pada `extract_sea`? (Jawaban: akan membanjiri tambak kembali jika masih ada jalur terhubung.)

### C. Bagian M3+M4 — Kontur, Deskriptor, Perubahan, & Evaluasi
1. **[`src/shoreline/contour.py`](../src/shoreline/contour.py):**
   - Cek `pixel_boundary`, `subpixel_shoreline` (*marching squares* dibatasi ±2 px dari tepi `sea_mask` & buang segmen tepi/awan), `canny_boundary`, `sobel_gradient`, dan `to_linestring` (`offset="center"`).
2. **[`src/shoreline/descriptors.py`](../src/shoreline/descriptors.py):**
   - Cek **Freeman chain code mandiri** (8-arah, beda pertama, normalisasi titik awal, entropi arah) dan pelurusan istilah terhadap *shape number* 4-arah.
   - Cek **Fourier descriptors mandiri** (resampling panjang busur, *mirroring* kurva terbuka, `fd_roughness`, `fd_reconstruction_error`, `fd_invariance_check`), `patch_props`, dan `box_counting_fractal_dim`.
   - *Pertanyaan Q&A:* Mengapa garis pantai terbuka harus di-*mirror* sebelum FFT?
3. **[`src/shoreline/change.py`](../src/shoreline/change.py):**
   - Cek **transek DSAS mandiri** (`make_transects`, `intersect_transects`, `change_metrics` untuk NSM, SCE, EPR, LRR + $R^2$ + 95% CI), `edt_displacement`, `hausdorff`, dan `area_change`.
   - *Pertanyaan Q&A:* Apa beda EPR dan LRR, dan apa arti nilai negatif pada NSM/EPR/LRR?
4. **[`src/shoreline/evaluate.py`](../src/shoreline/evaluate.py) & [`src/shoreline/viz.py`](../src/shoreline/viz.py):**
   - Cek `confusion`, `classification_metrics` (OA, Precision, Recall, F1, **IoU**, Kappa), `edge_precision_recall`, `shoreline_errors` (+ **CE90**), `uncertainty_budget`, `monte_carlo_epr_uncertainty`, dan `cross_sensor_agreement` (Bland–Altman + paired t-test).
   - Cek seluruh fungsi `viz.py` memanggil `add_attribution()`.
5. **[`src/shoreline/factors.py`](../src/shoreline/factors.py) *(Opsional)*:**
   - Cek `compute_vif`, `multiple_linear_regression_epr`, `run_pca_summary`, dan `rf_feature_importance`.

---

## 3. Cek Notebook & Metadata
- [ ] Periksa `metadata/scenes.csv` (terutama `primary_2016` s.d. `primary_2026` kini semua berstatus `selected` dan `tide_m` dalam `±0,15 m`).
- [ ] Buka `notebooks/02_exploration.ipynb` s.d. `07_factor_analysis.ipynb` dan `notebooks/Tubes_PCD_Timbulsloko.ipynb` untuk memastikan setiap langkah sesuai dengan rancangan laporan.
- [ ] Periksa `reports/Proposal_Tubes_PCD_KelA4_Timbulsloko.docx` dan `files/Proposal & Laporan.docx` agar konsisten saat menyusun laporan akhir.
