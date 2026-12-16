"""Autentikasi, pembuatan akun pertama, dan manajemen pengguna."""
import bcrypt
from config.database import DatabaseError
from models import Admin, Petugas, MekanikUser


class AuthService:
    def __init__(self, db): self.db = db

    def jumlah_user(self):
        row = self.db.fetch_one("SELECT COUNT(*) AS total FROM users")
        return int(row["total"])

    def perlu_setup_admin(self):
        # Skrip uji Tahap 4 membuat akun dummy dengan password_hash='x'.
        # Setup awal tetap ditampilkan selama belum ada satu pun hash bcrypt valid.
        row = self.db.fetch_one("SELECT COUNT(*) AS total FROM users WHERE password_hash LIKE '$2%'")
        return int(row["total"]) == 0

    def buat_admin_pertama(self, username, nama, password):
        if not self.perlu_setup_admin():
            raise ValueError("Akun Admin valid sudah tersedia. Silakan login.")
        self._validasi_akun(username, nama, password)
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        return self.db.execute(
            "INSERT INTO users (username,password_hash,nama,role,aktif) VALUES (%s,%s,%s,'Admin',1)",
            (username.strip(), hashed, nama.strip()),
        )

    def tambah_user(self, username, nama, password, role, aktif=True):
        self._validasi_akun(username, nama, password)
        if role not in ("Admin", "Petugas", "Mekanik"):
            raise ValueError("Role pengguna tidak valid.")
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        return self.db.execute(
            "INSERT INTO users (username,password_hash,nama,role,aktif) VALUES (%s,%s,%s,%s,%s)",
            (username.strip(), hashed, nama.strip(), role, int(bool(aktif))),
        )

    @staticmethod
    def _validasi_akun(username, nama, password):
        username = (username or "").strip()
        nama = (nama or "").strip()
        if not username or not nama or not password:
            raise ValueError("Username, nama, dan password wajib diisi.")
        if len(password) < 8:
            raise ValueError("Password minimal 8 karakter.")
        if len(password.encode("utf-8")) > 72:
            raise ValueError("Password maksimal 72 byte untuk enkripsi bcrypt.")
        if len(username) > 50 or len(nama) > 100:
            raise ValueError("Username maksimal 50 karakter dan nama maksimal 100 karakter.")

    def login(self, username, password):
        user = self.db.fetch_one("SELECT * FROM users WHERE username=%s AND aktif=1", (username.strip(),))
        if not user:
            return None
        stored_hash = user["password_hash"] or ""
        if not stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
            return None
        try:
            if not bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8")):
                return None
        except ValueError:
            return None
        role_map = {"Admin": Admin, "Petugas": Petugas, "Mekanik": MekanikUser}
        cls = role_map.get(user["role"])
        return cls(user["id"], user["username"], user["nama"]) if cls else None

    def daftar_user(self):
        return self.db.fetch_all("SELECT id,username,nama,role,aktif FROM users ORDER BY id DESC")

    def ubah_status(self, user_id, aktif):
        self.db.execute("UPDATE users SET aktif=%s WHERE id=%s", (int(bool(aktif)), user_id))

    def ubah_password(self, user_id, password):
        if len(password) < 8: raise ValueError("Password minimal 8 karakter.")
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        self.db.execute("UPDATE users SET password_hash=%s WHERE id=%s", (hashed, user_id))
