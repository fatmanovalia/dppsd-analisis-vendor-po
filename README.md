# Analisis Kinerja Vendor dari Lead Time PO dan SLA (PT PAL Indonesia)

Proyek mata kuliah Dasar Perencanaan Proyek Sains Data. Isinya notebook analisis dan dashboard Streamlit untuk menilai vendor dari lead time PO dan kepatuhan SLA, dengan skor komposit AHP.

> Data perusahaan bersifat rahasia. Identitas vendor disamarkan menjadi kode (V-001 dan seterusnya), dan nomor PO pada `data_demo/` diganti kode acak. Data asli dengan nama vendor tidak disertakan di repositori ini.

## Isi
| Berkas | Keterangan |
|---|---|
| `24083010098_EAS_DPPSD(A).ipynb` | Notebook analisis lengkap (profiling, pembersihan, durasi, SLA, AHP, sensitivitas, bias seleksi, ekspor). Dijalankan dari awal sampai akhir pada `data/dbraw_anonim.xlsx`, dan hasilnya sama dengan laporan. |
| `app.py` | Dashboard Streamlit lima halaman. |
| `data/dbraw_anonim.xlsx` | Data PO (84.244 baris) hanya dengan 17 kolom yang dipakai analisis, dari 31 kolom data asli. Nama vendor disamarkan dan nomor PO diganti nomor urut. Tanggal tetap asli. Dipakai notebook sebagai masukan. |
| `data_demo/` | Data anonim hasil notebook yang dibaca dashboard. |
| `requirements.txt` | Paket Python yang dibutuhkan dashboard. |

## Menjalankan dashboard
```bash
pip install -r requirements.txt
streamlit run app.py
```
Dashboard memakai folder `out/` bila ada (hasil notebook), kalau tidak memakai `data_demo/`.

## Halaman dashboard
Ringkasan, Ranking vendor, Bottleneck proses, Detail vendor, dan Kualitas data. Filter tersedia untuk tahun PO, kelompok barang, dan minimum PO per vendor.

## Menjalankan notebook
Kolom proyek, nama produk, harga, dan jurnal tidak dipakai analisis sehingga tidak disertakan. Karena itu tabel profiling di notebook menampilkan 17 kolom, sedangkan laporan membahas 31 kolom data asli.

Buka `24083010098_EAS_DPPSD(A).ipynb` (Jupyter atau Colab), letakkan `data/dbraw_anonim.xlsx` di folder kerja, lalu jalankan semua sel. Hasilnya ditulis ke folder `out/`, dan dashboard memakainya otomatis.
