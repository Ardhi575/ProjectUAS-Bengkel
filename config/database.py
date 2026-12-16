"""Koneksi MySQL. Satu koneksi per unit kerja: commit jika sukses, rollback jika gagal."""
from configparser import ConfigParser
from contextlib import contextmanager
from pathlib import Path

import mysql.connector

CONFIG_PATH = Path(__file__).with_name("config.ini")


class DatabaseError(Exception):
    """Kesalahan database dengan pesan yang aman ditampilkan ke pengguna."""


class Database:
    _PESAN = {
        1045: "Username atau password MySQL salah.",
        1049: "Database belum dibuat. Jalankan database/schema.sql.",
        1062: "Data tersebut sudah ada.",
        1451: "Data masih dipakai oleh data lain sehingga tidak dapat dihapus.",
        1452: "Data rujukan tidak ditemukan.",
        2003: "Server MySQL tidak dapat dihubungi. Pastikan MySQL berjalan.",
    }

    def __init__(self, config_path=CONFIG_PATH):
        parser = ConfigParser(interpolation=None)
        if not parser.read(config_path, encoding="utf-8"):
            raise DatabaseError("config.ini belum ada. Salin dari config.example.ini.")
        cfg = parser["mysql"]
        self.__params = {
            "host": cfg.get("host", "localhost"),
            "port": cfg.getint("port", 3306),
            "user": cfg.get("user"),
            "password": cfg.get("password", ""),
            "database": cfg.get("database", "db_bengkel"),
            "charset": "utf8mb4",
            "collation": "utf8mb4_general_ci",
            "connection_timeout": 5,
        }

    def _terjemahkan(self, err):
        # 1644 = SIGNAL dari trigger, pesannya sudah berbahasa Indonesia
        if err.errno == 1644:
            return DatabaseError(err.msg)
        return DatabaseError(self._PESAN.get(err.errno, f"Kesalahan database: {err.msg}"))

    @contextmanager
    def transaction(self):
        conn = None
        try:
            conn = mysql.connector.connect(**self.__params)
            cursor = conn.cursor(dictionary=True, buffered=True)
            yield cursor
            conn.commit()
        except mysql.connector.Error as err:
            if conn and conn.is_connected():
                conn.rollback()
            raise self._terjemahkan(err) from err
        except Exception:
            # Pastikan perubahan dibatalkan juga saat terjadi error dari kode aplikasi.
            if conn and conn.is_connected():
                conn.rollback()
            raise
        finally:
            # Menutup koneksi tanpa commit otomatis membatalkan perubahan
            if conn:
                conn.close()

    def fetch_all(self, sql, params=()):
        with self.transaction() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def fetch_one(self, sql, params=()):
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=()):
        """Untuk INSERT/UPDATE/DELETE; mengembalikan id baru (lastrowid)."""
        with self.transaction() as cur:
            cur.execute(sql, params)
            return cur.lastrowid
