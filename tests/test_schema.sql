-- TAHAP 4 - PENGUJIAN DATABASE: ALUR STOK NORMAL
-- Jalankan pada database db_bengkel setelah database/schema.sql berhasil di-import.
-- Jalankan seluruh file ini SEKALI pada database pengujian.
-- Data uji sengaja disimpan agar dapat dipakai pada file test_schema_expected_errors.sql.
-- Hasil akhir yang diharapkan: stok barang uji = 3 (masuk 5, keluar 2).

USE db_bengkel;

-- 1. Buat user uji dan ambil ID otomatis.
INSERT INTO users (username, password_hash, nama, role, aktif)
VALUES (CONCAT('uji4_', REPLACE(UUID(), '-', '')), 'x', 'User Uji Tahap 4', 'Admin', 1);
SET @uji_user_id = LAST_INSERT_ID();

-- 2. Buat kategori dan barang uji. Stok awal dipaksa trigger menjadi 0.
INSERT INTO kategori_barang (nama)
VALUES (CONCAT('Kategori Uji ', REPLACE(UUID(), '-', '')));
SET @uji_kategori_id = LAST_INSERT_ID();

INSERT INTO barang
(kode, nama, kategori_id, satuan, harga_beli, harga_jual, stok)
VALUES
(CONCAT('UJI4-', REPLACE(UUID(), '-', '')), 'Barang Uji Tahap 4',
 @uji_kategori_id, 'unit', 1, 2, 99);
SET @uji_barang_id = LAST_INSERT_ID();

-- 3. Catat stok masuk 5 unit.
INSERT INTO stok_masuk (no_masuk, user_id, keterangan)
VALUES (CONCAT('UJI4-M-', REPLACE(UUID(), '-', '')), @uji_user_id, 'Pengujian Tahap 4');
SET @uji_stok_masuk_id = LAST_INSERT_ID();

INSERT INTO detail_stok_masuk (stok_masuk_id, barang_id, jumlah, harga_beli)
VALUES (@uji_stok_masuk_id, @uji_barang_id, 5, 1);

-- 4. Catat stok keluar 2 unit.
INSERT INTO stok_keluar (no_keluar, jenis, user_id, keterangan)
VALUES (CONCAT('UJI4-K-', REPLACE(UUID(), '-', '')), 'Manual', @uji_user_id, 'Pengujian Tahap 4');
SET @uji_stok_keluar_id = LAST_INSERT_ID();

INSERT INTO detail_stok_keluar (stok_keluar_id, barang_id, jumlah)
VALUES (@uji_stok_keluar_id, @uji_barang_id, 2);

-- 5. Tampilkan hasil dan ID yang diperlukan untuk pengujian berikutnya.
SELECT
    b.id AS barang_id_uji,
    b.nama,
    b.stok AS stok_aktual,
    3 AS stok_yang_diharapkan,
    CASE WHEN b.stok = 3 THEN 'LULUS' ELSE 'GAGAL' END AS hasil
FROM barang AS b
WHERE b.id = @uji_barang_id;

SELECT
    @uji_barang_id AS catat_barang_id,
    @uji_stok_keluar_id AS catat_stok_keluar_id;
