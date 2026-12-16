"""Entitas domain untuk Sistem Informasi Manajemen Bengkel."""
from abc import ABC, abstractmethod
from decimal import Decimal


class User(ABC):
    def __init__(self, user_id, username, nama):
        self.__id = user_id
        self.__username = username
        self.__nama = nama

    @property
    def id(self): return self.__id
    @property
    def username(self): return self.__username
    @property
    def nama(self): return self.__nama

    @abstractmethod
    def get_menu(self):
        raise NotImplementedError


class Admin(User):
    def get_menu(self):
        return ("Dashboard", "Pelanggan", "Kendaraan", "Mekanik", "Layanan", "Kategori Barang",
                "Transaksi Servis", "Riwayat Servis", "SPK", "Barang", "Supplier", "Stok Masuk",
                "Stok Keluar", "Pembayaran", "Laporan", "Pengguna")


class Petugas(User):
    def get_menu(self):
        return ("Dashboard", "Pelanggan", "Kendaraan", "Transaksi Servis", "Riwayat Servis", "SPK", "Pembayaran", "Laporan")


class MekanikUser(User):
    def get_menu(self):
        return ("Dashboard", "SPK")


class LayananServis:
    def __init__(self, nama, jenis_kendaraan, harga_jasa, estimasi_menit, deskripsi="", layanan_id=None):
        self.__id = layanan_id
        self.__nama = nama
        self.__jenis_kendaraan = jenis_kendaraan
        self.__harga_jasa = Decimal(str(harga_jasa))
        self.__estimasi_menit = int(estimasi_menit)
        self.__deskripsi = deskripsi

    @property
    def id(self): return self.__id
    @property
    def nama(self): return self.__nama
    @property
    def jenis_kendaraan(self): return self.__jenis_kendaraan
    @property
    def harga_jasa(self): return self.__harga_jasa
    @property
    def estimasi_menit(self): return self.__estimasi_menit
    @property
    def deskripsi(self): return self.__deskripsi


class DetailServis:
    def __init__(self, layanan, jumlah=1, harga_jasa=None):
        self.__layanan = layanan
        self.__jumlah = int(jumlah)
        self.__harga_jasa = Decimal(str(harga_jasa if harga_jasa is not None else layanan.harga_jasa))
        if self.__jumlah < 1:
            raise ValueError("Jumlah layanan minimal 1.")

    @property
    def layanan(self): return self.__layanan
    @property
    def jumlah(self): return self.__jumlah
    @property
    def harga_jasa(self): return self.__harga_jasa
    @property
    def subtotal(self): return self.__harga_jasa * self.__jumlah


class SPK:
    def __init__(self, no_spk, transaksi_id, mekanik_id, status="Menunggu", spk_id=None):
        self.__id = spk_id
        self.__no_spk = no_spk
        self.__transaksi_id = transaksi_id
        self.__mekanik_id = mekanik_id
        self.__status = status

    @property
    def id(self): return self.__id
    @property
    def no_spk(self): return self.__no_spk
    @property
    def transaksi_id(self): return self.__transaksi_id
    @property
    def mekanik_id(self): return self.__mekanik_id
    @property
    def status(self): return self.__status


class Barang:
    def __init__(self, kode, nama, harga_beli, harga_jual, stok=0, barang_id=None):
        self.__id = barang_id
        self.__kode = kode
        self.__nama = nama
        self.__harga_beli = Decimal(str(harga_beli))
        self.__harga_jual = Decimal(str(harga_jual))
        self.__stok = int(stok)

    @property
    def id(self): return self.__id
    @property
    def kode(self): return self.__kode
    @property
    def nama(self): return self.__nama
    @property
    def harga_beli(self): return self.__harga_beli
    @property
    def harga_jual(self): return self.__harga_jual
    @property
    def stok(self): return self.__stok


class Supplier:
    def __init__(self, nama, no_hp, supplier_id=None, email=None, alamat=None):
        self.__id = supplier_id
        self.__nama = nama
        self.__no_hp = no_hp
        self.__email = email
        self.__alamat = alamat

    @property
    def id(self): return self.__id
    @property
    def nama(self): return self.__nama
    @property
    def no_hp(self): return self.__no_hp
    @property
    def email(self): return self.__email
    @property
    def alamat(self): return self.__alamat


class StokMasuk:
    def __init__(self, no_masuk, supplier_id, user_id, keterangan="", stok_masuk_id=None):
        self.__id = stok_masuk_id
        self.__no_masuk = no_masuk
        self.__supplier_id = supplier_id
        self.__user_id = user_id
        self.__keterangan = keterangan

    @property
    def id(self): return self.__id
    @property
    def no_masuk(self): return self.__no_masuk
    @property
    def supplier_id(self): return self.__supplier_id
    @property
    def user_id(self): return self.__user_id
    @property
    def keterangan(self): return self.__keterangan


class StokKeluar:
    def __init__(self, no_keluar, jenis, user_id, spk_id=None, keterangan="", stok_keluar_id=None):
        self.__id = stok_keluar_id
        self.__no_keluar = no_keluar
        self.__jenis = jenis
        self.__user_id = user_id
        self.__spk_id = spk_id
        self.__keterangan = keterangan

    @property
    def id(self): return self.__id
    @property
    def no_keluar(self): return self.__no_keluar
    @property
    def jenis(self): return self.__jenis
    @property
    def user_id(self): return self.__user_id
    @property
    def spk_id(self): return self.__spk_id
    @property
    def keterangan(self): return self.__keterangan


class Laporan(ABC):
    @abstractmethod
    def ambil_data(self):
        raise NotImplementedError


class LaporanRingkasan(Laporan):
    def __init__(self, database):
        self.__database = database

    def ambil_data(self):
        return self.__database.fetch_one(
            "SELECT COUNT(*) AS jumlah_transaksi, "
            "COALESCE(SUM(CASE WHEN status='Dibayar' THEN 1 ELSE 0 END),0) AS transaksi_dibayar "
            "FROM transaksi_servis"
        ) or {"jumlah_transaksi": 0, "transaksi_dibayar": 0}
