# Panduan Implementasi Tahap 5 — Sistem Informasi Manajemen Bengkel

## 1. Isi implementasi

Tahap 5 menambahkan aplikasi desktop Python + CustomTkinter yang terhubung ke skema database Tahap 4. Lingkungan yang digunakan untuk verifikasi struktur adalah MariaDB 10.4.32 dengan tabel InnoDB:

- Login berbasis role Admin, Petugas, dan Mekanik; password disimpan menggunakan bcrypt.
- Pembuatan akun Admin pertama saat tabel `users` masih kosong.
- Pengelolaan master pelanggan, kendaraan, mekanik, layanan, kategori barang, barang, dan supplier.
- Penerimaan transaksi servis dengan pilihan layanan dan biaya dasar polimorfisme: Motor Rp50.000 dan Mobil Rp100.000 (mengikuti dokumen rancangan Tahap 1–3).
- Pembuatan SPK, pengelolaan status dan hasil pekerjaan, serta pembatasan daftar SPK untuk akun mekanik yang terhubung ke data mekanik.
- Mutasi stok masuk, stok keluar manual, dan pemakaian spare part pada SPK. Aplikasi tidak mengubah kolom `barang.stok` secara langsung.
- Konfirmasi biaya, pembayaran, perhitungan kembalian, ringkasan dashboard, laporan omzet, ekspor Excel/PDF, dan cetak nota pembayaran PDF.
- Riwayat servis untuk Admin/Petugas, termasuk filter periode dan tampilan detail layanan serta spare part.
- Laporan transaksi dengan rincian pelanggan, kendaraan, mekanik, keluhan, layanan, spare part, biaya, diskon, pembayaran, dan omzet; tersedia ekspor Excel maupun PDF berdasarkan periode.

## 2. Persiapan

1. Pastikan MariaDB 10.4.32/MySQL server berjalan dan database dari Tahap 4 sudah dibuat dengan `database/schema.sql`.
2. Pertahankan `config/config.ini` milik komputer sendiri. Jika membuat salinan proyek baru, salin file konfigurasi lokal dari proyek lama. Jika belum ada, salin `config/config.example.ini` menjadi `config/config.ini`, lalu isi host, port, username, password, dan database.
3. Buka terminal di folder `bengkel_app`.
4. Pasang dependensi:

   ```powershell
   python -m pip install -r requirements.txt
   ```

5. Jalankan aplikasi:

   ```powershell
   python main.py
   ```

6. Pada penggunaan pertama, buat akun Admin. Mekanisme setup juga mengenali akun dummy Tahap 4 yang memakai `password_hash = 'x'`, sehingga akun uji tidak menghalangi pembuatan Admin yang memakai bcrypt. Login berikutnya menggunakan akun Admin baru tersebut.

## 3. Alur demo yang disarankan

1. Login sebagai Admin dan buat master pelanggan, kendaraan, mekanik, layanan, kategori barang, barang, serta supplier.
2. Buat user dengan role Mekanik. Catat ID user, lalu isi `user_id` akun tersebut pada data mekanik. Dengan relasi tersebut, mekanik dapat melihat SPK miliknya sendiri.
3. Catat stok masuk untuk barang.
4. Buat transaksi servis, pilih kendaraan, mekanik awal, keluhan, dan layanan.
5. Dari transaksi terpilih, buat SPK.
6. Login sebagai Mekanik, buka SPK, ubah status sesuai alur, dan catat spare part yang digunakan jika diperlukan.
7. Tandai SPK selesai. Login kembali sebagai Admin/Petugas, buka Transaksi Servis, lalu konfirmasi biaya.
8. Buka Pembayaran dan proses pembayaran. Pembayaran ditolak sistem jika SPK belum selesai atau biaya belum dikonfirmasi.
9. Pada halaman Pembayaran, pilih pembayaran dan cetak nota PDF. Buka Riwayat Servis untuk mencari transaksi dan melihat rincian layanan/spare part.
10. Buka Laporan, tentukan periode bila diperlukan, lalu ekspor Laporan Transaksi dalam format Excel dan PDF. File ekspor tersimpan otomatis pada folder `exports/`.

## 4. Pengujian

Jalankan seluruh pengujian Python dari folder `bengkel_app`:

```powershell
python -m unittest discover -s .\tests -p "test_*.py" -v
```

`tests.test_models` adalah uji unit entitas. `tests.test_database` memerlukan server database dan data uji yang dapat ditulis pada tabel `kategori_barang`.

Uji database Tahap 4 (`tests/test_schema.sql` dan `tests/test_schema_expected_errors.sql`) tetap dipertahankan.

## 5. Catatan aturan operasional

- Kolom stok barang hanya berubah karena trigger dari detail stok masuk/keluar.
- Baris detail mutasi stok bersifat riwayat dan tidak dapat diedit/dihapus.
- Pembatalan SPK yang sudah memiliki stok keluar servis ditolak. Catat pengembalian spare part sebagai stok masuk terlebih dahulu.
- Pembayaran hanya dapat dibuat untuk transaksi berstatus `Selesai` yang `biaya_dikonfirmasi=1`.
- Agar mekanik dapat login dan mendapat daftar SPK, buat user role `Mekanik`, kemudian tautkan ID user itu pada `mekanik.user_id`.
- Untuk menjaga kredensial, `config/config.ini` tidak disertakan dalam paket ZIP hasil. Gunakan konfigurasi lokal dari komputer sendiri.

## 6. Batas implementasi paket ini

Antarmuka dan layanan inti untuk alur operasional di atas sudah dibuat. Sebelum presentasi/operasional nyata, lakukan uji integrasi di komputer yang menjalankan database, khususnya alur transaksi → SPK → pemakaian spare part → selesai → pembayaran. Uji integrasi live harus dijalankan di komputer pengguna karena paket ini tidak terhubung ke database lokal pengguna. Pengujian query laporan, filter tanggal, menu role, dan bentuk ekspor dilakukan terpisah dari uji database langsung.
