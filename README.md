# Sistem Informasi Manajemen Bengkel — Tahap 5

Aplikasi desktop Python + CustomTkinter dengan database MariaDB 10.4.32 (dapat dijalankan melalui Laragon/XAMPP).

## Jalankan aplikasi

1. Siapkan database menggunakan `database/schema.sql`.
2. Salin konfigurasi lokal lama ke `config/config.ini`. Jika belum ada, salin `config/config.example.ini` menjadi `config/config.ini` lalu sesuaikan kredensial.
3. Instal dependensi: `python -m pip install -r requirements.txt`.
4. Jalankan: `python main.py`.
5. Buat akun Admin pertama saat layar setup awal muncul.

Menu Riwayat Servis tersedia untuk Admin/Petugas. Laporan transaksi dapat difilter berdasarkan periode dan diekspor ke Excel/PDF; file otomatis disimpan di folder `exports/`.

Panduan alur uji/demo tersedia di `docs/PANDUAN_TAHAP5.md`.
