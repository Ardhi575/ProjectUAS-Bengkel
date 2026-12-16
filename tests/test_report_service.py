"""Uji unit layanan laporan dan filter periode tanpa koneksi database."""
import importlib.util
import unittest
from pathlib import Path

# Muat modul secara langsung agar uji unit ini tidak membutuhkan koneksi DB
# maupun dependensi service lain seperti bcrypt.
MODULE_PATH = Path(__file__).resolve().parents[1] / "services" / "report_service.py"
SPEC = importlib.util.spec_from_file_location("report_service_under_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
ReportService = MODULE.ReportService


class FakeDB:
    def __init__(self, rows=None):
        self.rows = rows or []
        self.calls = []

    def fetch_all(self, sql, params=()):
        self.calls.append((sql, params))
        return self.rows


class TestReportService(unittest.TestCase):
    def test_laporan_transaksi_memakai_filter_periode(self):
        db = FakeDB([{"id": 1, "no_transaksi": "TRX-001"}])
        service = ReportService(db)

        rows = service.laporan_transaksi("2026-12-01", "2026-12-16")

        self.assertEqual(rows[0]["no_transaksi"], "TRX-001")
        sql, params = db.calls[0]
        self.assertIn("t.tanggal_masuk >= %s", sql)
        self.assertIn("DATE_ADD(%s, INTERVAL 1 DAY)", sql)
        self.assertEqual(params, ("2026-12-01", "2026-12-16"))

    def test_tanggal_tidak_valid_ditolak(self):
        service = ReportService(FakeDB())
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            service.laporan_transaksi("01-12-2026", None)

    def test_tanggal_mulai_tidak_boleh_melewati_tanggal_akhir(self):
        service = ReportService(FakeDB())
        with self.assertRaisesRegex(ValueError, "tidak boleh melewati"):
            service.riwayat_servis("2026-12-17", "2026-12-16")

    def test_riwayat_servis_mengembalikan_kolom_ringkasan(self):
        row = {
            "id": 5, "no_transaksi": "TRX-005", "tanggal_masuk": "2026-12-16",
            "pelanggan": "Pelanggan A", "no_polisi": "L 1234 AB", "kendaraan": "Honda Vario",
            "mekanik": "Mekanik A", "keluhan": "Mesin berisik", "status_transaksi": "Selesai",
            "total_biaya": 150000, "status_pembayaran": "Lunas", "detail_layanan": "Ganti Oli"
        }
        service = ReportService(FakeDB([row]))
        result = service.riwayat_servis()
        self.assertEqual(result[0]["id"], 5)
        self.assertEqual(result[0]["total_biaya"], 150000)
        self.assertNotIn("detail_layanan", result[0])


if __name__ == "__main__":
    unittest.main()
