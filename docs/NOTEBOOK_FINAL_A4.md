# Menjalankan notebook analisis akhir A4

Buka [notebook utama](../notebooks/Tubes_PCD_Timbulsloko.ipynb) dari root repo atau folder `notebooks`. Pilih kernel Python dengan dependensi di `requirements.txt`. Notebook juga menampilkan hasil dari eksekusi yang menyertai commit.

Siapkan folder dataset tim `pcd_timbulsloko` berisi GeoTIFF dan `scenes.csv`. Folder pencarian default berada satu tingkat di atas root repo. Untuk lokasi lain, setel `DATA_ROOT` di lingkungan tempat Jupyter dijalankan. Lalu jalankan semua sel dari atas.

Dari terminal, pengolahan yang sama dapat dijalankan di root repo seperti berikut.

```sh
python scripts/run_final_analysis.py \
  --repo . --data ../pcd_timbulsloko --output data/interim/final-a4
python scripts/render_final_reference_panels.py \
  --data ../pcd_timbulsloko --figures data/interim/final-a4/figures
```

[Daftar pustaka APA 7](REFERENSI_A4.md) memuat tautan akses gratis dan rujukan per tahap.

Hasil ada di `data/interim/final-a4`. Gunakan `tables/ringkasan.json` untuk menelusuri angka ringkasan, `tables/input_sha256.csv` untuk identitas raster, dan `tables/transek.csv` serta `tables/perubahan_luas_segmen.csv` untuk memeriksa perhitungan. [Dokumentasi label visual](../data/baseline/visual_reference/README.md) menjelaskan cara kedua kumpulan label dibuat.

## Notebook per tahap

| Notebook | Tahap dan bukti yang dapat diperiksa |
|---|---|
| [01 Akuisisi](../notebooks/01_acquisition_gee_search.ipynb) | Inventaris GeoTIFF, enam tanggal pengamatan, sensor dan pasut. Sel GEE lama mendokumentasikan ekspor terdahulu dan dipakai saat perlu akuisisi ulang. |
| [02 Eksplorasi](../notebooks/02_exploration.ipynb) | Area studi, histogram reflektansi dan komposit RGB/SWIR. Profil spektral berbasis poligon latih belum dihitung. |
| [03 Prapemrosesan](../notebooks/03_preprocessing.ipynb) | Masker kualitas, cakupan valid, diagnostik korelasi fase serta filter median dan FFT. Uji resolusi asli 20→10 m belum dijalankan. |
| [04 Segmentasi](../notebooks/04_segmentation_experiments.ipynb) | Indeks air, varian ambang Otsu dan metode lain, morfologi serta sensitivitas konektivitas laut–tambak. |
| [05 Representasi dan perubahan](../notebooks/05_representation_change.ipynb) | Kontur, kode rantai Freeman, deskriptor Fourier, transek dan perubahan luas. |
| [06 Evaluasi](../notebooks/06_evaluation.ipynb) | Skor terhadap label interpretasi visual, kappa, kesepakatan antarsensor serta skenario pasut. |
| [07 Analisis faktor](../notebooks/07_factor_analysis.ipynb) | Tahap opsional. Tabel faktor per transek belum tersedia, sehingga modelnya belum dijalankan. |

Notebook 02–06 membaca hasil analisis bersama. Jika hasil belum dibuat, sel setup menjalankan pipeline yang sama dengan notebook utama. Jalankan ulang notebook utama jika input atau algoritma berubah.

## Cakupan dan batas interpretasi

- Median NSM sebesar −39,59 m menggunakan 76 dari 222 transek dengan perpotongan yang memenuhi aturan pada 2016 dan 2026.
- Selisih bersih kelas nonlaut pada pita pengamatan sekitar Timbulsloko sebesar −84,78 ha. Pita ini berbasis koordinat dan terpisah dari pengertian luas administratif. Hasil seluruh AOI sensitif terhadap ambang dan konektivitas tambak.
- Pasangan Landsat dan Sentinel-2 pada 24 September 2026 menghasilkan nol transek yang dapat dibandingkan. Titik awal laut Landsat berada di bawah ambang Otsu pesisir dan titik pengganti memilih fragmen kecil.
- Grid keluaran semua GeoTIFF adalah 30 m. Evaluasi kelas memakai interpretasi visual AI yang terdokumentasi. Pengukuran akurasi posisi terhadap garis pantai independen belum dilakukan.

## Jejak verifikasi

| Tanggal dan waktu (WITA) | Pemeriksaan |
|---|---|
| 17 Desember 2026, 15.33–15.39 | Memeriksa 203 GeoTIFF, metadata pasut dan masker awan. Menjalankan pengolahan enam tanggal utama dan citra pembanding. |
| 17 Desember 2026, 15.36–15.38 | Dua AI menafsirkan referensi visual dari citra sumber secara terpisah. |
| 17 Desember 2026, 15.39–15.40 | Pemeriksa AI lain mereproduksi hitungan pergeseran, luas dan kappa, serta menelusuri kegagalan pasangan Landsat 2026. |
| 17 Desember 2026, 17.53 | Menjalankan semua sel notebook pada kernel Jupyter dari checkout terpisah. Ringkasan JSON identik dengan paket laporan dan 25 tes repo lulus. |
