"""Dialog input reusable berbasis CustomTkinter."""
import customtkinter as ctk
from decimal import Decimal, InvalidOperation
from tkinter import messagebox


class FormDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, fields, initial=None, width=520):
        super().__init__(parent)
        self.title(title)
        self.geometry(f"{width}x650")
        self.minsize(width, 360)
        self.transient(parent)
        self.grab_set()
        self.result = None
        self._fields = fields
        self._widgets = {}
        initial = initial or {}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        body = ctk.CTkScrollableFrame(self, label_text=title)
        body.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        body.grid_columnconfigure(0, weight=1)
        for i, field in enumerate(fields):
            label = field["label"]
            ctk.CTkLabel(body, text=label, anchor="w").grid(row=i*2, column=0, sticky="ew", padx=8, pady=(7, 2))
            kind = field.get("type", "text")
            value = initial.get(field["name"], field.get("default", ""))
            if kind in ("choice", "lookup"):
                options = field.get("options", [])
                displays = [x[0] for x in options]
                widget = ctk.CTkComboBox(body, values=displays, state="readonly")
                selected = ""
                for display, val in options:
                    if str(val) == str(value): selected = display
                if selected: widget.set(selected)
                elif displays: widget.set(displays[0])
            elif kind == "multiline":
                widget = ctk.CTkTextbox(body, height=90)
                if value: widget.insert("1.0", str(value))
            elif kind == "bool":
                widget = ctk.CTkComboBox(body, values=["Ya", "Tidak"], state="readonly")
                widget.set("Ya" if str(value).lower() in ("1", "true", "ya") else "Tidak")
            else:
                widget = ctk.CTkEntry(body, placeholder_text=field.get("placeholder", ""), show="•" if kind == "password" else "")
                if value not in (None, ""): widget.insert(0, str(value))
            widget.grid(row=i*2+1, column=0, sticky="ew", padx=8, pady=(0, 5))
            self._widgets[field["name"]] = widget
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 16))
        footer.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(footer, text="Batal", fg_color="gray", command=self.destroy).grid(row=0, column=0, sticky="ew", padx=(0, 5))
        ctk.CTkButton(footer, text="Simpan", command=self._submit).grid(row=0, column=1, sticky="ew", padx=(5, 0))
        self.bind("<Escape>", lambda _e: self.destroy())
        self.wait_visibility()
        self.focus()

    def _submit(self):
        values = {}
        for field in self._fields:
            name, kind = field["name"], field.get("type", "text")
            widget = self._widgets[name]
            raw = widget.get("1.0", "end").strip() if kind == "multiline" else widget.get().strip()
            if kind in ("choice", "lookup"):
                raw = next((value for display, value in field.get("options", []) if display == raw), None)
            elif kind == "bool":
                raw = 1 if raw == "Ya" else 0
            if field.get("required") and raw in (None, ""):
                messagebox.showwarning("Validasi", f"{field['label']} wajib diisi.", parent=self)
                return
            if raw == "" and field.get("nullable"):
                raw = None
            if raw not in (None, "") and field.get("type") in ("int", "decimal"):
                try: raw = int(raw) if field["type"] == "int" else Decimal(raw)
                except (ValueError, InvalidOperation):
                    messagebox.showwarning("Validasi", f"{field['label']} harus berupa angka.", parent=self)
                    return
            values[name] = raw
        self.result = values
        self.destroy()


class ChoiceDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, fields, width=500):
        super().__init__(parent)
        self.title(title); self.geometry(f"{width}x430"); self.transient(parent); self.grab_set()
        self.result = None; self._fields = fields; self._widgets = {}
        body = ctk.CTkFrame(self); body.pack(fill="both", expand=True, padx=18, pady=18)
        body.grid_columnconfigure(0, weight=1)
        for i, f in enumerate(fields):
            ctk.CTkLabel(body, text=f["label"], anchor="w").grid(row=i*2, column=0, sticky="ew", pady=(7, 2))
            if f.get("type") == "choice":
                w = ctk.CTkComboBox(body, values=[x[0] for x in f["options"]], state="readonly")
                if f["options"]: w.set(f.get("default", f["options"][0][0]))
            elif f.get("type") == "multiline":
                w = ctk.CTkTextbox(body, height=75)
            else:
                w = ctk.CTkEntry(body, placeholder_text=f.get("placeholder", ""))
                if f.get("default") is not None: w.insert(0, str(f["default"]))
            w.grid(row=i*2+1, column=0, sticky="ew", pady=(0, 7)); self._widgets[f["name"]] = w
        buttons = ctk.CTkFrame(body, fg_color="transparent"); buttons.grid(row=len(fields)*2, column=0, sticky="ew", pady=12)
        ctk.CTkButton(buttons, text="Batal", fg_color="gray", command=self.destroy).pack(side="left", expand=True, fill="x", padx=(0, 5))
        ctk.CTkButton(buttons, text="Lanjutkan", command=self._submit).pack(side="left", expand=True, fill="x", padx=(5, 0))
        self.wait_visibility(); self.focus()

    def _submit(self):
        result = {}
        for f in self._fields:
            w = self._widgets[f["name"]]
            val = w.get("1.0", "end").strip() if f.get("type") == "multiline" else w.get().strip()
            if f.get("type") == "choice": val = next((v for d, v in f["options"] if d == val), None)
            if f.get("required") and val in (None, ""):
                messagebox.showwarning("Validasi", f"{f['label']} wajib diisi.", parent=self); return
            result[f["name"]] = val
        self.result = result; self.destroy()
