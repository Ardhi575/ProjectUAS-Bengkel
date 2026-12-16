"""Jalankan dari folder bengkel_app:  python -m unittest tests.test_database -v"""
import unittest

from config.database import Database, DatabaseError

SQL = "INSERT INTO kategori_barang (nama) VALUES (%s)"
CARI = "SELECT * FROM kategori_barang WHERE nama=%s"


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db = Database()

    def tearDown(self):
        self.db.execute("DELETE FROM kategori_barang WHERE nama LIKE %s", ("__tes%",))

    def test_koneksi(self):
        self.assertEqual(self.db.fetch_one("SELECT 1 AS ok")["ok"], 1)

    def test_insert_dan_duplikat(self):
        self.db.execute(SQL, ("__tes",))
        with self.assertRaisesRegex(DatabaseError, "sudah ada"):
            self.db.execute(SQL, ("__tes",))

    def test_rollback(self):
        with self.assertRaises(RuntimeError):
            with self.db.transaction() as cur:
                cur.execute(SQL, ("__tes_rollback",))
                raise RuntimeError("gagal di tengah proses")
        self.assertIsNone(self.db.fetch_one(CARI, ("__tes_rollback",)))

    def test_sql_injection(self):
        self.assertEqual(self.db.fetch_all(CARI, ("' OR '1'='1",)), [])


if __name__ == "__main__":
    unittest.main()
