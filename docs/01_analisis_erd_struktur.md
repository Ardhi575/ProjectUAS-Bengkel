# Sistem Informasi Manajemen Bengkel: Tahap 1–3

## Tahap 1: Analisis kebutuhan
Disusun dari spesifikasi proyek (materi presentasi asli tidak dilampirkan).

| Aktor | Hak akses |
|---|---|
| Admin | Semua modul, termasuk pengguna, supplier, stok, laporan |
| Petugas/Kasir | Pelanggan, kendaraan, transaksi, SPK, pembayaran, nota, riwayat |
| Mekanik | Hanya SPK miliknya: status, spare part, hasil pekerjaan |

**Alur utama:** transaksi servis → SPK → dikerjakan mekanik (stok berkurang) → selesai → diperiksa petugas → pembayaran → nota.

**Aturan bisnis**
1. Status SPK: Menunggu → Diterima Mekanik → Sedang Dikerjakan ⇄ Menunggu Spare Part → Selesai. Dibatalkan hanya sebelum Selesai, dan setelah spare part dikembalikan bila sudah terpakai (retur dicatat sebagai stok masuk).
2. SPK hanya bisa diedit saat berstatus Menunggu.
3. Stok hanya berubah lewat stok masuk/keluar dan tidak boleh negatif.
4. Pembayaran hanya jika SPK Selesai dan biaya dikonfirmasi petugas.
5. Harga jasa dan spare part disalin saat transaksi, sehingga perubahan harga tidak mengubah riwayat.

**Non-fungsional:** Windows, password di-hash (bcrypt), query berparameter, database transaction.

## Tahap 2: ERD
```mermaid
erDiagram
  users |o--o| mekanik : "akun"
  pelanggan ||--o{ kendaraan : memiliki
  kendaraan ||--o{ transaksi_servis : diservis
  mekanik ||--o{ transaksi_servis : ditunjuk
  users ||--o{ transaksi_servis : mencatat
  transaksi_servis ||--|{ detail_transaksi_servis : berisi
  layanan ||--o{ detail_transaksi_servis : dipilih
  transaksi_servis ||--o{ spk : menerbitkan
  mekanik ||--o{ spk : mengerjakan
  spk ||--|{ detail_spk : rincian
  detail_transaksi_servis ||--o{ detail_spk : dikerjakan
  kategori_barang ||--o{ barang : mengelompokkan
  supplier ||--o{ stok_masuk : memasok
  stok_masuk ||--|{ detail_stok_masuk : berisi
  barang ||--o{ detail_stok_masuk : masuk
  stok_keluar ||--|{ detail_stok_keluar : berisi
  barang ||--o{ detail_stok_keluar : keluar
  spk |o--o{ stok_keluar : memakai
  detail_stok_keluar ||--o| penggunaan_sparepart : ditagihkan
  transaksi_servis ||--o| pembayaran : dibayar
```

**Keputusan normalisasi**
- Pelanggan suatu transaksi diperoleh lewat kendaraan, jadi tidak disimpan ulang. Konsekuensinya, pemilik kendaraan tidak diganti setelah ada riwayat.
- Barang, jumlah, dan SPK pada pemakaian spare part diperoleh lewat stok keluar.
- `mekanik_id` di transaksi adalah penunjukan awal; di SPK adalah penanggung jawab resmi.
- Tabel tambahan `nomor_urut` membuat nomor otomatis aman saat dipakai bersamaan.

## Tahap 3: Struktur folder
```
bengkel_app/
  main.py          (dibuat di Tahap 5)
  config/          koneksi database (Tahap 4)
  models/          class OOP
  services/        logika bisnis dan transaksi database
  views/           tampilan CustomTkinter
  utils/           PDF, Excel, validasi
  database/        schema.sql, seed.sql (menyusul)
  tests/           pengujian tiap modul
  assets/  docs/  requirements.txt
```

## Penyesuaian dengan presentasi Kelompok 1
- `DetailServis`: ditambah `jumlah` dan `subtotal`.
- Polimorfisme: `biaya_dasar` Motor Rp50.000, Mobil Rp100.000 (angka contoh di slide), ditambahkan ke subtotal layanan dan termasuk total jasa.
- Nama class dan method mengikuti class diagram (`User`, `LayananServis`, `DetailServis`, `Laporan`); `merk`, `spesialisasi`, `harga` dipetakan ke kolom `merek`, `keahlian`, `harga_jasa`.
- `total_biaya` dihitung dari detail; `jumlah_bayar` = kolom `uang_diterima`.
- Abstraksi memakai `abc.ABC`; semua atribut private.

### Tambahan untuk class diagram dan alur sistem di PPT
- Class: `SPK`, `Barang`, `Supplier`, `StokMasuk`, `StokKeluar`.
- Role: `Mekanik` (dashboard berisi SPK miliknya).
- Menu: SPK, Manajemen Stok, Supplier, Pembayaran.
