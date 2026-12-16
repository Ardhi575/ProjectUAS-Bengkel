-- Lingkungan yang diuji: MariaDB 10.4.32 (InnoDB).
CREATE DATABASE IF NOT EXISTS db_bengkel CHARACTER SET utf8mb4;
USE db_bengkel;

CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(50) NOT NULL UNIQUE,
 password_hash VARCHAR(100) NOT NULL, nama VARCHAR(100) NOT NULL,
 role ENUM('Admin','Petugas','Mekanik') NOT NULL, aktif BOOLEAN NOT NULL DEFAULT TRUE);
CREATE TABLE pelanggan (id INT AUTO_INCREMENT PRIMARY KEY, nama VARCHAR(100) NOT NULL, no_hp VARCHAR(20) NOT NULL,
 alamat VARCHAR(255) NOT NULL, email VARCHAR(100), tanggal_daftar DATE NOT NULL);
CREATE TABLE kendaraan (id INT AUTO_INCREMENT PRIMARY KEY, pelanggan_id INT NOT NULL, no_polisi VARCHAR(15) NOT NULL UNIQUE,
 merek VARCHAR(50) NOT NULL, tipe VARCHAR(50) NOT NULL, jenis ENUM('Motor','Mobil') NOT NULL, tahun SMALLINT NOT NULL, warna VARCHAR(30),
 FOREIGN KEY (pelanggan_id) REFERENCES pelanggan(id));
CREATE TABLE mekanik (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT UNIQUE, nama VARCHAR(100) NOT NULL, no_hp VARCHAR(20) NOT NULL,
 alamat VARCHAR(255), keahlian VARCHAR(150), status ENUM('Aktif','Nonaktif') NOT NULL DEFAULT 'Aktif',
 FOREIGN KEY (user_id) REFERENCES users(id));
CREATE TABLE layanan (id INT AUTO_INCREMENT PRIMARY KEY, nama VARCHAR(100) NOT NULL, deskripsi TEXT,
 jenis_kendaraan ENUM('Motor','Mobil','Semua') NOT NULL, harga_jasa DECIMAL(12,2) NOT NULL CHECK (harga_jasa>=0),
 estimasi_menit INT NOT NULL CHECK (estimasi_menit>0), aktif BOOLEAN NOT NULL DEFAULT TRUE, UNIQUE (nama, jenis_kendaraan));
CREATE TABLE transaksi_servis (id INT AUTO_INCREMENT PRIMARY KEY, no_transaksi VARCHAR(25) NOT NULL UNIQUE,
 tanggal_masuk DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, kendaraan_id INT NOT NULL, mekanik_id INT NOT NULL, user_id INT NOT NULL,
 keluhan TEXT NOT NULL, biaya_dasar DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (biaya_dasar>=0), status ENUM('Baru','Diproses','Selesai','Dibayar','Dibatalkan') NOT NULL DEFAULT 'Baru',
 biaya_dikonfirmasi BOOLEAN NOT NULL DEFAULT FALSE,
 FOREIGN KEY (kendaraan_id) REFERENCES kendaraan(id), FOREIGN KEY (mekanik_id) REFERENCES mekanik(id), FOREIGN KEY (user_id) REFERENCES users(id));
CREATE TABLE detail_transaksi_servis (id INT AUTO_INCREMENT PRIMARY KEY, transaksi_id INT NOT NULL, layanan_id INT NOT NULL,
 jumlah INT NOT NULL DEFAULT 1 CHECK (jumlah>0), harga_jasa DECIMAL(12,2) NOT NULL CHECK (harga_jasa>=0),
 subtotal DECIMAL(12,2) AS (jumlah*harga_jasa) STORED, estimasi_menit INT NOT NULL, UNIQUE (transaksi_id, layanan_id),
 FOREIGN KEY (transaksi_id) REFERENCES transaksi_servis(id), FOREIGN KEY (layanan_id) REFERENCES layanan(id));
