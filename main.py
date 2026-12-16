"""Entry point aplikasi Sistem Informasi Manajemen Bengkel.
Jalankan dari direktori bengkel_app dengan: python main.py
"""
import sys
import customtkinter as ctk
from tkinter import messagebox

from config.database import Database, DatabaseError
from views.app_view import BengkelApp


def main():
    try:
        db = Database()
        # Periksa akses database dan tabel utama sebelum membuka antarmuka.
        db.fetch_one("SELECT COUNT(*) AS total FROM users")
    except Exception as exc:
        root = ctk.CTk()
        root.withdraw()
        messagebox.showerror(
            "Koneksi Database Gagal",
            "Aplikasi belum dapat terhubung ke database.\n\n"
            f"Detail: {exc}\n\n"
            "Periksa config/config.ini, pastikan server MySQL/MariaDB aktif, dan jalankan database/schema.sql terlebih dahulu.",
            parent=root,
        )
        root.destroy()
        return 1

    app = BengkelApp(db)
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
