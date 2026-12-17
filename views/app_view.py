
"""Antarmuka BenerIn. Komentar singkat menjelaskan tugas setiap bagian."""
from datetime import date, datetime
from pathlib import Path
from decimal import Decimal
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog

from config.database import DatabaseError
from services import (AuthService, MasterDataService, TransactionService,
                      InventoryService, PaymentService, ReportService)
from .dialogs import FormDialog, ChoiceDialog
from utils.exporter import export_excel, export_pdf, export_laporan_transaksi_pdf

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# Palet terang bergaya dashboard web untuk seluruh komponen aplikasi.
APP_BG = "#F3F6FA"
SIDEBAR_BG = "#142B4A"
ACCENT = "#2563EB"
TABLE_BG = "#FFFFFF"
TABLE_ALT = "#F7F9FC"
TABLE_HEADER = "#EAF0F6"
TABLE_TEXT = "#263445"


class BengkelApp(ctk.CTk):
    """Jendela utama yang menghubungkan layar, service, dan database."""
    def __init__(self, db):
        """Menyiapkan koneksi, layanan aplikasi, ukuran jendela, dan gaya tabel."""
        super().__init__()
        self.db = db
        self.auth = AuthService(db)
        self.master_data = MasterDataService(db)
        self.transactions = TransactionService(db)
        self.inventory = InventoryService(db)
        self.payments = PaymentService(db)
        self.reports = ReportService(db)
        self.user = None
        self.title("BenerIn | Sistem Manajemen Bengkel")
        self.geometry("1240x780")
        self.minsize(1050, 650)
        self.configure(fg_color=APP_BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Treeview", background=TABLE_BG, fieldbackground=TABLE_BG,
            foreground=TABLE_TEXT, rowheight=36, borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading", background=TABLE_HEADER, foreground=TABLE_TEXT,
            relief="flat", borderwidth=0, font=("Segoe UI", 10, "bold"), padding=(10, 10)
        )
        style.map(
            "Treeview", background=[("selected", "#DCEBFF")],
            foreground=[("selected", "#174EA6")]
        )
        style.map("Treeview.Heading", background=[("active", "#DCE5EF")])
        style.configure("Vertical.TScrollbar", background="#DCE5EF", troughcolor=TABLE_BG, borderwidth=0, arrowsize=13)
        style.configure("Horizontal.TScrollbar", background="#DCE5EF", troughcolor=TABLE_BG, borderwidth=0, arrowsize=13)
        self._login_view()

    # ---------- Login dan akun awal ----------
    def _clear(self):
        """Menghapus tampilan yang sedang aktif sebelum layar baru dibuat."""
        for child in self.winfo_children():
            child.destroy()

    def _login_view(self):
        """Menampilkan formulir login atau formulir pembuatan Admin pertama."""
        self._clear()
        wrap = ctk.CTkFrame(self, corner_radius=20, fg_color="#FFFFFF", border_width=1, border_color="#E2E8F0")
        wrap.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.42, relheight=0.62)
        ctk.CTkLabel(wrap, text="BenerIn", font=ctk.CTkFont(size=34, weight="bold"), text_color="#142B4A").pack(pady=(36, 4))
        ctk.CTkLabel(wrap, text="Sistem Manajemen Bengkel", text_color="#68778A").pack(pady=(0, 25))

        if self.auth.perlu_setup_admin():
            ctk.CTkLabel(wrap, text="Buat akun Admin pertama", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
            nama = ctk.CTkEntry(wrap, placeholder_text="Nama lengkap", height=42)
            nama.pack(fill="x", padx=42, pady=7)
            username = ctk.CTkEntry(wrap, placeholder_text="Username", height=42)
            username.pack(fill="x", padx=42, pady=7)
            password = ctk.CTkEntry(wrap, placeholder_text="Password (minimal 8 karakter)", show="•", height=42)
            password.pack(fill="x", padx=42, pady=7)
            confirm = ctk.CTkEntry(wrap, placeholder_text="Ulangi password", show="•", height=42)
            confirm.pack(fill="x", padx=42, pady=7)

            def create():
                if password.get() != confirm.get():
                    messagebox.showwarning("Validasi", "Konfirmasi password tidak sama.", parent=self)
                    return
                try:
                    self.auth.buat_admin_pertama(username.get(), nama.get(), password.get())
                    messagebox.showinfo("Berhasil", "Akun Admin dibuat. Silakan login.", parent=self)
                    self._login_view()
                except Exception as exc:
                    messagebox.showerror("Gagal", str(exc), parent=self)

            ctk.CTkButton(wrap, text="Buat Admin", height=42, command=create).pack(fill="x", padx=42, pady=18)

        else:
            username = ctk.CTkEntry(wrap, placeholder_text="Username", height=42)
            username.pack(fill="x", padx=42, pady=9)
            password = ctk.CTkEntry(wrap, placeholder_text="Password", show="•", height=42)
            password.pack(fill="x", padx=42, pady=9)

            def do_login(_event=None):
                try:
                    user = self.auth.login(username.get(), password.get())
                    if not user:
                        messagebox.showerror("Login gagal", "Username/password salah atau akun nonaktif.", parent=self)
                        return
                    self.user = user
                    self._main_view()
                except Exception as exc:
                    messagebox.showerror("Login gagal", str(exc), parent=self)

            ctk.CTkButton(wrap, text="Masuk", height=42, command=do_login).pack(fill="x", padx=42, pady=18)
            password.bind("<Return>", do_login)

    # ---------- Kerangka dan navigasi ----------
    def _main_view(self):
        """Membangun kerangka dashboard: sidebar, header, navigasi, dan area konten."""
        self._clear()
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=248, corner_radius=0, fg_color=SIDEBAR_BG)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(self.sidebar, text="BenerIn", font=ctk.CTkFont(size=28, weight="bold"), text_color="#FFFFFF").pack(anchor="w", padx=24, pady=(18, 1))
        ctk.CTkLabel(self.sidebar, text="BENGKEL DIGITAL", font=ctk.CTkFont(size=10, weight="bold"), text_color="#9CB3D0").pack(anchor="w", padx=26, pady=(0, 14))
        profile = ctk.CTkFrame(self.sidebar, fg_color="#1D3B60", corner_radius=12)
        profile.pack(fill="x", padx=14, pady=(0, 12))
        ctk.CTkLabel(profile, text=self.user.nama, font=ctk.CTkFont(size=13, weight="bold"), text_color="#FFFFFF", anchor="w").pack(fill="x", padx=13, pady=(7, 1))
        ctk.CTkLabel(
            profile,
            text=self.user.__class__.__name__.replace("User", ""),
            text_color="#B8C8DB", anchor="w"
        ).pack(fill="x", padx=13, pady=(0, 7))

        self.topbar = ctk.CTkFrame(self, height=72, corner_radius=0, fg_color="#FFFFFF", border_width=1, border_color="#E7ECF2")
        self.topbar.grid(row=0, column=1, sticky="ew")
        self.topbar.grid_propagate(False)
        ctk.CTkLabel(self.topbar, text="Sistem Manajemen Bengkel", font=ctk.CTkFont(size=14, weight="bold"), text_color="#334155").pack(side="left", padx=25)
        ctk.CTkLabel(self.topbar, text=f"{self.user.nama}  ·  {self.user.__class__.__name__.replace('User', '')}", text_color="#64748B").pack(side="right", padx=25)

        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color=APP_BG)
        self.content.grid(row=1, column=1, sticky="nsew", padx=26, pady=(22, 24))

        ctk.CTkLabel(self.sidebar, text="MENU", font=ctk.CTkFont(size=10, weight="bold"), text_color="#8FA6C0").pack(anchor="w", padx=24, pady=(0, 4))
        nav_area = ctk.CTkScrollableFrame(
            self.sidebar, fg_color="transparent", corner_radius=0,
            scrollbar_button_color="#355172", scrollbar_button_hover_color="#496B91"
        )
        nav_area.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.nav_buttons = {}
        for page in self.user.get_menu():
            b = ctk.CTkButton(
                nav_area,
                text=page,
                anchor="w",
                height=34,
                corner_radius=9,
                fg_color="transparent",
                text_color="#DCE7F4",
                hover_color="#1D3B60",
                command=lambda p=page: self.show_page(p)
            )
            b.pack(fill="x", padx=4, pady=2)
            self.nav_buttons[page] = b

        ctk.CTkButton(
            self.sidebar,
            text="Keluar",
            fg_color="#9b3030",
            hover_color="#762424",
            command=self._logout
        ).pack(side="bottom", fill="x", padx=14, pady=(0, 14))

        self.show_page("Dashboard")

    def _logout(self):
        """Mengakhiri sesi pengguna dan kembali ke layar login."""
        self.user = None
        self._login_view()

    def show_page(self, page):
        """Memilih halaman berdasarkan menu dan menandai menu yang aktif."""
        for child in self.content.winfo_children():
            child.destroy()

        for name, button in self.nav_buttons.items():
            button.configure(
                fg_color="#2563EB" if name == page else "transparent",
                text_color="#FFFFFF" if name == page else "#DCE7F4"
            )

        if page == "Dashboard":
            self._dashboard()
        elif page in ("Pelanggan", "Kendaraan", "Mekanik", "Layanan", "Kategori Barang", "Barang", "Supplier"):
            self._master_page(page)
        elif page == "Transaksi Servis":
            self._transactions_page()
        elif page == "Riwayat Servis":
            self._service_history_page()
        elif page == "SPK":
            self._spk_page()
        elif page == "Stok Masuk":
            self._stock_in_page()
        elif page == "Stok Keluar":
            self._stock_out_page()
        elif page == "Pembayaran":
            self._payments_page()
        elif page == "Laporan":
            self._reports_page()
        elif page == "Pengguna":
            self._users_page()

    def _page_header(self, title, subtitle=""):
        """Menampilkan judul dan keterangan singkat untuk halaman aktif."""
        ctk.CTkLabel(
            self.content,
            text=title,
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color="#172B45"
        ).pack(anchor="w", pady=(0, 4))

        if subtitle:
            ctk.CTkLabel(self.content, text=subtitle, text_color="#718096").pack(pady=(0, 17), anchor="w")
        else:
            ctk.CTkFrame(self.content, height=12, fg_color="transparent").pack()

    def _tree(self, parent, columns, rows, headings=None, height=18):
        """Membuat tabel data beserta judul kolom dan scrollbar."""
        frame = ctk.CTkFrame(parent, fg_color="#FFFFFF", corner_radius=12, border_width=1, border_color="#E2E8F0")
        frame.pack(fill="both", expand=True, pady=8)

        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        ybar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)

        tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        tree.tag_configure("odd", background=TABLE_ALT)
        tree.tag_configure("even", background=TABLE_BG)

        for col in columns:
            tree.heading(col, text=(headings or {}).get(col, col.replace("_", " ").title()))
            tree.column(col, width=135, minwidth=80, anchor="w")

        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")

        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        for index, row in enumerate(rows):
            values = [row.get(c, "") if isinstance(row, dict) else row[i] for i, c in enumerate(columns)]
            tree.insert("", "end", values=values, tags=("even" if index % 2 == 0 else "odd",))

        return tree

    def _selected_id(self, tree):
        """Mengambil ID dari baris tabel yang dipilih."""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Pilih data", "Pilih salah satu baris terlebih dahulu.", parent=self)
            return None
        return int(tree.item(selected[0], "values")[0])

    def _run(self, callback, success=None, refresh=None):
        """Menjalankan aksi dan menampilkan pesan berhasil atau gagal."""
        try:
            result = callback()
            if success:
                messagebox.showinfo(
                    "Berhasil",
                    success(result) if callable(success) else success,
                    parent=self
                )
            if refresh:
                refresh()
            return result
        except Exception as exc:
            messagebox.showerror("Operasi gagal", str(exc), parent=self)
            return None

    # ---------- Dashboard ----------
    def _dashboard(self):
        """Menampilkan kartu ringkasan dan informasi stok minimum."""
        self._page_header("Dashboard", "Ringkasan kondisi operasional bengkel")

        try:
            data = self.reports.dashboard()
        except Exception as exc:
            ctk.CTkLabel(
                self.content,
                text=f"Dashboard belum dapat dimuat: {exc}",
                text_color="#d97706"
            ).pack(anchor="w")
            return

        cards = ctk.CTkFrame(self.content, fg_color="transparent")
        cards.pack(fill="x", pady=10)
        cards.grid_columnconfigure((0, 1, 2), weight=1)

        labels = [
            ("Pelanggan", data["pelanggan"]),
            ("Kendaraan", data["kendaraan"]),
            ("Transaksi Aktif", data["transaksi_aktif"]),
            ("SPK Aktif", data["spk_aktif"]),
            ("Stok Menipis", data["stok_minimum"]),
            ("Omzet Bulan Ini", f"Rp {Decimal(str(data['omzet'])):,.0f}")
        ]

        for i, (label, value) in enumerate(labels):
            card = ctk.CTkFrame(cards, corner_radius=14, fg_color="#FFFFFF", border_width=1, border_color="#E5EAF0")
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)
            marker = ctk.CTkFrame(card, width=4, height=44, corner_radius=4, fg_color=ACCENT)
            marker.pack(side="left", padx=(13, 10), pady=13)
            details = ctk.CTkFrame(card, fg_color="transparent")
            details.pack(side="left", fill="both", expand=True, pady=12)
            ctk.CTkLabel(details, text=label, text_color="#718096", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 3))
            ctk.CTkLabel(
                details,
                text=str(value),
                font=ctk.CTkFont(size=24, weight="bold"), text_color="#172B45"
            ).pack(anchor="w")

        ctk.CTkLabel(
            self.content,
            text="Stok mencapai batas minimum",
            font=ctk.CTkFont(size=17, weight="bold")
        ).pack(anchor="w", pady=(20, 5))

        tree = self._tree(
            self.content,
            ("kode", "nama", "stok", "stok_minimum", "satuan"),
            self.reports.stok_minimum(),
            height=8
        )

        if not tree.get_children():
            ctk.CTkLabel(
                self.content,
                text="Tidak ada barang yang berada di bawah batas minimum.",
                text_color="gray"
            ).pack(anchor="w")

    # ---------- Data master ----------
    def _lookup_options(self, table):
        """Mengubah data referensi database menjadi pilihan pada formulir."""
        rows = self.master_data.lookup(table)

        if table == "kendaraan":
            return [
                (f"{r['no_polisi']} | {r['merek']} {r['tipe']}", r["id"])
                for r in rows
            ]

        if table == "layanan":
            return [
                (f"{r['nama']} | Rp {float(r['harga_jasa']):,.0f}", r["id"])
                for r in rows
            ]

        return [(f"{r['id']} | {r['nama']}", r["id"]) for r in rows]

    def _field_specs(self, page):
        """Menentukan kolom dan jenis input untuk setiap formulir data master."""
        today = date.today().isoformat()

        if page == "Pelanggan":
            return "pelanggan", [
                {"name": "nama", "label": "Nama pelanggan", "required": True},
                {"name": "no_hp", "label": "Nomor HP", "required": True},
                {"name": "alamat", "label": "Alamat", "required": True},
                {"name": "email", "label": "Email", "nullable": True},
                {"name": "tanggal_daftar", "label": "Tanggal daftar (YYYY-MM-DD)", "default": today, "required": True}
            ]

        if page == "Kendaraan":
            return "kendaraan", [
                {"name": "pelanggan_id", "label": "Pelanggan", "type": "lookup", "options": self._lookup_options("pelanggan"), "required": True},
                {"name": "no_polisi", "label": "Nomor polisi", "required": True},
                {"name": "merek", "label": "Merek", "required": True},
                {"name": "tipe", "label": "Tipe/model", "required": True},
                {"name": "jenis", "label": "Jenis", "type": "choice", "options": [("Motor", "Motor"), ("Mobil", "Mobil")]},
                {"name": "tahun", "label": "Tahun", "type": "int", "required": True},
                {"name": "warna", "label": "Warna", "nullable": True}
            ]

        if page == "Mekanik":
            return "mekanik", [
                {"name": "user_id", "label": "ID akun pengguna (opsional)", "type": "int", "nullable": True},
                {"name": "nama", "label": "Nama mekanik", "required": True},
                {"name": "no_hp", "label": "Nomor HP", "required": True},
                {"name": "alamat", "label": "Alamat", "nullable": True},
                {"name": "keahlian", "label": "Keahlian", "nullable": True},
                {"name": "status", "label": "Status", "type": "choice", "options": [("Aktif", "Aktif"), ("Nonaktif", "Nonaktif")]}
            ]

        if page == "Layanan":
            return "layanan", [
                {"name": "nama", "label": "Nama layanan", "required": True},
                {"name": "deskripsi", "label": "Deskripsi", "type": "multiline", "nullable": True},
                {"name": "jenis_kendaraan", "label": "Jenis kendaraan", "type": "choice", "options": [("Semua", "Semua"), ("Motor", "Motor"), ("Mobil", "Mobil")]},
                {"name": "harga_jasa", "label": "Harga jasa", "type": "decimal", "required": True},
                {"name": "estimasi_menit", "label": "Estimasi (menit)", "type": "int", "required": True},
                {"name": "aktif", "label": "Aktif", "type": "bool", "default": 1}
            ]

        if page == "Supplier":
            return "supplier", [
                {"name": "nama", "label": "Nama supplier", "required": True},
                {"name": "nama_kontak", "label": "Nama kontak", "nullable": True},
                {"name": "no_hp", "label": "Nomor HP", "required": True},
                {"name": "email", "label": "Email", "nullable": True},
                {"name": "alamat", "label": "Alamat", "nullable": True}
            ]

        if page == "Kategori Barang":
            return "kategori_barang", [
                {"name": "nama", "label": "Nama kategori", "required": True}
            ]

        if page == "Barang":
            return "barang", [
                {"name": "kode", "label": "Kode barang", "required": True},
                {"name": "nama", "label": "Nama barang", "required": True},
                {"name": "kategori_id", "label": "Kategori", "type": "lookup", "options": self._lookup_options("kategori_barang"), "required": True},
                {"name": "merek", "label": "Merek", "nullable": True},
                {"name": "satuan", "label": "Satuan", "default": "pcs", "required": True},
                {"name": "harga_beli", "label": "Harga beli", "type": "decimal", "required": True},
                {"name": "harga_jual", "label": "Harga jual", "type": "decimal", "required": True},
                {"name": "stok_minimum", "label": "Stok minimum", "type": "int", "default": 0},
                {"name": "lokasi", "label": "Lokasi penyimpanan", "nullable": True}
            ]

        return "kategori_barang", [
            {"name": "nama", "label": "Nama kategori", "required": True}
        ]

    def _master_page(self, page):
        """Menampilkan tabel dan tombol pengelolaan data master."""
        table, fields = self._field_specs(page)
        self._page_header(page, "Kelola data master bengkel")

        cols = {
            "pelanggan": ("id", "nama", "no_hp", "alamat", "email", "tanggal_daftar"),
            "kendaraan": ("id", "pelanggan_id", "no_polisi", "merek", "tipe", "jenis", "tahun", "warna"),
            "mekanik": ("id", "nama", "no_hp", "keahlian", "status", "user_id"),
            "layanan": ("id", "nama", "jenis_kendaraan", "harga_jasa", "estimasi_menit", "aktif"),
            "supplier": ("id", "nama", "nama_kontak", "no_hp", "email", "alamat"),
            "barang": ("id", "kode", "nama", "kategori_id", "satuan", "harga_beli", "harga_jual", "stok", "stok_minimum"),
            "kategori_barang": ("id", "nama")
        }[table]

        rows = self.master_data.daftar(table)
        tree = self._tree(self.content, cols, rows)

        actions = ctk.CTkFrame(self.content, fg_color="transparent")
        actions.pack(fill="x", pady=8)

        ctk.CTkButton(
            actions,
            text="Tambah",
            command=lambda: self._master_add(table, fields, page)
        ).pack(side="left", padx=(0, 7))

        ctk.CTkButton(
            actions,
            text="Ubah",
            fg_color="#a66a16",
            command=lambda: self._master_edit(tree, table, fields, page)
        ).pack(side="left", padx=7)

        ctk.CTkButton(
            actions,
            text="Hapus",
            fg_color="#9b3030",
            command=lambda: self._master_delete(tree, table, page)
        ).pack(side="left", padx=7)

        ctk.CTkButton(
            actions,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page(page)
        ).pack(side="right")

    def _master_add(self, table, fields, page):
        """Membuka formulir dan menyimpan data master baru."""
        dialog = FormDialog(self, f"Tambah {page}", fields)
        self.wait_window(dialog)

        if dialog.result is not None:
            self._run(
                lambda: self.master_data.simpan(table, dialog.result),
                "Data berhasil ditambahkan.",
                lambda: self.show_page(page)
            )

    def _master_edit(self, tree, table, fields, page):
        """Mengisi formulir dari baris terpilih lalu menyimpan perubahannya."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        row = self.db.fetch_one(f"SELECT * FROM {table} WHERE id=%s", (rid,))
        dialog = FormDialog(self, f"Ubah {page}", fields, row)
        self.wait_window(dialog)

        if dialog.result is not None:
            self._run(
                lambda: self.master_data.simpan(table, dialog.result, rid),
                "Data berhasil diperbarui.",
                lambda: self.show_page(page)
            )

    def _master_delete(self, tree, table, page):
        """Menghapus data master yang dipilih setelah konfirmasi."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        if messagebox.askyesno(
            "Konfirmasi",
            "Hapus data terpilih? Data yang sudah dipakai transaksi tidak dapat dihapus.",
            parent=self
        ):
            self._run(
                lambda: self.master_data.hapus(table, rid),
                "Data berhasil dihapus.",
                lambda: self.show_page(page)
            )

    # ---------- Transaksi servis ----------
    def _transactions_page(self):
        """Menampilkan daftar transaksi servis dan aksi terkait."""
        self._page_header("Transaksi Servis", "Penerimaan kendaraan dan pencatatan layanan")

        rows = self.transactions.daftar_transaksi()
        cols = (
            "id", "no_transaksi", "tanggal_masuk", "pelanggan",
            "no_polisi", "merek", "tipe", "mekanik", "status",
            "biaya_dikonfirmasi"
        )
        tree = self._tree(self.content, cols, rows)

        actions = ctk.CTkFrame(self.content, fg_color="transparent")
        actions.pack(fill="x", pady=8)

        ctk.CTkButton(
            actions,
            text="Buat Transaksi",
            command=self._new_transaction
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Buat SPK",
            command=lambda: self._create_spk_from(tree)
        ).pack(side="left", padx=6)

        if self.user.__class__.__name__ != "MekanikUser":
            ctk.CTkButton(
                actions,
                text="Konfirmasi Biaya",
                fg_color="#a66a16",
                command=lambda: self._confirm_cost(tree)
            ).pack(side="left", padx=6)

        ctk.CTkButton(
            actions,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page("Transaksi Servis")
        ).pack(side="right")

    def _new_transaction(self):
        """Mengumpulkan input servis lalu membuat transaksi baru."""
        kendaraan = self._lookup_options("kendaraan")
        mekanik_rows = self.db.fetch_all(
            "SELECT id,nama FROM mekanik WHERE status='Aktif' ORDER BY nama"
        )
        mechanics = [(f"{r['id']} | {r['nama']}", r["id"]) for r in mekanik_rows]

        if not kendaraan or not mechanics:
            messagebox.showwarning(
                "Data belum lengkap",
                "Tambahkan data kendaraan dan mekanik aktif terlebih dahulu.",
                parent=self
            )
            return

        dialog = FormDialog(self, "Transaksi Servis Baru", [
            {"name": "kendaraan_id", "label": "Kendaraan", "type": "lookup", "options": kendaraan, "required": True},
            {"name": "mekanik_id", "label": "Mekanik awal", "type": "lookup", "options": mechanics, "required": True},
            {"name": "keluhan", "label": "Keluhan pelanggan", "type": "multiline", "required": True},
        ], width=600)

        self.wait_window(dialog)
        if dialog.result is None:
            return

        all_services = self.db.fetch_all(
            "SELECT id,nama,jenis_kendaraan,harga_jasa,aktif "
            "FROM layanan WHERE aktif=1 ORDER BY nama"
        )

        if not all_services:
            messagebox.showwarning(
                "Layanan kosong",
                "Tambahkan layanan aktif terlebih dahulu.",
                parent=self
            )
            return

        choose = ctk.CTkToplevel(self)
        choose.title("Pilih Layanan Servis")
        choose.geometry("600x560")
        choose.transient(self)
        choose.grab_set()

        ctk.CTkLabel(
            choose,
            text="Centang layanan yang dikerjakan",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=12)

        panel = ctk.CTkScrollableFrame(choose)
        panel.pack(fill="both", expand=True, padx=16, pady=8)

        selections = {}
        for r in all_services:
            line = ctk.CTkFrame(panel)
            line.pack(fill="x", padx=3, pady=4)

            var = ctk.BooleanVar(value=False)
            selections[r["id"]] = (var, r)

            ctk.CTkCheckBox(
                line,
                text=f"{r['nama']} ({r['jenis_kendaraan']}) • Rp {float(r['harga_jasa']):,.0f}",
                variable=var
            ).pack(side="left", padx=8, pady=8)

        def save():
            chosen = [
                {"layanan_id": rid, "jumlah": 1}
                for rid, (var, _r) in selections.items()
                if var.get()
            ]

            self._run(
                lambda: self.transactions.buat_transaksi(
                    dialog.result["kendaraan_id"],
                    dialog.result["mekanik_id"],
                    self.user.id,
                    dialog.result["keluhan"],
                    chosen
                ),
                lambda result: f"Transaksi {result[1]} berhasil dibuat.",
                lambda: (choose.destroy(), self.show_page("Transaksi Servis"))
            )

            if choose.winfo_exists():
                choose.destroy()

        ctk.CTkButton(
            choose,
            text="Simpan Transaksi",
            command=save
        ).pack(fill="x", padx=18, pady=15)

    def _create_spk_from(self, tree):
        """Membuat SPK dari transaksi yang dipilih."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        row = self.db.fetch_one(
            "SELECT mekanik_id,status FROM transaksi_servis WHERE id=%s",
            (rid,)
        )
        if not row:
            return

        if self.user.__class__.__name__ == "MekanikUser":
            mech = self.db.fetch_one(
                "SELECT id FROM mekanik WHERE user_id=%s",
                (self.user.id,)
            )
            if not mech or mech["id"] != row["mekanik_id"]:
                messagebox.showerror(
                    "Akses ditolak",
                    "Transaksi ini bukan penugasan Anda.",
                    parent=self
                )
                return

            mechanic_id = row["mekanik_id"]

        else:
            mechanics = self.db.fetch_all(
                "SELECT id,nama FROM mekanik WHERE status='Aktif' ORDER BY nama"
            )
            options = [(f"{m['id']} | {m['nama']}", m["id"]) for m in mechanics]

            if not options:
                messagebox.showwarning("Data kosong", "Belum ada mekanik aktif.", parent=self)
                return

            dialog = FormDialog(
                self,
                "Tentukan Mekanik SPK",
                [
                    {
                        "name": "mekanik_id",
                        "label": "Mekanik penanggung jawab",
                        "type": "lookup",
                        "options": options,
                        "required": True
                    }
                ],
                {"mekanik_id": row["mekanik_id"]}
            )

            self.wait_window(dialog)
            if dialog.result is None:
                return

            mechanic_id = dialog.result["mekanik_id"]

        self._run(
            lambda: self.transactions.buat_spk(rid, mechanic_id),
            lambda result: f"SPK {result[1]} berhasil dibuat.",
            lambda: self.show_page("Transaksi Servis")
        )

    def _confirm_cost(self, tree):
        """Mengonfirmasi biaya transaksi sebelum pembayaran dilakukan."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        self._run(
            lambda: self.transactions.konfirmasi_biaya(rid),
            "Biaya transaksi berhasil dikonfirmasi.",
            lambda: self.show_page("Transaksi Servis")
        )

    # ---------- SPK ----------
    def _spk_page(self):
        """Menampilkan daftar SPK yang dapat diakses oleh peran pengguna."""
        self._page_header(
            "Surat Perintah Kerja (SPK)",
            "Penugasan mekanik, status pengerjaan, dan pemakaian spare part"
        )

        rows = self.transactions.daftar_spk(
            self.user if self.user.__class__.__name__ == "MekanikUser" else None
        )
        cols = ("id", "no_spk", "no_transaksi", "no_polisi", "pelanggan", "mekanik", "status", "tanggal")
        tree = self._tree(self.content, cols, rows)

        actions = ctk.CTkFrame(self.content, fg_color="transparent")
        actions.pack(fill="x", pady=8)

        ctk.CTkButton(
            actions,
            text="Ubah Status / Hasil",
            command=lambda: self._update_spk(tree)
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Gunakan Spare Part",
            fg_color="#a66a16",
            command=lambda: self._use_part(tree)
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            actions,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page("SPK")
        ).pack(side="right")

    def _update_spk(self, tree):
        """Memperbarui status dan catatan pengerjaan pada SPK."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        current = self.db.fetch_one(
            "SELECT status,catatan,hasil_pekerjaan FROM spk WHERE id=%s",
            (rid,)
        )
        if not current:
            return

        status_options = [
            (s, s)
            for s in (
                "Menunggu",
                "Diterima Mekanik",
                "Sedang Dikerjakan",
                "Menunggu Spare Part",
                "Selesai",
                "Dibatalkan"
            )
        ]

        dialog = FormDialog(
            self,
            "Perbarui SPK",
            [
                {"name": "status", "label": "Status SPK", "type": "choice", "options": status_options, "required": True},
                {"name": "catatan", "label": "Catatan", "type": "multiline", "nullable": True},
                {"name": "hasil_pekerjaan", "label": "Hasil pekerjaan", "type": "multiline", "nullable": True},
            ],
            current
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            self._run(
                lambda: self.transactions.ubah_status_spk(
                    rid,
                    dialog.result["status"],
                    dialog.result["catatan"],
                    dialog.result["hasil_pekerjaan"]
                ),
                "SPK berhasil diperbarui.",
                lambda: self.show_page("SPK")
            )

    def _use_part(self, tree):
        """Mencatat pemakaian spare part untuk SPK yang dipilih."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        goods = self.master_data.lookup("kategori_barang")
        items = self.db.fetch_all(
            "SELECT id,kode,nama,stok,satuan FROM barang ORDER BY nama"
        )
        opts = [
            (f"{r['kode']} | {r['nama']} (stok {r['stok']} {r['satuan']})", r["id"])
            for r in items
        ]

        if not opts:
            messagebox.showwarning("Barang kosong", "Belum ada data barang.", parent=self)
            return

        dialog = FormDialog(
            self,
            "Pemakaian Spare Part",
            [
                {"name": "barang_id", "label": "Barang", "type": "lookup", "options": opts, "required": True},
                {"name": "jumlah", "label": "Jumlah", "type": "int", "default": 1, "required": True},
            ]
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            self._run(
                lambda: self.inventory.gunakan_sparepart(
                    self.user.id,
                    rid,
                    dialog.result["barang_id"],
                    dialog.result["jumlah"]
                ),
                lambda no: f"Pemakaian spare part tercatat. Nomor mutasi: {no}",
                lambda: self.show_page("SPK")
            )

    # ---------- Persediaan ----------
    def _stock_in_page(self):
        """Menampilkan riwayat stok masuk."""
        self._page_header("Stok Masuk", "Penambahan stok selalu dicatat sebagai mutasi")
        rows = self.inventory.riwayat()

        tree = self._tree(
            self.content,
            ("jenis", "nomor", "tanggal", "kode", "nama", "jumlah", "keterangan"),
            rows
        )

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.pack(fill="x")

        ctk.CTkButton(
            bar,
            text="Catat Stok Masuk",
            command=self._new_stock_in
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page("Stok Masuk")
        ).pack(side="right")

    def _new_stock_in(self):
        """Mencatat barang dan jumlah stok yang diterima."""
        goods = self.db.fetch_all("SELECT id,kode,nama FROM barang ORDER BY nama")
        suppliers = self.db.fetch_all("SELECT id,nama FROM supplier ORDER BY nama")

        if not goods:
            messagebox.showwarning("Data kosong", "Tambahkan barang terlebih dahulu.", parent=self)
            return

        dialog = FormDialog(
            self,
            "Catat Stok Masuk",
            [
                {"name": "barang_id", "label": "Barang", "type": "lookup", "options": [(f"{g['kode']} | {g['nama']}", g["id"]) for g in goods]},
                {"name": "jumlah", "label": "Jumlah masuk", "type": "int", "required": True},
                {"name": "harga_beli", "label": "Harga beli per unit", "type": "decimal", "required": True},
                {"name": "supplier_id", "label": "Supplier (opsional)", "type": "lookup", "options": [("Tanpa supplier", None)] + [(f"{s['id']} | {s['nama']}", s["id"]) for s in suppliers]},
                {"name": "keterangan", "label": "Keterangan", "nullable": True},
            ]
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            d = dialog.result
            self._run(
                lambda: self.inventory.stok_masuk(
                    self.user.id,
                    d["barang_id"],
                    d["jumlah"],
                    d["harga_beli"],
                    d["supplier_id"],
                    d["keterangan"]
                ),
                lambda no: f"Stok masuk tercatat dengan nomor {no}.",
                lambda: self.show_page("Stok Masuk")
            )

    def _stock_out_page(self):
        """Menampilkan riwayat stok keluar."""
        self._page_header(
            "Stok Keluar Manual",
            "Mutasi keluar manual untuk barang di luar pekerjaan servis"
        )

        rows = self.inventory.riwayat()
        self._tree(
            self.content,
            ("jenis", "nomor", "tanggal", "kode", "nama", "jumlah", "keterangan"),
            [r for r in rows if r["jenis"] == "Keluar"]
        )

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.pack(fill="x")

        ctk.CTkButton(
            bar,
            text="Catat Stok Keluar Manual",
            fg_color="#a66a16",
            command=self._new_stock_out
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page("Stok Keluar")
        ).pack(side="right")

    def _new_stock_out(self):
        """Mencatat pengeluaran stok manual."""
        goods = self.db.fetch_all(
            "SELECT id,kode,nama,stok,satuan FROM barang ORDER BY nama"
        )

        if not goods:
            messagebox.showwarning("Data kosong", "Tambahkan barang terlebih dahulu.", parent=self)
            return

        dialog = FormDialog(
            self,
            "Catat Stok Keluar",
            [
                {"name": "barang_id", "label": "Barang", "type": "lookup", "options": [(f"{g['kode']} | {g['nama']} (stok {g['stok']} {g['satuan']})", g["id"]) for g in goods]},
                {"name": "jumlah", "label": "Jumlah keluar", "type": "int", "required": True},
                {"name": "keterangan", "label": "Alasan / keterangan", "required": True},
            ]
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            d = dialog.result
            self._run(
                lambda: self.inventory.stok_keluar_manual(
                    self.user.id,
                    d["barang_id"],
                    d["jumlah"],
                    d["keterangan"]
                ),
                lambda no: f"Stok keluar tercatat dengan nomor {no}.",
                lambda: self.show_page("Stok Keluar")
            )

    # ---------- Pembayaran ----------
    def _payments_page(self):
        """Menampilkan daftar pembayaran dan pilihan cetak nota."""
        self._page_header(
            "Pembayaran",
            "Pembayaran tersedia setelah SPK selesai dan biaya dikonfirmasi"
        )

        rows = self.payments.daftar_pembayaran()
        tree = self._tree(
            self.content,
            ("id", "no_pembayaran", "tanggal", "no_transaksi", "total_jasa",
             "total_sparepart", "diskon", "total", "metode", "kembalian", "status"),
            rows
        )

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.pack(fill="x", pady=8)

        ctk.CTkButton(
            bar,
            text="Proses Pembayaran",
            command=self._new_payment
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Cetak Nota PDF",
            fg_color="#a66a16",
            command=lambda: self._print_receipt(tree)
        ).pack(side="left", padx=7)

        ctk.CTkButton(
            bar,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page("Pembayaran")
        ).pack(side="right")

    def _print_receipt(self, tree):
        """Membuat dan menyimpan nota pembayaran dalam PDF."""
        payment_id = self._selected_id(tree)
        if payment_id is None:
            return

        try:
            header, jasa, spare = self.payments.detail_nota(payment_id)
            path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                initialfile=f"Nota_{header['no_pembayaran']}.pdf",
                filetypes=[("PDF", "*.pdf")]
            )

            if not path:
                return

            from utils.exporter import export_receipt_pdf
            export_receipt_pdf(path, header, jasa, spare)

            messagebox.showinfo(
                "Nota berhasil dibuat",
                f"Nota disimpan di:\n{path}",
                parent=self
            )

        except Exception as exc:
            messagebox.showerror("Gagal membuat nota", str(exc), parent=self)

    def _new_payment(self):
        """Memproses pembayaran untuk transaksi yang memenuhi syarat."""
        """Menampilkan rincian tagihan sebelum pengguna memproses pembayaran."""

        rows = self.db.fetch_all(
            "SELECT t.id, t.no_transaksi, t.biaya_dasar, p.nama AS pelanggan "
            "FROM transaksi_servis t "
            "JOIN kendaraan k ON k.id=t.kendaraan_id "
            "JOIN pelanggan p ON p.id=k.pelanggan_id "
            "WHERE t.status='Selesai' "
            "AND t.biaya_dikonfirmasi=1 "
            "AND NOT EXISTS ("
            "    SELECT 1 FROM pembayaran x WHERE x.transaksi_id=t.id"
            ") "
            "ORDER BY t.id"
        )

        if not rows:
            messagebox.showinfo(
                "Belum ada tagihan",
                "Tidak ada transaksi yang memenuhi syarat pembayaran.",
                parent=self
            )
            return

        options = []
        rincian_tagihan = []

        try:
            for row in rows:
                # Method ini menghasilkan total jasa termasuk biaya dasar,
                # serta total spare part berdasarkan penggunaan aktual.
                total_jasa, total_sparepart = self.payments.hitung_tagihan(row["id"])

                biaya_dasar = Decimal(str(row["biaya_dasar"] or 0))
                total_jasa = Decimal(str(total_jasa))
                total_sparepart = Decimal(str(total_sparepart))

                total_layanan = total_jasa - biaya_dasar
                subtotal = total_jasa + total_sparepart

                options.append((
                    f"{row['no_transaksi']} | {row['pelanggan']} | "
                    f"Tagihan Rp {subtotal:,.0f}",
                    row["id"]
                ))

                rincian_tagihan.append(
                    f"Transaksi: {row['no_transaksi']}\n"
                    f"Pelanggan: {row['pelanggan']}\n\n"
                    f"Biaya dasar: Rp {biaya_dasar:,.0f}\n"
                    f"Layanan servis: Rp {total_layanan:,.0f}\n"
                    f"Total jasa: Rp {total_jasa:,.0f}\n"
                    f"Spare part: Rp {total_sparepart:,.0f}\n"
                    f"{'-' * 32}\n"
                    f"TOTAL TAGIHAN: Rp {subtotal:,.0f}"
                )

        except Exception as exc:
            messagebox.showerror(
                "Gagal menghitung tagihan",
                str(exc),
                parent=self
            )
            return

        # Tampilkan rincian transaksi sebelum form pembayaran dibuka.
        messagebox.showinfo(
            "Rincian Tagihan",
            "\n\n".join(rincian_tagihan),
            parent=self
        )

        dialog = FormDialog(
            self,
            "Pembayaran Baru",
            [
                {
                    "name": "transaksi_id",
                    "label": "Transaksi (termasuk total tagihan)",
                    "type": "lookup",
                    "options": options,
                    "required": True
                },
                {
                    "name": "metode",
                    "label": "Metode pembayaran",
                    "type": "choice",
                    "options": [
                        ("Tunai", "Tunai"),
                        ("Transfer", "Transfer"),
                        ("QRIS", "QRIS")
                    ]
                },
                {
                    "name": "diskon",
                    "label": "Diskon (Rp)",
                    "type": "decimal",
                    "default": 0
                },
                {
                    "name": "uang_diterima",
                    "label": "Uang diterima (Rp)",
                    "type": "decimal",
                    "required": True
                }
            ]
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            d = dialog.result

            self._run(
                lambda: self.payments.buat_pembayaran(
                    d["transaksi_id"],
                    self.user.id,
                    d["metode"],
                    d["diskon"],
                    d["uang_diterima"]
                ),
                lambda r: (
                    f"Pembayaran {r[0]} berhasil. "
                    f"Total Rp {r[1]:,.0f}; kembalian Rp {r[2]:,.0f}."
                ),
                lambda: self.show_page("Pembayaran")
            )

    # ---------- Riwayat servis ----------
    @staticmethod
    def _format_rupiah(value):
        """Memformat angka menjadi tampilan mata uang Rupiah."""
        try:
            return f"Rp {Decimal(str(value or 0)):,.0f}"
        except Exception:
            return str(value or 0)

    @staticmethod
    def _parse_report_period(tanggal_mulai, tanggal_akhir):
        """Memvalidasi tanggal awal dan akhir untuk filter laporan."""
        mulai = tanggal_mulai.strip() or None
        akhir = tanggal_akhir.strip() or None
        try:
            if mulai:
                date.fromisoformat(mulai)
            if akhir:
                date.fromisoformat(akhir)
        except ValueError as exc:
            raise ValueError("Format tanggal harus YYYY-MM-DD, contoh 2026-12-16.") from exc
        if mulai and akhir and mulai > akhir:
            raise ValueError("Tanggal mulai tidak boleh melewati tanggal akhir.")
        return mulai, akhir

    def _service_history_page(self):
        """Menampilkan riwayat servis dengan filter periode."""
        self._page_header(
            "Riwayat Servis",
            "Cari transaksi servis berdasarkan periode dan lihat rincian jasa maupun spare part"
        )

        filters = ctk.CTkFrame(self.content, fg_color="transparent")
        filters.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(filters, text="Dari tanggal").pack(side="left", padx=(0, 6))
        start_entry = ctk.CTkEntry(filters, width=135, placeholder_text="YYYY-MM-DD")
        start_entry.pack(side="left", padx=(0, 12))
        ctk.CTkLabel(filters, text="Sampai tanggal").pack(side="left", padx=(0, 6))
        end_entry = ctk.CTkEntry(filters, width=135, placeholder_text="YYYY-MM-DD")
        end_entry.pack(side="left", padx=(0, 12))

        columns = (
            "id", "no_transaksi", "tanggal_masuk", "pelanggan", "no_polisi",
            "kendaraan", "mekanik", "keluhan", "status_transaksi",
            "total_biaya", "status_pembayaran",
        )
        headings = {
            "id": "ID", "no_transaksi": "No. Transaksi", "tanggal_masuk": "Tanggal",
            "pelanggan": "Pelanggan", "no_polisi": "No. Polisi", "kendaraan": "Kendaraan",
            "mekanik": "Mekanik", "keluhan": "Keluhan", "status_transaksi": "Status Servis",
            "total_biaya": "Total Biaya", "status_pembayaran": "Pembayaran",
        }

        try:
            initial_rows = self.reports.riwayat_servis()
        except Exception as exc:
            messagebox.showerror("Riwayat gagal dimuat", str(exc), parent=self)
            initial_rows = []

        display_rows = [dict(row, total_biaya=self._format_rupiah(row.get("total_biaya"))) for row in initial_rows]
        tree = self._tree(self.content, columns, display_rows, headings=headings, height=14)

        def load_rows():
            try:
                mulai, akhir = self._parse_report_period(start_entry.get(), end_entry.get())
                rows = self.reports.riwayat_servis(mulai, akhir)
                for item in tree.get_children():
                    tree.delete(item)
                for row in rows:
                    values = [row.get(col, "") for col in columns]
                    values[9] = self._format_rupiah(row.get("total_biaya"))
                    tree.insert("", "end", values=values)
            except Exception as exc:
                messagebox.showerror("Filter riwayat gagal", str(exc), parent=self)

        ctk.CTkButton(filters, text="Terapkan", command=load_rows).pack(side="left", padx=3)
        ctk.CTkButton(
            filters, text="Reset", fg_color="gray",
            command=lambda: (start_entry.delete(0, "end"), end_entry.delete(0, "end"), load_rows())
        ).pack(side="left", padx=3)

        actions = ctk.CTkFrame(self.content, fg_color="transparent")
        actions.pack(fill="x", pady=8)
        ctk.CTkButton(
            actions, text="Lihat Detail Servis", command=lambda: self._show_service_history_detail(tree)
        ).pack(side="left")
        ctk.CTkButton(
            actions, text="Muat ulang", fg_color="gray", command=load_rows
        ).pack(side="right")

    def _show_service_history_detail(self, tree):
        """Menampilkan rincian transaksi dan servis terpilih."""
        transaksi_id = self._selected_id(tree)
        if transaksi_id is None:
            return
        try:
            header, jasa_rows, spare_rows = self.reports.detail_riwayat_servis(transaksi_id)
        except Exception as exc:
            messagebox.showerror("Detail tidak dapat dibuka", str(exc), parent=self)
            return

        window = ctk.CTkToplevel(self)
        window.title(f"Detail Riwayat - {header['no_transaksi']}")
        window.geometry("1000x720")
        window.minsize(850, 600)
        window.transient(self)

        ctk.CTkLabel(
            window, text=f"Detail Servis {header['no_transaksi']}",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(anchor="w", padx=18, pady=(16, 8))

        info = ctk.CTkTextbox(window, height=145, wrap="word")
        info.pack(fill="x", padx=18, pady=6)
        info_text = (
            f"Tanggal masuk: {header['tanggal_masuk']}\n"
            f"Pelanggan: {header['pelanggan']} | No. HP: {header.get('no_hp') or '-'}\n"
            f"Kendaraan: {header['no_polisi']} - {header['kendaraan']} ({header['jenis_kendaraan']})\n"
            f"Mekanik: {header['mekanik']}\n"
            f"Keluhan: {header['keluhan']}\n"
            f"Status servis: {header['status_transaksi']} | Status pembayaran: {header['status_pembayaran']}\n"
            f"No. pembayaran: {header.get('no_pembayaran') or '-'} | Tanggal pembayaran: {header.get('tanggal_pembayaran') or '-'}"
        )
        info.insert("1.0", info_text)
        info.configure(state="disabled")

        ctk.CTkLabel(
            window, text="Rincian Jasa Servis", font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=18, pady=(8, 0))
        jasa_display = [
            {"nama": row["nama"], "jumlah": row["jumlah"],
             "harga_jasa": self._format_rupiah(row["harga_jasa"]),
             "subtotal": self._format_rupiah(row["subtotal"])}
            for row in jasa_rows
        ]
        self._tree(window, ("nama", "jumlah", "harga_jasa", "subtotal"), jasa_display,
                   headings={"nama": "Layanan", "jumlah": "Jumlah", "harga_jasa": "Harga", "subtotal": "Subtotal"}, height=4)

        ctk.CTkLabel(
            window, text="Rincian Spare Part", font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=18, pady=(6, 0))
        spare_display = [
            {"nama": row["nama"], "jumlah": row["jumlah"],
             "harga_jual": self._format_rupiah(row["harga_jual"]),
             "subtotal": self._format_rupiah(row["subtotal"]),
             "no_keluar": row["no_keluar"]}
            for row in spare_rows
        ]
        self._tree(window, ("nama", "jumlah", "harga_jual", "subtotal", "no_keluar"), spare_display,
                   headings={"nama": "Barang", "jumlah": "Jumlah", "harga_jual": "Harga", "subtotal": "Subtotal", "no_keluar": "No. Mutasi"}, height=4)

        totals = (
            f"Biaya dasar: {self._format_rupiah(header['biaya_dasar'])}    "
            f"Total layanan: {self._format_rupiah(header['total_layanan'])}    "
            f"Total spare part: {self._format_rupiah(header['total_sparepart'])}\n"
            f"Diskon: {self._format_rupiah(header['diskon'])}    "
            f"Total biaya: {self._format_rupiah(header['total_biaya'])}    "
            f"Metode: {header['metode_pembayaran']}\n"
            f"Uang diterima: {self._format_rupiah(header['uang_diterima'])}    "
            f"Kembalian: {self._format_rupiah(header['kembalian'])}    "
            f"Omzet: {self._format_rupiah(header['omzet'])}"
        )
        ctk.CTkLabel(window, text=totals, justify="left", anchor="w", wraplength=950).pack(
            fill="x", padx=18, pady=10
        )
        ctk.CTkButton(window, text="Tutup", command=window.destroy).pack(pady=(0, 14))

    # ---------- Pengguna ----------
    def _users_page(self):
        """Menampilkan daftar akun pengguna dan kontrol akun."""
        self._page_header(
            "Pengguna",
            "Kelola akun Admin, Petugas, dan Mekanik"
        )

        tree = self._tree(
            self.content,
            ("id", "username", "nama", "role", "aktif"),
            self.auth.daftar_user()
        )

        bar = ctk.CTkFrame(self.content, fg_color="transparent")
        bar.pack(fill="x", pady=8)

        ctk.CTkButton(
            bar,
            text="Tambah Pengguna",
            command=self._new_user
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Aktif/Nonaktif",
            fg_color="#a66a16",
            command=lambda: self._toggle_user(tree)
        ).pack(side="left", padx=7)

        ctk.CTkButton(
            bar,
            text="Reset Password",
            fg_color="gray",
            command=lambda: self._reset_password(tree)
        ).pack(side="left", padx=7)

        ctk.CTkButton(
            bar,
            text="Muat ulang",
            fg_color="gray",
            command=lambda: self.show_page("Pengguna")
        ).pack(side="right")

    def _new_user(self):
        """Membuat akun Admin, Petugas, atau Mekanik."""
        dialog = FormDialog(
            self,
            "Tambah Pengguna",
            [
                {"name": "username", "label": "Username", "required": True},
                {"name": "nama", "label": "Nama lengkap", "required": True},
                {"name": "password", "label": "Password (min. 8 karakter)", "type": "password", "required": True},
                {"name": "role", "label": "Role", "type": "choice", "options": [("Admin", "Admin"), ("Petugas", "Petugas"), ("Mekanik", "Mekanik")]}
            ]
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            d = dialog.result
            self._run(
                lambda: self.auth.tambah_user(
                    d["username"],
                    d["nama"],
                    d["password"],
                    d["role"]
                ),
                "Pengguna berhasil dibuat.",
                lambda: self.show_page("Pengguna")
            )

    def _toggle_user(self, tree):
        """Mengaktifkan atau menonaktifkan akun yang dipilih."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        row = self.db.fetch_one("SELECT aktif FROM users WHERE id=%s", (rid,))

        if rid == self.user.id and row["aktif"]:
            messagebox.showwarning(
                "Tidak dapat dilakukan",
                "Akun yang sedang digunakan tidak dapat dinonaktifkan.",
                parent=self
            )
            return

        self._run(
            lambda: self.auth.ubah_status(rid, not bool(row["aktif"])),
            "Status akun berhasil diubah.",
            lambda: self.show_page("Pengguna")
        )

    def _reset_password(self, tree):
        """Mengganti password untuk akun yang dipilih."""
        rid = self._selected_id(tree)
        if rid is None:
            return

        dialog = FormDialog(
            self,
            "Reset Password",
            [
                {"name": "password", "label": "Password baru (min. 8 karakter)", "type": "password", "required": True}
            ]
        )

        self.wait_window(dialog)

        if dialog.result is not None:
            self._run(
                lambda: self.auth.ubah_password(rid, dialog.result["password"]),
                "Password berhasil diubah.",
                lambda: self.show_page("Pengguna")
            )

    # ---------- Laporan dan ekspor ----------
    def _reports_page(self):
        """Menampilkan ringkasan laporan dan opsi ekspor."""
        self._page_header(
            "Laporan",
            "Ringkasan omzet dan ekspor laporan transaksi berdasarkan periode"
        )

        data = self.reports.omzet_bulanan()
        ctk.CTkLabel(
            self.content,
            text="Omzet Pembayaran Bulanan",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w")
        self._tree(
            self.content,
            ("bulan", "jumlah_pembayaran", "omzet"),
            data,
            height=8
        )

        omzet_actions = ctk.CTkFrame(self.content, fg_color="transparent")
        omzet_actions.pack(fill="x", pady=(0, 14))
        ctk.CTkButton(
            omzet_actions,
            text="Ekspor Omzet Excel",
            command=lambda: self._export(data, "Laporan_Omzet", "excel")
        ).pack(side="left", padx=(0, 7))
        ctk.CTkButton(
            omzet_actions,
            text="Ekspor Omzet PDF",
            fg_color="#a66a16",
            command=lambda: self._export(data, "Laporan_Omzet", "pdf")
        ).pack(side="left", padx=7)

        ctk.CTkLabel(
            self.content,
            text="Ekspor Laporan Transaksi Servis",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", pady=(4, 6))
        filters = ctk.CTkFrame(self.content, fg_color="transparent")
        filters.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(filters, text="Dari tanggal").pack(side="left", padx=(0, 6))
        start_entry = ctk.CTkEntry(filters, width=135, placeholder_text="YYYY-MM-DD")
        start_entry.pack(side="left", padx=(0, 12))
        ctk.CTkLabel(filters, text="Sampai tanggal").pack(side="left", padx=(0, 6))
        end_entry = ctk.CTkEntry(filters, width=135, placeholder_text="YYYY-MM-DD")
        end_entry.pack(side="left", padx=(0, 12))
        ctk.CTkLabel(
            self.content,
            text="Kosongkan tanggal untuk mengekspor seluruh transaksi. Format tanggal: YYYY-MM-DD.",
            text_color="gray"
        ).pack(anchor="w", pady=(0, 4))

        actions = ctk.CTkFrame(self.content, fg_color="transparent")
        actions.pack(fill="x", pady=8)
        ctk.CTkButton(
            actions,
            text="Laporan Transaksi Excel",
            command=lambda: self._export_transactions("excel", start_entry.get(), end_entry.get())
        ).pack(side="left", padx=(0, 7))
        ctk.CTkButton(
            actions,
            text="Laporan Transaksi PDF",
            fg_color="#a66a16",
            command=lambda: self._export_transactions("pdf", start_entry.get(), end_entry.get())
        ).pack(side="left", padx=7)

    def _save_export(self, data, title, kind):
        """Memilih lokasi dan menyimpan file hasil ekspor."""
        extension = "xlsx" if kind == "excel" else "pdf"
        export_dir = Path(__file__).resolve().parents[1] / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_title = "_".join(part for part in title.replace("-", "_").split("_") if part)
        path = export_dir / f"{safe_title}_{timestamp}.{extension}"
        try:
            if kind == "excel":
                export_excel(path, title.replace("_", " "), data)
            elif title == "Laporan_Transaksi_Servis":
                export_laporan_transaksi_pdf(path, title.replace("_", " "), data)
            else:
                export_pdf(path, title.replace("_", " "), data)
            messagebox.showinfo(
                "Ekspor berhasil",
                f"Laporan disimpan di:\n{path}",
                parent=self
            )
        except Exception as exc:
            messagebox.showerror("Ekspor gagal", str(exc), parent=self)

    def _export(self, data, title, kind):
        """Memilih format dan menjalankan proses ekspor."""
        self._save_export(data, title, kind)

    def _export_transactions(self, kind="excel", tanggal_mulai=None, tanggal_akhir=None):
        """Mengambil laporan transaksi dan mengekspornya ke Excel atau PDF."""
        try:
            mulai, akhir = self._parse_report_period(tanggal_mulai or "", tanggal_akhir or "")
            data = self.reports.laporan_transaksi(mulai, akhir)
            self._save_export(data, "Laporan_Transaksi_Servis", kind)
        except Exception as exc:
            messagebox.showerror("Ekspor gagal", str(exc), parent=self)
