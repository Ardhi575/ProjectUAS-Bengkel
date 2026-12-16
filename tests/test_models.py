"""Uji unit ringan untuk entitas domain Tahap 5."""
import unittest
from decimal import Decimal
from models import Admin, Petugas, MekanikUser, LayananServis, DetailServis, Barang


class TestDomainModels(unittest.TestCase):
    def test_role_menghasilkan_menu_berbeda(self):
        self.assertIn("Pengguna", Admin(1, "admin", "Admin").get_menu())
        self.assertIn("Riwayat Servis", Admin(1, "admin", "Admin").get_menu())
        self.assertNotIn("Pengguna", Petugas(2, "kasir", "Kasir").get_menu())
        self.assertIn("Riwayat Servis", Petugas(2, "kasir", "Kasir").get_menu())
        self.assertEqual(MekanikUser(3, "mekanik", "Mekanik").get_menu(), ("Dashboard", "SPK"))

    def test_subtotal_detail_servis(self):
        layanan = LayananServis("Ganti Oli", "Motor", "45000", 20)
        detail = DetailServis(layanan, jumlah=2)
        self.assertEqual(detail.subtotal, Decimal("90000"))

    def test_barang_menyimpan_nilai_mata_uang(self):
        barang = Barang("OLI-01", "Oli Mesin", "30000", "42000", 4)
        self.assertEqual(barang.harga_jual, Decimal("42000"))
        self.assertEqual(barang.stok, 4)


if __name__ == "__main__":
    unittest.main()
