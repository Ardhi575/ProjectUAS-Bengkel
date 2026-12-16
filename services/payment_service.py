"""Perhitungan dan pencatatan pembayaran transaksi servis."""
from decimal import Decimal
from services.transaction_service import TransactionService


class PaymentService:
    def __init__(self, db): self.db = db

    def hitung_tagihan(self, transaksi_id):
        trx = self.db.fetch_one("SELECT id,status,biaya_dasar,biaya_dikonfirmasi FROM transaksi_servis WHERE id=%s", (transaksi_id,))
        if not trx: raise ValueError("Transaksi tidak ditemukan.")
        if trx["status"] != "Selesai": raise ValueError("Pembayaran hanya dapat dilakukan setelah SPK selesai.")
        if not trx["biaya_dikonfirmasi"]: raise ValueError("Biaya belum dikonfirmasi petugas.")
        jasa = self.db.fetch_one("SELECT COALESCE(SUM(jumlah*harga_jasa),0)+%s AS total FROM detail_transaksi_servis WHERE transaksi_id=%s",
                                 (trx["biaya_dasar"], transaksi_id))["total"]
        spare = self.db.fetch_one(
            "SELECT COALESCE(SUM(ps.harga_jual*dsk.jumlah),0) AS total FROM spk s "
            "JOIN stok_keluar sk ON sk.spk_id=s.id AND sk.jenis='Servis' "
            "JOIN detail_stok_keluar dsk ON dsk.stok_keluar_id=sk.id "
            "JOIN penggunaan_sparepart ps ON ps.detail_stok_keluar_id=dsk.id "
            "WHERE s.transaksi_id=%s AND s.status='Selesai'", (transaksi_id,)
        )["total"]
        return Decimal(str(jasa)), Decimal(str(spare))

    def buat_pembayaran(self, transaksi_id, user_id, metode, diskon, uang_diterima):
        if metode not in ("Tunai", "Transfer", "QRIS"): raise ValueError("Metode pembayaran tidak valid.")
        jasa, spare = self.hitung_tagihan(transaksi_id)
        diskon, uang = Decimal(str(diskon)), Decimal(str(uang_diterima))
        total = jasa + spare - diskon
        if diskon < 0 or diskon > jasa + spare: raise ValueError("Diskon tidak valid.")
        if uang < total: raise ValueError("Uang diterima kurang dari total tagihan.")
        with self.db.transaction() as cur:
            no = TransactionService._nomor(cur, "PAY")
            cur.execute(
                "INSERT INTO pembayaran(no_pembayaran,transaksi_id,user_id,total_jasa,total_sparepart,diskon,metode,uang_diterima) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                (no, transaksi_id, user_id, jasa, spare, diskon, metode, uang)
            )
            cur.execute("UPDATE transaksi_servis SET status='Dibayar' WHERE id=%s", (transaksi_id,))
        return no, total, uang-total

    def detail_nota(self, payment_id):
        header = self.db.fetch_one(
            "SELECT p.*,t.no_transaksi,t.tanggal_masuk,t.keluhan,k.no_polisi,k.merek,k.tipe, "
            "pel.nama AS pelanggan,pel.no_hp,pel.alamat,u.nama AS petugas "
            "FROM pembayaran p JOIN transaksi_servis t ON t.id=p.transaksi_id "
            "JOIN kendaraan k ON k.id=t.kendaraan_id JOIN pelanggan pel ON pel.id=k.pelanggan_id "
            "JOIN users u ON u.id=p.user_id WHERE p.id=%s", (payment_id,)
        )
        if not header: raise ValueError("Data pembayaran tidak ditemukan.")
        jasa = self.db.fetch_all(
            "SELECT l.nama,d.jumlah,d.harga_jasa,d.subtotal FROM detail_transaksi_servis d "
            "JOIN layanan l ON l.id=d.layanan_id WHERE d.transaksi_id=%s", (header["transaksi_id"],)
        )
        spare = self.db.fetch_all(
            "SELECT b.nama,d.jumlah,ps.harga_jual,(d.jumlah*ps.harga_jual) AS subtotal "
            "FROM spk s JOIN stok_keluar sk ON sk.spk_id=s.id AND sk.jenis='Servis' "
            "JOIN detail_stok_keluar d ON d.stok_keluar_id=sk.id JOIN barang b ON b.id=d.barang_id "
            "JOIN penggunaan_sparepart ps ON ps.detail_stok_keluar_id=d.id "
            "WHERE s.transaksi_id=%s AND s.status='Selesai'", (header["transaksi_id"],)
        )
        return header, jasa, spare

    def daftar_pembayaran(self):
        return self.db.fetch_all(
            "SELECT p.id,p.no_pembayaran,p.tanggal,t.no_transaksi,p.total_jasa,p.total_sparepart,p.diskon,p.total,p.metode,p.uang_diterima,p.kembalian,p.status "
            "FROM pembayaran p JOIN transaksi_servis t ON t.id=p.transaksi_id ORDER BY p.id DESC"
        )
