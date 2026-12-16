"""Operasi CRUD data master dengan whitelist tabel dan kolom."""

class MasterDataService:
    SPECS = {
        "pelanggan": ("id,nama,no_hp,alamat,email,tanggal_daftar", ("nama", "no_hp", "alamat", "email", "tanggal_daftar")),
        "kendaraan": ("id,pelanggan_id,no_polisi,merek,tipe,jenis,tahun,warna", ("pelanggan_id", "no_polisi", "merek", "tipe", "jenis", "tahun", "warna")),
        "mekanik": ("id,user_id,nama,no_hp,alamat,keahlian,status", ("user_id", "nama", "no_hp", "alamat", "keahlian", "status")),
        "layanan": ("id,nama,deskripsi,jenis_kendaraan,harga_jasa,estimasi_menit,aktif", ("nama", "deskripsi", "jenis_kendaraan", "harga_jasa", "estimasi_menit", "aktif")),
        "supplier": ("id,nama,nama_kontak,no_hp,email,alamat", ("nama", "nama_kontak", "no_hp", "email", "alamat")),
        "kategori_barang": ("id,nama", ("nama",)),
        "barang": ("id,kode,nama,kategori_id,merek,satuan,harga_beli,harga_jual,stok,stok_minimum,lokasi", ("kode", "nama", "kategori_id", "merek", "satuan", "harga_beli", "harga_jual", "stok_minimum", "lokasi")),
    }

    def __init__(self, db): self.db = db

    def daftar(self, table):
        if table not in self.SPECS: raise ValueError("Data master tidak dikenal.")
        cols = self.SPECS[table][0]
        # Tabel kendaraan tidak memiliki kolom "nama"; gunakan nomor polisi.
        order = "no_polisi" if table == "kendaraan" else "nama"
        return self.db.fetch_all(f"SELECT {cols} FROM {table} ORDER BY {order}")

    def simpan(self, table, data, record_id=None):
        if table not in self.SPECS: raise ValueError("Data master tidak dikenal.")
        allowed = self.SPECS[table][1]
        values = {k: v for k, v in data.items() if k in allowed}
        if not values: raise ValueError("Tidak ada data yang disimpan.")
        if table == "mekanik":
            if values.get("user_id") in ("", None):
                values["user_id"] = None
            else:
                user = self.db.fetch_one("SELECT role FROM users WHERE id=%s", (values["user_id"],))
                if not user or user["role"] != "Mekanik":
                    raise ValueError("Akun yang ditautkan harus memiliki role Mekanik.")
        if table == "barang": values.pop("stok", None)
        columns = list(values)
        if record_id is None:
            placeholders = ",".join(["%s"] * len(columns))
            sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
            return self.db.execute(sql, tuple(values[c] for c in columns))
        assignments = ",".join([f"{c}=%s" for c in columns])
        return self.db.execute(f"UPDATE {table} SET {assignments} WHERE id=%s", tuple(values[c] for c in columns) + (record_id,))

    def hapus(self, table, record_id):
        if table not in self.SPECS: raise ValueError("Data master tidak dikenal.")
        return self.db.execute(f"DELETE FROM {table} WHERE id=%s", (record_id,))

    def lookup(self, table, columns="id,nama"):
        allowed = {"pelanggan": "id,nama", "mekanik": "id,nama", "supplier": "id,nama",
                   "kategori_barang": "id,nama", "kendaraan": "id,no_polisi,merek,tipe", "layanan": "id,nama,harga_jasa,estimasi_menit"}
        if table not in allowed: raise ValueError("Lookup tidak dikenal.")
        return self.db.fetch_all(f"SELECT {allowed[table]} FROM {table} ORDER BY 1")