CREATE TABLE spk (id INT AUTO_INCREMENT PRIMARY KEY, no_spk VARCHAR(25) NOT NULL UNIQUE, transaksi_id INT NOT NULL, mekanik_id INT NOT NULL,
 tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 status ENUM('Menunggu','Diterima Mekanik','Sedang Dikerjakan','Menunggu Spare Part','Selesai','Dibatalkan') NOT NULL DEFAULT 'Menunggu',
 catatan TEXT, hasil_pekerjaan TEXT,
 transaksi_aktif INT AS (IF(status='Dibatalkan', NULL, transaksi_id)) VIRTUAL UNIQUE,
 FOREIGN KEY (transaksi_id) REFERENCES transaksi_servis(id), FOREIGN KEY (mekanik_id) REFERENCES mekanik(id));
CREATE TABLE detail_spk (id INT AUTO_INCREMENT PRIMARY KEY, spk_id INT NOT NULL, detail_transaksi_id INT NOT NULL,
 selesai BOOLEAN NOT NULL DEFAULT FALSE, UNIQUE (spk_id, detail_transaksi_id),
 FOREIGN KEY (spk_id) REFERENCES spk(id), FOREIGN KEY (detail_transaksi_id) REFERENCES detail_transaksi_servis(id));
CREATE TABLE kategori_barang (id INT AUTO_INCREMENT PRIMARY KEY, nama VARCHAR(50) NOT NULL UNIQUE);
CREATE TABLE barang (id INT AUTO_INCREMENT PRIMARY KEY, kode VARCHAR(30) NOT NULL UNIQUE, nama VARCHAR(100) NOT NULL, kategori_id INT NOT NULL,
 merek VARCHAR(50), satuan VARCHAR(20) NOT NULL, harga_beli DECIMAL(12,2) NOT NULL CHECK (harga_beli>=0),
 harga_jual DECIMAL(12,2) NOT NULL CHECK (harga_jual>=0), stok INT NOT NULL DEFAULT 0 CHECK (stok>=0),
 stok_minimum INT NOT NULL DEFAULT 0 CHECK (stok_minimum>=0), lokasi VARCHAR(50), FOREIGN KEY (kategori_id) REFERENCES kategori_barang(id));
CREATE TABLE supplier (id INT AUTO_INCREMENT PRIMARY KEY, nama VARCHAR(100) NOT NULL, nama_kontak VARCHAR(100),
 no_hp VARCHAR(20) NOT NULL, email VARCHAR(100), alamat VARCHAR(255));
CREATE TABLE stok_masuk (id INT AUTO_INCREMENT PRIMARY KEY, no_masuk VARCHAR(25) NOT NULL UNIQUE, tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 supplier_id INT, user_id INT NOT NULL, keterangan VARCHAR(255),
 FOREIGN KEY (supplier_id) REFERENCES supplier(id), FOREIGN KEY (user_id) REFERENCES users(id));
CREATE TABLE detail_stok_masuk (id INT AUTO_INCREMENT PRIMARY KEY, stok_masuk_id INT NOT NULL, barang_id INT NOT NULL,
 jumlah INT NOT NULL CHECK (jumlah>0), harga_beli DECIMAL(12,2) NOT NULL,
 FOREIGN KEY (stok_masuk_id) REFERENCES stok_masuk(id), FOREIGN KEY (barang_id) REFERENCES barang(id));
CREATE TABLE stok_keluar (id INT AUTO_INCREMENT PRIMARY KEY, no_keluar VARCHAR(25) NOT NULL UNIQUE, tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 jenis ENUM('Servis','Manual') NOT NULL, spk_id INT, user_id INT NOT NULL, keterangan VARCHAR(255),
 FOREIGN KEY (spk_id) REFERENCES spk(id), FOREIGN KEY (user_id) REFERENCES users(id));
