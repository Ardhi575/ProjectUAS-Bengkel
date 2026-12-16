# Revisi Pengujian Database Tahap 4

Paket ini hanya memperbaiki bagian database dan pengujiannya. Fitur aplikasi tahap berikutnya tidak diubah.

## A. Pengujian Python
Jalankan dari folder `bengkel_app` setelah `config/config.ini` dibuat dan database tersedia:

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Empat pengujian `test_database.py` yang diharapkan berstatus `ok`:
- koneksi database
- insert dan penolakan data duplikat
- rollback transaksi
- parameterized query terhadap input SQL injection

## B. Siapkan database
1. Buat/import database menggunakan `database/schema.sql`.
2. Pastikan database `db_bengkel` dan seluruh tabel berhasil dibuat.
3. Jalankan `tests/test_schema.sql` pada tab SQL phpMyAdmin.

## C. Uji alur stok normal
File `test_schema.sql` sekarang:
- memakai AUTO_INCREMENT dan `LAST_INSERT_ID()`, bukan mengasumsikan ID selalu 1;
- membuat data user, kategori, barang, stok masuk, dan stok keluar uji secara berurutan;
- tidak menggabungkan query yang diharapkan gagal;
- menampilkan stok aktual dan status LULUS/GAGAL.

Hasil yang diharapkan: stok barang uji = 3 (stok masuk 5 dikurangi stok keluar 2).

Catat dua ID pada hasil terakhir: `barang_id_uji` dan `stok_keluar_id` (kolom `catat_stok_keluar_id`).

## D. Uji aturan yang harus ditolak
Buka `tests/test_schema_expected_errors.sql`, lalu ganti:
- `SET @uji_barang_id = 1;`
- `SET @uji_stok_keluar_id = 1;`

dengan ID yang dicatat dari bagian C.

Jalankan setiap perintah secara terpisah:
1. `SELECT` untuk memastikan stok 3.
2. `INSERT` detail stok keluar sebanyak 10. Harus ditolak dengan pesan `Stok tidak mencukupi`.
3. `UPDATE barang SET stok = 50 ...`. Harus ditolak dengan pesan `Stok hanya boleh diubah lewat stok masuk/keluar`.
4. `SELECT` terakhir. Stok harus tetap 3.

**Penting:** Query yang memang harus menghasilkan error jangan dieksekusi bersamaan dalam satu batch dengan query berikutnya. phpMyAdmin dapat menghentikan batch saat menemukan error.

## E. Catatan data uji
Data uji dibuat dengan kode awalan `UJI4-` dan sengaja tidak dihapus otomatis, karena tabel riwayat stok dilindungi trigger agar tidak diubah/dihapus. Untuk pengujian berulang, gunakan database pengujian baru atau bersihkan data uji melalui prosedur administrasi yang sesuai, bukan menghapus riwayat secara paksa.

## F. Kompatibilitas
`schema.sql` digunakan dan diperiksa pada MariaDB 10.4.32. Pemeriksaan metadata di lingkungan lokal menunjukkan 19 tabel InnoDB, 9 trigger, 23 foreign key, 13 CHECK constraint, dan 4 generated column. `@@check_constraint_checks` bernilai 1. Empat tes Python database dilaporkan lulus pada komputer pengguna. Catatan keamanan: trigger memakai variabel sesi `@mutasi`, sehingga bukan pengaman terhadap pengguna database yang memiliki hak UPDATE langsung dan dapat mengatur variabel tersebut sendiri.
