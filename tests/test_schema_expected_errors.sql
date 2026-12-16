-- TAHAP 4 - PENGUJIAN DATABASE: ATURAN STOK YANG HARUS DITOLAK
-- Jalankan SETELAH tests/test_schema.sql berhasil.
-- Ganti angka di SET @uji_barang_id dan SET @uji_stok_keluar_id
-- menggunakan ID hasil SELECT terakhir dari test_schema.sql.
-- Jalankan setiap blok secara TERPISAH. Error yang dijelaskan adalah hasil yang benar.

USE db_bengkel;

-- GANTI kedua angka ini sesuai hasil pengujian alur normal.
SET @uji_barang_id = 1;
SET @uji_stok_keluar_id = 1;

-- UJI A: stok awal setelah alur normal harus 3.
SELECT id, nama, stok
FROM barang
WHERE id = @uji_barang_id;

-- UJI B: mengeluarkan 10 saat stok hanya 3 HARUS DITOLAK.
-- Jalankan perintah INSERT ini sendirian.
INSERT INTO detail_stok_keluar (stok_keluar_id, barang_id, jumlah)
VALUES (@uji_stok_keluar_id, @uji_barang_id, 10);
-- Hasil benar: error "Stok tidak mencukupi".
-- Jangan gabungkan perintah di bawah dalam eksekusi yang sama dengan INSERT di atas.

-- UJI C: mengubah stok secara langsung HARUS DITOLAK.
-- Jalankan perintah UPDATE ini sendirian setelah UJI B.
UPDATE barang
SET stok = 50
WHERE id = @uji_barang_id;
-- Hasil benar: error "Stok hanya boleh diubah lewat stok masuk/keluar".

-- UJI D: cek stok sekali lagi. Seharusnya tetap 3.
SELECT id, nama, stok
FROM barang
WHERE id = @uji_barang_id;