CREATE TABLE detail_stok_keluar (id INT AUTO_INCREMENT PRIMARY KEY, stok_keluar_id INT NOT NULL, barang_id INT NOT NULL,
 jumlah INT NOT NULL CHECK (jumlah>0),
 FOREIGN KEY (stok_keluar_id) REFERENCES stok_keluar(id), FOREIGN KEY (barang_id) REFERENCES barang(id));
CREATE TABLE penggunaan_sparepart (id INT AUTO_INCREMENT PRIMARY KEY, detail_stok_keluar_id INT NOT NULL UNIQUE,
 harga_jual DECIMAL(12,2) NOT NULL, FOREIGN KEY (detail_stok_keluar_id) REFERENCES detail_stok_keluar(id));
CREATE TABLE pembayaran (id INT AUTO_INCREMENT PRIMARY KEY, no_pembayaran VARCHAR(25) NOT NULL UNIQUE, transaksi_id INT NOT NULL UNIQUE,
 user_id INT NOT NULL, tanggal DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 total_jasa DECIMAL(12,2) NOT NULL, total_sparepart DECIMAL(12,2) NOT NULL, diskon DECIMAL(12,2) NOT NULL DEFAULT 0,
 total DECIMAL(12,2) AS (total_jasa+total_sparepart-diskon) STORED,
 metode ENUM('Tunai','Transfer','QRIS') NOT NULL, uang_diterima DECIMAL(12,2) NOT NULL,
 kembalian DECIMAL(12,2) AS (uang_diterima-(total_jasa+total_sparepart-diskon)) STORED,
 status ENUM('Lunas','Batal') NOT NULL DEFAULT 'Lunas',
 CHECK (diskon>=0 AND diskon<=total_jasa+total_sparepart), CHECK (uang_diterima>=total_jasa+total_sparepart-diskon),
 FOREIGN KEY (transaksi_id) REFERENCES transaksi_servis(id), FOREIGN KEY (user_id) REFERENCES users(id));
CREATE TABLE nomor_urut (prefix VARCHAR(5), tanggal DATE, terakhir INT NOT NULL, PRIMARY KEY (prefix, tanggal));

-- Stok hanya berubah lewat mutasi
DELIMITER $$
CREATE TRIGGER barang_bi BEFORE INSERT ON barang FOR EACH ROW SET NEW.stok = 0$$
CREATE TRIGGER barang_bu BEFORE UPDATE ON barang FOR EACH ROW
BEGIN
 IF NEW.stok <> OLD.stok AND COALESCE(@mutasi,0) <> 1 THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Stok hanya boleh diubah lewat stok masuk/keluar';
 END IF;
END$$
CREATE TRIGGER masuk_ai AFTER INSERT ON detail_stok_masuk FOR EACH ROW
BEGIN SET @mutasi=1; UPDATE barang SET stok=stok+NEW.jumlah WHERE id=NEW.barang_id; SET @mutasi=0; END$$
CREATE TRIGGER keluar_bi BEFORE INSERT ON detail_stok_keluar FOR EACH ROW
BEGIN
 IF (SELECT stok FROM barang WHERE id=NEW.barang_id FOR UPDATE) < NEW.jumlah THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Stok tidak mencukupi';
 END IF;
END$$
CREATE TRIGGER keluar_ai AFTER INSERT ON detail_stok_keluar FOR EACH ROW
BEGIN SET @mutasi=1; UPDATE barang SET stok=stok-NEW.jumlah WHERE id=NEW.barang_id; SET @mutasi=0; END$$
CREATE TRIGGER masuk_bu BEFORE UPDATE ON detail_stok_masuk FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Riwayat stok tidak boleh diubah'$$
CREATE TRIGGER masuk_bd BEFORE DELETE ON detail_stok_masuk FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Riwayat stok tidak boleh dihapus'$$
CREATE TRIGGER keluar_bu BEFORE UPDATE ON detail_stok_keluar FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Riwayat stok tidak boleh diubah'$$
CREATE TRIGGER keluar_bd BEFORE DELETE ON detail_stok_keluar FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Riwayat stok tidak boleh dihapus'$$
DELIMITER ;
