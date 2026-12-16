# Backlog Tugas Besar PCD — Kelompok A4

Daftar ini berisi seluruh pekerjaan **unduh data eksternal, verifikasi QGIS, pelabelan manual, dan sinkronisasi laporan** yang tidak dapat diotomatisasi dari kode repositori. Kerjakan berurutan bersama tim (**Muhammad Aditya Putra**, **Muhammad Rayhant Al Munawar**, **Thisya Darmala**).

---

## 1. Data, Google Drive, & Konfigurasi Raster
- [ ] **B1 — Sinkronisasi 203 GeoTIFF ke Google Drive bersama:**
  - Salin folder `pcd_timbulsloko/` (203 file `.tif`) ke `MyDrive/pcd_timbulsloko/raw/` di Google Drive bersama.
  - Pastikan semua anggota sudah klik kanan folder Drive bersama → **Organize → Add shortcut to My Drive** agar Google Colab mengenali `/content/drive/MyDrive/pcd_timbulsloko`.
  - Isi tautan Drive di [`README.md`](../README.md).
- [ ] **B2 — Keputusan Resolusi Ekspor Sentinel-2 (30 m vs 10 m):**
  - **Temuan audit:** Saat ini seluruh GeoTIFF Sentinel-2 di `pcd_timbulsloko/` diekspor dari GEE dengan `scale_m = 30` (`407 × 369` piksel), sama dengan Landsat (`30 m`).
  - **Pilihan tim:** Jika ingin menjawab pertanyaan 10 m vs 30 m (E8) dan resampling SWIR 20 m → 10 m (E6) pada resolusi asli Sentinel-2, ekspor ulang scene utama Sentinel-2 dengan `scale_m = 10` di `01_acquisition_gee_search.ipynb`; jika tetap memakai batch `30 m` ini, jelaskan alasannya di laporan (penyeragaman grid awal).
- [x] **B3 — Audit Data Lokal & Hitung `cloud_aoi_pct`:**
  - Jalankan:
    ```bash
    DATA_ROOT="/path/ke/pcd_timbulsloko" PYTHONPATH=src python scripts/inspect_local_data.py
    ```
  - Periksa `outputs/tables/01_local_data_audit.csv` untuk melengkapi kolom `cloud_aoi_pct` di `metadata/scenes.csv`. *(Selesai: 194 scene diaudit; `cloud_aoi_pct` terisi di `metadata/scenes.csv`.)*
- [ ] **B4 — Data Eksternal Opsional (Khusus Tahap 6.7 / `notebooks/07_factor_analysis.ipynb`):**
  - Unduh **DEMNAS** (BIG) untuk area Timbulsloko–Sayung serta peta batas desa/struktur pelindung pantai apabila analisis faktor (Regresi Berganda, VIF, PCA, RF) akan dijalankan setelah 7 tahap inti selesai.

---

## 2. Vektor QGIS & Baseline Evaluasi (Wajib Brief)
- [ ] **B5 — Verifikasi AOI & Sea Seed pada Citra Asli:**
  - Buka `2016_sentinel-2_20160613.tif` dan `2026_sentinel-2_20260914.tif` di QGIS bersama `data/aoi/aoi_timbulsloko.geojson` dan `data/vectors/sea_seed.geojson`. Pastikan titik `sea_seed` berada di laut terbuka pada seluruh tahun.
- [ ] **B6 — Gambar Garis Baseline Transek (`data/vectors/baseline.geojson`):**
  - Gambar 1 garis halus di daratan (searah barat daya → timur laut di belakang seluruh garis pantai 2016–2026) dan simpan ke `data/vectors/baseline.geojson`.
  - *(Sementara belum digambar, `change.make_fallback_baseline()` memakai offset 1,5 km ke darat dari garis OSM.)*
- [ ] **B7 — Bangkitkan & Labeli Buta 200 Titik Baseline per Epoch (2016 & 2026):**
  1. Bangkitkan 200 titik terstratifikasi (160 zona pesisir + 40 luar AOI, jarak min 30 m) *(selesai: `points_2016_unlabelled.geojson` & `points_2026_unlabelled.geojson`)*:
     ```bash
     PYTHONPATH=src python scripts/generate_baseline_points.py --year 2026
     PYTHONPATH=src python scripts/generate_baseline_points.py --year 2016
     ```
  2. Labeli secara **buta** (tanpa melihat masker algoritma) di QGIS atau jalankan alat pelabelan lokal:
     ```bash
     DATA_ROOT="/path/ke/pcd_timbulsloko" PYTHONPATH=src python scripts/labeling_server.py \
       --scene 2026_sentinel-2_20260914 \
       --points data/baseline/points_2026_unlabelled.geojson \
       --annotator M1
     ```
  3. Minta anggota kedua melabeli ulang minimal 50 titik bersama secara terpisah, lalu hitung **Cohen's kappa**:
     ```bash
     PYTHONPATH=src python scripts/inter_annotator_check.py \
       --first data/baseline/points_2026_M1.geojson \
       --second data/baseline/points_2026_M2.geojson
     ```
- [ ] **B8 — Digitasi Garis Pantai Referensi & Poligon Latih (QGIS):**
  - Digitasi `data/baseline/ref_shoreline_2016.geojson` dan `ref_shoreline_2026.geojson` (skala ~1:5.000 pada komposit Sentinel-2) untuk hitung RMSE & CE90 posisi.
  - Digitasi `data/baseline/train_polygons_2016.geojson` dan `train_polygons_2026.geojson` (10–20 poligon kecil per kelas `water`/`land`, **terpisah** dari 200 titik evaluasi untuk mencegah *data leakage*) bagi eksperimen seleksi fitur E1.

---

## 3. Penyelarasan Dokumen Proposal, Notebook, & Git
- [x] **B9 — Konfirmasi Pembagian Peran & NIM 3 Anggota:**
  - Lengkapi NIM `Thisya Darmala` dan tetapkan peran definitif M2 vs M3+M4 antara `Muhammad Aditya Putra` (11241050) dan `Muhammad Rayhant Al Munawar` di `README.md`, `CONTRIBUTIONS.md`, dan sel header `notebooks/Tubes_PCD_Timbulsloko.ipynb`. *(Selesai: Thisya `11241083` M1, Aditya `11241050` M2, Rayhant `11241059` M3+M4.)*
- [ ] **B10 — Perbaiki Inkonsistensi Koordinat & Luas AOI di `Proposal & Laporan.docx`:**
  - Di `files/Proposal & Laporan.docx` tertulis `6°52'30"–6°55'00" LS, 110°27'00"–110°30'00" BT` (~`1.350,5 ha`), padahal file `data/aoi/aoi_timbulsloko.geojson` dan 203 GeoTIFF aktual mencakup `110,45–110,55°BT, −6,95 s.d. −6,84°LS` (~`11,1 × 12,2 km` ≈ `13.500 ha`). Samakan teks di laporan akhir dengan GeoJSON aktual.
- [ ] **B11 — Eksekusi End-to-End & Isi Sel Analisis:**
  - Jalankan `notebooks/02`–`06` lalu `Tubes_PCD_Timbulsloko.ipynb` (`Restart and Run All`).
  - Ganti seluruh placeholder `_[ISI ANGKA AKTUAL...]` di sel Markdown **Analisis** dengan angka keluaran asli serta diagnosis minimal 1 kasus gagal (*failure case*).
- [ ] **B12 — Commit & Push per Akun GitHub Anggota:**
  - Jangan lupa: tidak ada file `.tif` atau `.env` di `git status`. Setiap anggota commit bagiannya masing-masing dan perbarui `CONTRIBUTIONS.md`.
