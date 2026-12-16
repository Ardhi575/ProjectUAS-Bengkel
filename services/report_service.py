"""Query dashboard, laporan transaksi, riwayat servis, dan stok minimum."""
from datetime import date


class ReportService:
    def __init__(self, db):
        self.db = db

    def dashboard(self):
        queries = {
            "pelanggan": "SELECT COUNT(*) n FROM pelanggan",
            "kendaraan": "SELECT COUNT(*) n FROM kendaraan",
            "transaksi_aktif": "SELECT COUNT(*) n FROM transaksi_servis WHERE status IN ('Baru','Diproses','Selesai')",
            "spk_aktif": "SELECT COUNT(*) n FROM spk WHERE status NOT IN ('Selesai','Dibatalkan')",
            "stok_minimum": "SELECT COUNT(*) n FROM barang WHERE stok<=stok_minimum",
            "omzet": "SELECT COALESCE(SUM(total),0) n FROM pembayaran WHERE status='Lunas' AND DATE_FORMAT(tanggal,'%Y-%m')=DATE_FORMAT(CURRENT_DATE(),'%Y-%m')",
        }
        return {key: self.db.fetch_one(sql)["n"] for key, sql in queries.items()}

    def stok_minimum(self):
        return self.db.fetch_all(
            "SELECT kode,nama,stok,stok_minimum,satuan FROM barang "
            "WHERE stok<=stok_minimum ORDER BY stok ASC,nama"
        )

    def omzet_bulanan(self):
        return self.db.fetch_all(
            "SELECT DATE_FORMAT(tanggal,'%Y-%m') AS bulan,COUNT(*) AS jumlah_pembayaran,SUM(total) AS omzet "
            "FROM pembayaran WHERE status='Lunas' GROUP BY DATE_FORMAT(tanggal,'%Y-%m') "
            "ORDER BY bulan DESC LIMIT 12"
        )

    # Satu baris per transaksi. Detail layanan dan spare part digabungkan agar
    # ekspor tidak menggandakan nilai transaksi akibat JOIN beberapa detail.
    _TRANSAKSI_SELECT = """
        SELECT
            t.id,
            t.no_transaksi,
            t.tanggal_masuk,
            p.nama AS pelanggan,
            p.no_hp,
            k.no_polisi,
            CONCAT_WS(' ', k.merek, k.tipe) AS kendaraan,
            k.jenis AS jenis_kendaraan,
            COALESCE(NULLIF(ms.mekanik_terlibat, ''), m.nama) AS mekanik,
            t.keluhan,
            t.status AS status_transaksi,
            t.biaya_dasar,
            COALESCE(ds.total_layanan, 0) AS total_layanan,
            COALESCE(ds.detail_layanan, '-') AS detail_layanan,
            COALESCE(sp.total_sparepart, 0) AS total_sparepart,
            COALESCE(sp.detail_sparepart, '-') AS detail_sparepart,
            COALESCE(pb.total_jasa, t.biaya_dasar + COALESCE(ds.total_layanan, 0)) AS total_jasa,
            COALESCE(pb.diskon, 0) AS diskon,
            COALESCE(
                pb.total,
                t.biaya_dasar + COALESCE(ds.total_layanan, 0)
                    + COALESCE(sp.total_sparepart, 0) - COALESCE(pb.diskon, 0)
            ) AS total_biaya,
            COALESCE(pb.metode, '-') AS metode_pembayaran,
            COALESCE(pb.uang_diterima, 0) AS uang_diterima,
            COALESCE(pb.kembalian, 0) AS kembalian,
            COALESCE(pb.status, 'Belum Bayar') AS status_pembayaran,
            pb.no_pembayaran,
            pb.tanggal AS tanggal_pembayaran,
            CASE WHEN pb.status = 'Lunas' THEN pb.total ELSE 0 END AS omzet
        FROM transaksi_servis t
        JOIN kendaraan k ON k.id = t.kendaraan_id
        JOIN pelanggan p ON p.id = k.pelanggan_id
        JOIN mekanik m ON m.id = t.mekanik_id
        LEFT JOIN pembayaran pb ON pb.transaksi_id = t.id
        LEFT JOIN (
            SELECT
                d.transaksi_id,
                SUM(d.subtotal) AS total_layanan,
                GROUP_CONCAT(
                    CONCAT(l.nama, ' x', d.jumlah, ' @ Rp ', FORMAT(d.harga_jasa, 0))
                    ORDER BY l.nama SEPARATOR '\\n'
                ) AS detail_layanan
            FROM detail_transaksi_servis d
            JOIN layanan l ON l.id = d.layanan_id
            GROUP BY d.transaksi_id
        ) ds ON ds.transaksi_id = t.id
        LEFT JOIN (
            SELECT
                s.transaksi_id,
                SUM(dsk.jumlah * ps.harga_jual) AS total_sparepart,
                GROUP_CONCAT(
                    CONCAT(b.nama, ' x', dsk.jumlah, ' @ Rp ', FORMAT(ps.harga_jual, 0))
                    ORDER BY b.nama SEPARATOR '\\n'
                ) AS detail_sparepart
            FROM spk s
            JOIN stok_keluar sk ON sk.spk_id = s.id AND sk.jenis = 'Servis'
            JOIN detail_stok_keluar dsk ON dsk.stok_keluar_id = sk.id
            JOIN barang b ON b.id = dsk.barang_id
            JOIN penggunaan_sparepart ps ON ps.detail_stok_keluar_id = dsk.id
            WHERE s.status = 'Selesai'
            GROUP BY s.transaksi_id
        ) sp ON sp.transaksi_id = t.id
        LEFT JOIN (
            SELECT
                s.transaksi_id,
                GROUP_CONCAT(DISTINCT mk.nama ORDER BY mk.nama SEPARATOR ', ') AS mekanik_terlibat
            FROM spk s
            JOIN mekanik mk ON mk.id = s.mekanik_id
            WHERE s.status <> 'Dibatalkan'
            GROUP BY s.transaksi_id
        ) ms ON ms.transaksi_id = t.id
    """

    @staticmethod
    def _validasi_tanggal(value, label):
        if value in (None, ""):
            return None
        try:
            return date.fromisoformat(str(value).strip()).isoformat()
        except ValueError as exc:
            raise ValueError(f"{label} harus menggunakan format YYYY-MM-DD.") from exc

    @classmethod
    def _filter_periode(cls, tanggal_mulai=None, tanggal_akhir=None, kolom="t.tanggal_masuk"):
        mulai = cls._validasi_tanggal(tanggal_mulai, "Tanggal mulai")
        akhir = cls._validasi_tanggal(tanggal_akhir, "Tanggal akhir")
        if mulai and akhir and mulai > akhir:
            raise ValueError("Tanggal mulai tidak boleh melewati tanggal akhir.")

        conditions = []
        params = []
        if mulai:
            conditions.append(f"{kolom} >= %s")
            params.append(mulai)
        if akhir:
            # Batas eksklusif mencakup seluruh jam pada tanggal akhir.
            conditions.append(f"{kolom} < DATE_ADD(%s, INTERVAL 1 DAY)")
            params.append(akhir)
        if not conditions:
            return "", ()
        return " WHERE " + " AND ".join(conditions), tuple(params)

    def laporan_transaksi(self, tanggal_mulai=None, tanggal_akhir=None):
        where_sql, params = self._filter_periode(tanggal_mulai, tanggal_akhir)
        return self.db.fetch_all(
            self._TRANSAKSI_SELECT + where_sql + " ORDER BY t.tanggal_masuk DESC, t.id DESC",
            params,
        )

    def riwayat_servis(self, tanggal_mulai=None, tanggal_akhir=None):
        """Ringkasan riwayat per transaksi untuk tampilan Admin/Petugas."""
        rows = self.laporan_transaksi(tanggal_mulai, tanggal_akhir)
        fields = (
            "id", "no_transaksi", "tanggal_masuk", "pelanggan", "no_polisi",
            "kendaraan", "mekanik", "keluhan", "status_transaksi",
            "total_biaya", "status_pembayaran",
        )
        return [{field: row.get(field) for field in fields} for row in rows]

    def detail_riwayat_servis(self, transaksi_id):
        """Mengembalikan header, rincian jasa, dan spare part untuk satu transaksi."""
        rows = self.db.fetch_all(
            self._TRANSAKSI_SELECT + " WHERE t.id = %s",
            (transaksi_id,),
        )
        if not rows:
            raise ValueError("Riwayat servis tidak ditemukan.")
        header = rows[0]
        layanan = self.db.fetch_all(
            "SELECT l.nama,d.jumlah,d.harga_jasa,d.subtotal "
            "FROM detail_transaksi_servis d JOIN layanan l ON l.id=d.layanan_id "
            "WHERE d.transaksi_id=%s ORDER BY l.nama",
            (transaksi_id,),
        )
        sparepart = self.db.fetch_all(
            "SELECT b.nama,dsk.jumlah,ps.harga_jual,"
            "(dsk.jumlah * ps.harga_jual) AS subtotal,sk.no_keluar,sk.tanggal "
            "FROM spk s "
            "JOIN stok_keluar sk ON sk.spk_id=s.id AND sk.jenis='Servis' "
            "JOIN detail_stok_keluar dsk ON dsk.stok_keluar_id=sk.id "
            "JOIN barang b ON b.id=dsk.barang_id "
            "JOIN penggunaan_sparepart ps ON ps.detail_stok_keluar_id=dsk.id "
            "WHERE s.transaksi_id=%s AND s.status='Selesai' "
            "ORDER BY sk.tanggal,b.nama",
            (transaksi_id,),
        )
        return header, layanan, sparepart
