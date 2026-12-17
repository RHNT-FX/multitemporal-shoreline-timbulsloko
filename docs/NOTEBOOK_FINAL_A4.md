# Menjalankan notebook analisis akhir A4

Buka [notebook final](../notebooks/Tubes_PCD_Timbulsloko_final.ipynb) dari root repo atau folder `notebooks`. Pilih kernel Python dengan dependensi di `requirements.txt`. Notebook juga menampilkan hasil dari eksekusi yang menyertai commit.

Siapkan folder dataset tim `pcd_timbulsloko` berisi GeoTIFF dan `scenes.csv`. Folder pencarian default berada satu tingkat di atas root repo. Untuk lokasi lain, setel `DATA_ROOT` di lingkungan tempat Jupyter dijalankan. Lalu jalankan semua sel dari atas.

Dari terminal, pengolahan yang sama dapat dijalankan di root repo seperti berikut.

```sh
python scripts/run_final_analysis.py \
  --repo . --data ../pcd_timbulsloko --output data/interim/final-a4
python scripts/render_final_reference_panels.py \
  --data ../pcd_timbulsloko --figures data/interim/final-a4/figures
```

Hasil ada di `data/interim/final-a4`. Gunakan `tables/ringkasan.json` untuk menelusuri angka ringkasan, `tables/input_sha256.csv` untuk identitas raster, dan `tables/transek.csv` serta `tables/perubahan_luas_segmen.csv` untuk memeriksa perhitungan. [Dokumentasi label visual](../data/baseline/visual_reference/README.md) menjelaskan cara kedua kumpulan label dibuat.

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
