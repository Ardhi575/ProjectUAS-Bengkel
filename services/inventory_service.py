"""Mutasi persediaan melalui tabel stok masuk dan stok keluar."""
from services.transaction_service import TransactionService


class InventoryService:
    def __init__(self, db): self.db = db

    def stok_barang(self):
        return self.db.fetch_all(
            "SELECT b.id,b.kode,b.nama,k.nama AS kategori,b.satuan,b.harga_beli,b.harga_jual,b.stok,b.stok_minimum,b.lokasi "
            "FROM barang b JOIN kategori_barang k ON k.id=b.kategori_id ORDER BY b.nama"
        )

    def stok_masuk(self, user_id, barang_id, jumlah, harga_beli, supplier_id=None, keterangan=""):
        jumlah = int(jumlah)
        if jumlah < 1: raise ValueError("Jumlah stok masuk minimal 1.")
        with self.db.transaction() as cur:
            no = TransactionService._nomor(cur, "IN")
            cur.execute("INSERT INTO stok_masuk(no_masuk,supplier_id,user_id,keterangan) VALUES(%s,%s,%s,%s)",
                        (no, supplier_id or None, user_id, keterangan or None))
            header_id = cur.lastrowid
            cur.execute("INSERT INTO detail_stok_masuk(stok_masuk_id,barang_id,jumlah,harga_beli) VALUES(%s,%s,%s,%s)",
                        (header_id, barang_id, jumlah, harga_beli))
        return no

    def stok_keluar_manual(self, user_id, barang_id, jumlah, keterangan=""):
        jumlah = int(jumlah)
        if jumlah < 1: raise ValueError("Jumlah stok keluar minimal 1.")
        with self.db.transaction() as cur:
            no = TransactionService._nomor(cur, "OUT")
            cur.execute("INSERT INTO stok_keluar(no_keluar,jenis,user_id,keterangan) VALUES(%s,'Manual',%s,%s)",
                        (no, user_id, keterangan or None))
            header_id = cur.lastrowid
            cur.execute("INSERT INTO detail_stok_keluar(stok_keluar_id,barang_id,jumlah) VALUES(%s,%s,%s)",
                        (header_id, barang_id, jumlah))
        return no

    def gunakan_sparepart(self, user_id, spk_id, barang_id, jumlah):
        jumlah = int(jumlah)
        if jumlah < 1: raise ValueError("Jumlah spare part minimal 1.")
        with self.db.transaction() as cur:
            cur.execute("SELECT status FROM spk WHERE id=%s FOR UPDATE", (spk_id,))
            spk = cur.fetchone()
            if not spk or spk["status"] not in ("Diterima Mekanik", "Sedang Dikerjakan", "Menunggu Spare Part"):
                raise ValueError("SPK belum diterima atau sudah ditutup.")
            cur.execute("SELECT harga_jual FROM barang WHERE id=%s", (barang_id,))
            barang = cur.fetchone()
            if not barang: raise ValueError("Barang tidak ditemukan.")
            no = TransactionService._nomor(cur, "OUT")
            cur.execute("INSERT INTO stok_keluar(no_keluar,jenis,spk_id,user_id,keterangan) VALUES(%s,'Servis',%s,%s,%s)",
                        (no, spk_id, user_id, "Pemakaian spare part untuk servis"))
            out_id = cur.lastrowid
            cur.execute("INSERT INTO detail_stok_keluar(stok_keluar_id,barang_id,jumlah) VALUES(%s,%s,%s)",
                        (out_id, barang_id, jumlah))
            detail_id = cur.lastrowid
            cur.execute("INSERT INTO penggunaan_sparepart(detail_stok_keluar_id,harga_jual) VALUES(%s,%s)",
                        (detail_id, barang["harga_jual"]))
        return no

    def riwayat(self):
        return self.db.fetch_all(
            "SELECT 'Masuk' AS jenis,sm.no_masuk AS nomor,sm.tanggal,b.kode,b.nama,d.jumlah,sm.keterangan "
            "FROM detail_stok_masuk d JOIN stok_masuk sm ON sm.id=d.stok_masuk_id JOIN barang b ON b.id=d.barang_id "
            "UNION ALL SELECT 'Keluar',sk.no_keluar,sk.tanggal,b.kode,b.nama,d.jumlah,sk.keterangan "
            "FROM detail_stok_keluar d JOIN stok_keluar sk ON sk.id=d.stok_keluar_id JOIN barang b ON b.id=d.barang_id "
            "ORDER BY tanggal DESC LIMIT 300"
        )
