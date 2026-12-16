"""Pembuatan transaksi servis, SPK, dan alur kerja bengkel."""
from datetime import date
from decimal import Decimal


class TransactionService:
    def __init__(self, db): self.db = db

    @staticmethod
    def _nomor(cur, prefix):
        today = date.today()
        cur.execute(
            "INSERT INTO nomor_urut(prefix,tanggal,terakhir) VALUES(%s,%s,1) "
            "ON DUPLICATE KEY UPDATE terakhir=terakhir+1", (prefix, today)
        )
        cur.execute("SELECT terakhir FROM nomor_urut WHERE prefix=%s AND tanggal=%s FOR UPDATE", (prefix, today))
        seq = cur.fetchone()["terakhir"]
        return f"{prefix}-{today:%Y%m%d}-{seq:04d}"

    def daftar_transaksi(self):
        return self.db.fetch_all(
            "SELECT t.id,t.no_transaksi,t.tanggal_masuk,k.no_polisi,k.merek,k.tipe,p.nama AS pelanggan, "
            "m.nama AS mekanik,t.status,t.biaya_dikonfirmasi,t.biaya_dasar "
            "FROM transaksi_servis t JOIN kendaraan k ON k.id=t.kendaraan_id "
            "JOIN pelanggan p ON p.id=k.pelanggan_id JOIN mekanik m ON m.id=t.mekanik_id ORDER BY t.id DESC"
        )

    def buat_transaksi(self, kendaraan_id, mekanik_id, user_id, keluhan, layanan):
        if not keluhan.strip(): raise ValueError("Keluhan wajib diisi.")
        if not layanan: raise ValueError("Pilih minimal satu layanan servis.")
        with self.db.transaction() as cur:
            cur.execute("SELECT jenis FROM kendaraan WHERE id=%s", (kendaraan_id,))
            kendaraan = cur.fetchone()
            if not kendaraan: raise ValueError("Kendaraan tidak ditemukan.")
            biaya_dasar = Decimal("50000") if kendaraan["jenis"] == "Motor" else Decimal("100000")
            no = self._nomor(cur, "TRX")
            cur.execute(
                "INSERT INTO transaksi_servis(no_transaksi,kendaraan_id,mekanik_id,user_id,keluhan,biaya_dasar) "
                "VALUES(%s,%s,%s,%s,%s,%s)", (no, kendaraan_id, mekanik_id, user_id, keluhan.strip(), biaya_dasar)
            )
            transaksi_id = cur.lastrowid
            for item in layanan:
                cur.execute("SELECT harga_jasa,estimasi_menit,jenis_kendaraan,aktif FROM layanan WHERE id=%s", (item["layanan_id"],))
                row = cur.fetchone()
                if not row or not row["aktif"]: raise ValueError("Layanan tidak ditemukan atau sudah nonaktif.")
                if row["jenis_kendaraan"] not in (kendaraan["jenis"], "Semua"):
                    raise ValueError("Jenis kendaraan tidak sesuai dengan layanan yang dipilih.")
                jumlah = int(item.get("jumlah", 1))
                if jumlah < 1: raise ValueError("Jumlah layanan minimal 1.")
                cur.execute(
                    "INSERT INTO detail_transaksi_servis(transaksi_id,layanan_id,jumlah,harga_jasa,estimasi_menit) "
                    "VALUES(%s,%s,%s,%s,%s)", (transaksi_id, item["layanan_id"], jumlah, row["harga_jasa"], row["estimasi_menit"])
                )
        return transaksi_id, no

    def konfirmasi_biaya(self, transaksi_id):
        row = self.db.fetch_one("SELECT status FROM transaksi_servis WHERE id=%s", (transaksi_id,))
        if not row: raise ValueError("Transaksi tidak ditemukan.")
        if row["status"] in ("Dibatalkan", "Dibayar"): raise ValueError("Transaksi ini tidak dapat dikonfirmasi.")
        self.db.execute("UPDATE transaksi_servis SET biaya_dikonfirmasi=1 WHERE id=%s", (transaksi_id,))

    def daftar_spk(self, user=None):
        sql = (
            "SELECT s.id,s.no_spk,s.transaksi_id,t.no_transaksi,k.no_polisi,p.nama AS pelanggan, "
            "m.nama AS mekanik,s.status,s.tanggal,s.catatan,s.hasil_pekerjaan "
            "FROM spk s JOIN transaksi_servis t ON t.id=s.transaksi_id "
            "JOIN kendaraan k ON k.id=t.kendaraan_id JOIN pelanggan p ON p.id=k.pelanggan_id "
            "JOIN mekanik m ON m.id=s.mekanik_id"
        )
        params = ()
        if user:
            mechanic = self.db.fetch_one("SELECT id FROM mekanik WHERE user_id=%s", (user.id,))
            if not mechanic: return []
            sql += " WHERE s.mekanik_id=%s"
            params = (mechanic["id"],)
        return self.db.fetch_all(sql + " ORDER BY s.id DESC", params)

    def buat_spk(self, transaksi_id, mekanik_id):
        with self.db.transaction() as cur:
            cur.execute("SELECT status FROM transaksi_servis WHERE id=%s FOR UPDATE", (transaksi_id,))
            trx = cur.fetchone()
            if not trx or trx["status"] in ("Dibatalkan", "Dibayar"):
                raise ValueError("Transaksi tidak tersedia untuk dibuatkan SPK.")
            no = self._nomor(cur, "SPK")
            cur.execute("INSERT INTO spk(no_spk,transaksi_id,mekanik_id) VALUES(%s,%s,%s)", (no, transaksi_id, mekanik_id))
            spk_id = cur.lastrowid
            cur.execute("SELECT id FROM detail_transaksi_servis WHERE transaksi_id=%s", (transaksi_id,))
            details = cur.fetchall()
            if not details: raise ValueError("Transaksi belum memiliki detail layanan.")
            for d in details:
                cur.execute("INSERT INTO detail_spk(spk_id,detail_transaksi_id) VALUES(%s,%s)", (spk_id, d["id"]))
            cur.execute("UPDATE transaksi_servis SET status='Diproses' WHERE id=%s", (transaksi_id,))
        return spk_id, no

    def ubah_status_spk(self, spk_id, status_baru, catatan=None, hasil=None):
        allowed = {"Menunggu", "Diterima Mekanik", "Sedang Dikerjakan", "Menunggu Spare Part", "Selesai", "Dibatalkan"}
        if status_baru not in allowed: raise ValueError("Status SPK tidak valid.")
        with self.db.transaction() as cur:
            cur.execute("SELECT status,transaksi_id,hasil_pekerjaan FROM spk WHERE id=%s FOR UPDATE", (spk_id,))
            old = cur.fetchone()
            if not old: raise ValueError("SPK tidak ditemukan.")
            transitions = {
                "Menunggu": {"Diterima Mekanik", "Dibatalkan"},
                "Diterima Mekanik": {"Sedang Dikerjakan", "Dibatalkan"},
                "Sedang Dikerjakan": {"Menunggu Spare Part", "Selesai", "Dibatalkan"},
                "Menunggu Spare Part": {"Sedang Dikerjakan", "Dibatalkan"},
                "Selesai": set(), "Dibatalkan": set(),
            }
            if status_baru != old["status"] and status_baru not in transitions[old["status"]]:
                raise ValueError(f"Perubahan status {old['status']} ke {status_baru} tidak diperbolehkan.")
            if status_baru == "Selesai" and not (hasil or "").strip() and not (old.get("hasil_pekerjaan") or "").strip():
                raise ValueError("Isi hasil pekerjaan sebelum menandai SPK selesai.")
            if status_baru == "Dibatalkan":
                cur.execute(
                    "SELECT COUNT(*) AS n FROM stok_keluar WHERE spk_id=%s AND jenis='Servis'", (spk_id,)
                )
                if cur.fetchone()["n"]:
                    raise ValueError("SPK sudah memakai spare part. Catat pengembalian sebagai stok masuk sebelum membatalkan.")
            cur.execute("UPDATE spk SET status=%s,catatan=COALESCE(%s,catatan),hasil_pekerjaan=COALESCE(%s,hasil_pekerjaan) WHERE id=%s",
                        (status_baru, catatan, hasil, spk_id))
            if status_baru == "Selesai":
                cur.execute("UPDATE detail_spk SET selesai=1 WHERE spk_id=%s", (spk_id,))
                cur.execute("UPDATE transaksi_servis SET status='Selesai' WHERE id=%s", (old["transaksi_id"],))
            elif status_baru == "Dibatalkan":
                cur.execute("UPDATE transaksi_servis SET status='Dibatalkan' WHERE id=%s", (old["transaksi_id"],))
