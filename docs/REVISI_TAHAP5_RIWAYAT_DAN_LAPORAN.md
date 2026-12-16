# Revisi Tahap 5 — Riwayat Servis dan Laporan Transaksi

## Perubahan

1. Menambahkan menu **Riwayat Servis** untuk Admin dan Petugas.
2. Riwayat servis menampilkan tanggal, pelanggan, kendaraan, mekanik, keluhan, status servis, total biaya, dan status pembayaran.
3. Riwayat servis dapat difilter menggunakan tanggal mulai dan tanggal akhir dalam format `YYYY-MM-DD`.
4. Tombol **Lihat Detail Servis** menampilkan rincian layanan, jumlah, harga, subtotal, spare part, mutasi stok keluar, biaya dasar, diskon, pembayaran, kembalian, dan omzet.
5. Laporan transaksi mengambil satu baris per transaksi dan merangkum rincian layanan serta spare part, sehingga jumlah transaksi tidak berlipat karena JOIN beberapa detail.
6. Laporan transaksi dapat difilter berdasarkan periode dan diekspor sebagai Excel maupun PDF.
7. Ekspor tersimpan otomatis di folder `exports/` dengan nama berstempel waktu.
8. Excel menyertakan total omzet. PDF transaksi menggunakan format ringkasan per transaksi agar rincian dan angka lebih mudah dibaca.
9. Menambahkan empat uji unit untuk validasi periode dan pemetaan ringkasan laporan.

## Berkas yang berubah

- `views/app_view.py`
- `services/report_service.py`
- `models/entities.py`
- `utils/exporter.py`
- `tests/test_models.py`
- `tests/test_report_service.py` (baru)
- `docs/PANDUAN_TAHAP5.md`
- `docs/PETUNJUK_PENGUJIAN_DATABASE_TAHAP4.md`
- `database/schema.sql` (keterangan target lingkungan)
- `README.md`
- `.gitignore`

`views/app_view.py` menggunakan sumber lengkap 1.328 baris yang diberikan pengguna sebelum penambahan fitur; file tidak diganti dengan versi ringkas dari arsip sebelumnya.

## Pemeriksaan yang dilakukan pada paket

- Kompilasi sintaks seluruh berkas Python: berhasil.
- Uji model dan layanan laporan tanpa database: 7/7 lulus.
- Smoke test ekspor Excel: berhasil, termasuk total omzet.
- Smoke test ekspor PDF transaksi: berhasil, satu contoh transaksi menghasilkan PDF A4 yang terbaca.
- Uji koneksi dan query laporan terhadap MariaDB lokal harus dijalankan kembali pada komputer pengguna. Paket ini tidak mempunyai akses ke server MariaDB lokal pengguna.

## Cara uji di komputer pengguna

Dari folder `bengkel_app`:

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p "test_*.py" -v
python main.py
```

Pada instalasi dengan database aktif, total suite Python berisi 11 tes: 4 tes database, 3 tes model, dan 4 tes layanan laporan. Uji tampilan Riwayat Servis, filter periode, ekspor Excel, dan ekspor PDF secara manual melalui aplikasi.
