"""Aplikasi desktop Petugas BantuPack (MVP)."""
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw
import requests
from backend.config import API_BASE_URL

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

ROOT_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT_DIR / "web_penerima" / "static" / "img" / "logo_bantupack.png"


def _bantu_mouse_wheel(self, event):
    """Rute scroll roda/trackpad ke scrollable frame di bawah pointer.

    Menggantikan handler bawaan CTk 5.2.2 yang sering gagal merutekan event
    ketika pointer berada di atas widget konten (label/entry/tabel), dan
    menormalkan jarak scroll per event agar trackpad macOS terasa responsif.
    """
    widget = event.widget
    try:
        if isinstance(widget, str):
            widget = self.nametowidget(widget)
    except (KeyError, TypeError):
        return
    target = None
    while widget is not None:
        if isinstance(widget, ctk.CTkScrollableFrame):
            target = widget
            break
        try:
            widget = widget.master
        except Exception:
            return
    if target is None:
        return
    canvas = target._parent_canvas
    region = (canvas.cget("scrollregion") or "").split()
    if len(region) < 4:
        return
    konten = int(region[3])
    if konten <= canvas.winfo_height():
        return  # konten muat — tidak perlu digulir
    delta = -1 if event.delta > 0 else (1 if event.delta < 0 else 0)
    if delta:
        canvas.yview_scroll(delta * 3, "units")


ctk.CTkScrollableFrame._mouse_wheel_all = _bantu_mouse_wheel

# Ikon flat monokrom digambar sendiri via PIL (bukan emoji berwarna) supaya
# tampilan konsisten di Windows dan macOS serta menyatu dengan palet BantuPack.
_ICON_CACHE = {}

def _draw_icon(kind: str, color: str, px: int = 88):
    """Menggambar satu ikon garis sederhana pada kanvas transparan.

    Skala kanvas tetap besar (88px) lalu diperkecil CTkImage sehingga
    goresan tetap halus di layar retina/HiDPI.
    """
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(5, round(px * 0.105))
    m = px * 0.14

    def dot(x, y):
        r = w / 2
        d.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def line(x1, y1, x2, y2):
        d.line((x1, y1, x2, y2), fill=color, width=w)
        dot(x1, y1)
        dot(x2, y2)

    if kind == "ringkasan":
        s = (px - 2 * m - px * 0.09) / 2
        g = px * 0.09
        for i in range(2):
            for j in range(2):
                d.rounded_rectangle(
                    (m + i * (s + g), m + j * (s + g),
                     m + i * (s + g) + s, m + j * (s + g) + s),
                    radius=px * 0.055, fill=color,
                )
    elif kind == "barang":
        d.rounded_rectangle((m, px * 0.38, px - m, px - m),
                            radius=px * 0.07, outline=color, width=w)
        d.arc((px * 0.30, px * 0.08, px * 0.70, px * 0.60), 180, 360,
              fill=color, width=w)
        line(px * 0.38, px * 0.55, px * 0.38, px * 0.82)
        line(px * 0.62, px * 0.55, px * 0.62, px * 0.82)
    elif kind == "penerima":
        d.ellipse((px * 0.16, px * 0.14, px * 0.52, px * 0.50), fill=color)
        d.pieslice((px * 0.04, px * 0.56, px * 0.64, px * 1.16), 180, 360, fill=color)
        d.ellipse((px * 0.58, px * 0.26, px * 0.84, px * 0.52), outline=color, width=w)
        d.arc((px * 0.52, px * 0.62, px * 0.98, px * 1.08), 190, 350, fill=color, width=w)
    elif kind == "paket":
        d.rounded_rectangle((m, px * 0.20, px - m, px - m),
                            radius=px * 0.07, outline=color, width=w)
        line(m, px * 0.42, px - m, px * 0.42)
        line(px * 0.5, px * 0.20, px * 0.5, px * 0.42)
    elif kind == "riwayat":
        d.ellipse((m, m, px - m, px - m), outline=color, width=w)
        line(px * 0.5, px * 0.28, px * 0.5, px * 0.52)
        line(px * 0.5, px * 0.52, px * 0.68, px * 0.62)
    elif kind == "siap":
        d.ellipse((m, m, px - m, px - m), outline=color, width=w)
        line(px * 0.30, px * 0.52, px * 0.44, px * 0.66)
        line(px * 0.44, px * 0.66, px * 0.70, px * 0.34)
    return img

def icon_image(kind: str, color: str, size: int):
    """CTkImage ikon dengan cache agar tidak digambar ulang berulang kali."""
    key = (kind, color, size)
    if key not in _ICON_CACHE:
        _ICON_CACHE[key] = ctk.CTkImage(
            light_image=_draw_icon(kind, color), size=(size, size)
        )
    return _ICON_CACHE[key]



class BantuPackDesktop(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("BantuPack | Desktop Petugas")
        # Jendela menyesuaikan ukuran layar: selalu terlihat penuh, tetap
        # bisa diubah ukurannya bebas oleh pengguna.
        self.resizable(True, True)
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        win_w = min(1360, sw - 60)
        win_h = min(840, sh - 110)
        self.geometry(f"{win_w}x{win_h}+{max(0, (sw - win_w) // 2)}+{max(24, (sh - win_h) // 3)}")
        self.minsize(960, 600)
        self.token = None
        self.user = None
        self.logo_ctk = None
        self.setup_table_style()
        self.login_screen()

    def api(self, method, path, **kwargs):
        headers = kwargs.pop("headers", {})
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            response = requests.request(method, f"{API_BASE_URL}{path}", headers=headers, timeout=12, **kwargs)
            if response.status_code >= 400:
                try:
                    detail = response.json().get("detail", response.text)
                except Exception:
                    detail = response.text
                raise RuntimeError(detail)
            if response.status_code == 204:
                return None
            return response.json()
        except requests.RequestException as exc:
            raise RuntimeError(f"Tidak dapat menghubungi backend. Pastikan server aktif.\n{exc}") from exc

    def clear(self):
        for child in self.winfo_children():
            child.destroy()

    def setup_table_style(self):
        """Tema tabel agar selaras dengan identitas hijau-oranye BantuPack."""
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Bantu.Treeview",
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            foreground="#29483B",
            rowheight=34,
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Bantu.Treeview.Heading",
            background="#174638",
            foreground="#FFFFFF",
            relief="flat",
            borderwidth=0,
            font=("Segoe UI", 9, "bold"),
            padding=(10, 10),
        )
        style.map(
            "Bantu.Treeview",
            background=[("selected", "#F3E3D8")],
            foreground=[("selected", "#174638")],
        )
        style.map("Bantu.Treeview.Heading", background=[("active", "#28634B")])

    def make_entry(self, parent, placeholder, width=240, show=None):
        """Entry seragam dengan label placeholder dan warna BantuPack."""
        options = {
            "placeholder_text": placeholder,
            "width": width,
            "height": 42,
            "corner_radius": 10,
            "border_width": 1,
            "border_color": "#DCE6DC",
            "fg_color": "#F9FBF8",
            "text_color": "#203B30",
            "placeholder_text_color": "#929F95",
            "font": ctk.CTkFont(family="Segoe UI", size=12),
        }
        if show is not None:
            options["show"] = show
        return ctk.CTkEntry(parent, **options)

    def add_labeled_entry(self, parent, label, placeholder, row, column,
                          width=245, columnspan=1, show=None):
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.grid(
            row=row, column=column, columnspan=columnspan,
            sticky="ew", padx=9, pady=8
        )
        ctk.CTkLabel(
            wrapper, text=label.upper(), anchor="w",
            text_color="#526A5D",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
        ).pack(fill="x", pady=(0, 6))
        entry = self.make_entry(wrapper, placeholder, width=width, show=show)
        entry.pack(fill="x")
        return entry

    def section_card(self, parent, eyebrow, title, description):
        card = ctk.CTkFrame(
            parent, fg_color="#FFFFFF", corner_radius=17,
            border_width=1, border_color="#E3EAE1"
        )
        card.pack(fill="x", padx=7, pady=8)
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=19, pady=(16, 2))
        ctk.CTkLabel(
            header, text=eyebrow.upper(), anchor="w",
            text_color="#B66D45",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text=title, anchor="w",
            text_color="#1B4638",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        ).pack(anchor="w", pady=(3, 0))
        ctk.CTkLabel(
            header, text=description, anchor="w",
            text_color="#829087",
            font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(anchor="w", pady=(3, 0))
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=11, pady=(8, 14))
        return card, body

    def create_table_panel(self, parent, title, description, columns, headings,
                           widths, reload_command, height=7):
        card = ctk.CTkFrame(
            parent, fg_color="#FFFFFF", corner_radius=17,
            border_width=1, border_color="#E3EAE1"
        )
        card.pack(fill="both", expand=True, padx=7, pady=8)
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(15, 10))
        copy = ctk.CTkFrame(head, fg_color="transparent")
        copy.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            copy, text=title, anchor="w", text_color="#1B4638",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            copy, text=description, anchor="w", text_color="#87948A",
            font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(anchor="w", pady=(3, 0))
        ctk.CTkButton(
            head, text="↻  Muat ulang", width=112, height=34,
            corner_radius=9, fg_color="#F8EEE7", hover_color="#F1DED0",
            text_color="#A85D3B", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            command=reload_command,
        ).pack(side="right", padx=(10, 0))
        table_wrap = ctk.CTkFrame(card, fg_color="#FFFFFF", corner_radius=11)
        table_wrap.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        tree = ttk.Treeview(
            table_wrap, columns=columns, show="headings", height=height,
            style="Bantu.Treeview"
        )
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, minwidth=75, anchor="w", stretch=True)
        tree.tag_configure("odd", background="#F7FAF6")
        tree.tag_configure("even", background="#FFFFFF")
        # Tanpa scrollbar internal: tinggi tabel mengikuti jumlah baris
        # (lihat fill_tree) sehingga cukup digulir lewat halaman — satu
        # domain scroll, tanpa scrollbar mati yang membingungkan.
        tree.pack(side="left", fill="both", expand=True)
        return tree

    @staticmethod
    def fill_tree(tree, rows):
        for item in tree.get_children():
            tree.delete(item)
        # Tinggi tabel mengikuti jumlah data: semua baris selalu tampil,
        # digulir lewat halaman — tanpa scroll bersarang yang saling
        # merebut roda mouse dan tanpa scrollbar mati.
        tree.configure(height=max(1, len(rows)))
        if not rows:
            columns = tree["columns"]
            empty_values = [""] * len(columns)
            if len(empty_values) > 1:
                empty_values[1] = "Belum ada data. Tambahkan data melalui formulir di atas"
            tree.insert("", "end", values=empty_values, tags=("empty",))
            tree.tag_configure("empty", foreground="#8A978D", background="#FAFCF9")
            return
        for index, values in enumerate(rows):
            tree.insert("", "end", values=values, tags=("even" if index % 2 == 0 else "odd",))

    def login_screen(self):
        """Tampilan login Petugas dengan layout dua panel yang lebih rapi."""
        self.clear()
        self.configure(fg_color="#F3F6F2")

        # Seluruh layar login dibungkus area scrollable: saat jendela lebih
        # kecil dari tinggi konten, bagian bawah tetap bisa digulir dan
        # tidak ada yang terpotong.
        shell_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        shell_scroll.pack(fill="both", expand=True)

        # Kanvas utama
        shell = ctk.CTkFrame(shell_scroll, fg_color="transparent")
        shell.pack(fill="both", expand=True, padx=34, pady=30)
        shell.grid_columnconfigure(0, weight=5, uniform="login_columns")
        shell.grid_columnconfigure(1, weight=6, uniform="login_columns")
        shell.grid_rowconfigure(0, weight=1)

        # ======================================
        # PANEL KIRI — IDENTITAS BANTUPACK
        # ======================================
        brand_panel = ctk.CTkFrame(
            shell,
            fg_color="#173F35",
            corner_radius=24,
            border_width=0,
        )
        brand_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        brand_panel.grid_columnconfigure(0, weight=1)

        brand_top = ctk.CTkFrame(brand_panel, fg_color="transparent")
        brand_top.pack(fill="x", padx=30, pady=(30, 0))

        # Logo resmi BantuPack dari rancangan identitas pada PDF.
        logo_card = ctk.CTkFrame(
            brand_top,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E9E4D9",
            width=270,
            height=62,
        )
        logo_card.pack(anchor="w")
        logo_card.pack_propagate(False)
        if LOGO_PATH.exists():
            logo_source = Image.open(LOGO_PATH).convert("RGB")
            self.logo_ctk = ctk.CTkImage(
                light_image=logo_source,
                dark_image=logo_source,
                size=(238, 46),
            )
            ctk.CTkLabel(
                logo_card,
                text="",
                image=self.logo_ctk,
            ).pack(expand=True, padx=8, pady=6)
        else:
            ctk.CTkLabel(
                logo_card,
                text="BantuPack",
                text_color="#204C3D",
                font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            ).pack(expand=True, padx=18)

        hero = ctk.CTkFrame(brand_panel, fg_color="transparent")
        hero.pack(fill="x", padx=38, pady=(58, 0))
        ctk.CTkLabel(
            hero,
            text="Susun bantuan\nPastikan tepat sasaran",
            justify="left",
            anchor="w",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
        ).pack(fill="x")
        ctk.CTkLabel(
            hero,
            text=(
                "BantuPack membantu petugas menyiapkan paket yang sesuai "
                "dengan kebutuhan penerima, stok, dan kelayakan barang"
            ),
            justify="left",
            anchor="w",
            wraplength=390,
            text_color="#D1E1D8",
            font=ctk.CTkFont(family="Segoe UI", size=13),
        ).pack(fill="x", pady=(18, 0))

        features = ctk.CTkFrame(brand_panel, fg_color="transparent")
        features.pack(fill="x", padx=38, pady=(34, 0))
        feature_rows = [
            ("01", "Kelola barang dan stok"),
            ("02", "Periksa kelayakan paket"),
            ("03", "Catat penyaluran bantuan"),
        ]
        for number, label in feature_rows:
            row = ctk.CTkFrame(features, fg_color="transparent")
            row.pack(fill="x", pady=7)
            ctk.CTkLabel(
                row,
                text=number,
                width=38,
                height=34,
                corner_radius=10,
                fg_color="#28594B",
                text_color="#F1B49E",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=label,
                text_color="#F2F7F3",
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            ).pack(side="left", padx=13)

        # Kartu alur kecil di bagian bawah panel kiri
        flow_card = ctk.CTkFrame(
            brand_panel,
            fg_color="#214D40",
            corner_radius=16,
            border_width=1,
            border_color="#356B59",
        )
        flow_card.pack(side="bottom", fill="x", padx=28, pady=28)
        ctk.CTkLabel(
            flow_card,
            text="ALUR PENGELOLAAN BANTUAN",
            text_color="#B9D1C5",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(14, 8))
        ctk.CTkLabel(
            flow_card,
            text="Data penerima     →     Susun paket     →     Salurkan",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(0, 15))

        # ======================================
        # PANEL KANAN — FORM LOGIN
        # ======================================
        login_panel = ctk.CTkFrame(
            shell,
            fg_color="#FFFFFF",
            corner_radius=24,
            border_width=1,
            border_color="#E5EBE5",
        )
        login_panel.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        form = ctk.CTkFrame(login_panel, fg_color="transparent", width=390)
        # Form dipasang dengan pack (bukan place absolut) agar tinggi konten
        # ikut terhitung: saat jendela pendek, panel membesar dan area scroll
        # menggulir — tidak ada bagian form yang terpotong.
        form.pack(fill="both", expand=True, padx=58, pady=44)

        ctk.CTkLabel(
            form,
            text="AREA PETUGAS",
            height=28,
            corner_radius=9,
            fg_color="#EAF3EC",
            text_color="#286147",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
        ).pack(anchor="w", pady=(0, 22))
        ctk.CTkLabel(
            form,
            text="Selamat datang\nkembali",
            justify="left",
            anchor="w",
            text_color="#203B30",
            font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
        ).pack(fill="x")
        ctk.CTkLabel(
            form,
            text="Masuk untuk melanjutkan pengelolaan paket bantuan",
            justify="left",
            anchor="w",
            text_color="#718078",
            font=ctk.CTkFont(family="Segoe UI", size=12),
        ).pack(fill="x", pady=(9, 30))

        ctk.CTkLabel(
            form,
            text="USERNAME",
            anchor="w",
            text_color="#40564B",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
        ).pack(fill="x", pady=(0, 7))
        self.username_entry = ctk.CTkEntry(
            form,
            placeholder_text="Masukkan username",
            height=48,
            corner_radius=11,
            border_width=1,
            border_color="#DCE5DD",
            fg_color="#F8FAF8",
            text_color="#203B30",
            placeholder_text_color="#9AA79E",
            font=ctk.CTkFont(family="Segoe UI", size=13),
        )
        self.username_entry.pack(fill="x", pady=(0, 19))

        ctk.CTkLabel(
            form,
            text="PASSWORD",
            anchor="w",
            text_color="#40564B",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
        ).pack(fill="x", pady=(0, 7))
        self.password_entry = ctk.CTkEntry(
            form,
            placeholder_text="Masukkan password",
            show="•",
            height=48,
            corner_radius=11,
            border_width=1,
            border_color="#DCE5DD",
            fg_color="#F8FAF8",
            text_color="#203B30",
            placeholder_text_color="#9AA79E",
            font=ctk.CTkFont(family="Segoe UI", size=13),
        )
        self.password_entry.pack(fill="x")

        self.show_password_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            form,
            text="Tampilkan password",
            variable=self.show_password_var,
            command=self.toggle_password_visibility,
            text_color="#718078",
            hover_color="#DCEBE0",
            fg_color="#286147",
            border_color="#AAB9AE",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            checkbox_width=17,
            checkbox_height=17,
        ).pack(anchor="w", pady=(13, 26))

        self.login_button = ctk.CTkButton(
            form,
            text="Masuk ke Dashboard  →",
            command=lambda: self.run_with_busy(self.login_button, "Memeriksa akun…", self.do_login),
            height=50,
            corner_radius=11,
            fg_color="#286147",
            hover_color="#1E503A",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
        )
        self.login_button.pack(fill="x")

        ctk.CTkLabel(
            form,
            text="Akses khusus Petugas Bantuan",
            text_color="#89958D",
            font=ctk.CTkFont(family="Segoe UI", size=11),
        ).pack(pady=(20, 0))

        footer = ctk.CTkFrame(login_panel, fg_color="transparent")
        footer.pack(side="bottom", fill="x", padx=30, pady=22)
        ctk.CTkLabel(
            footer,
            text="BANTUPACK  •  SISTEM PENGELOLAAN BANTUAN",
            text_color="#A2ADA5",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
        ).pack(anchor="center")

        self.username_entry.bind(
            "<Return>", lambda _event: self.password_entry.focus_set()
        )
        self.password_entry.bind("<Return>", lambda _event: self.do_login())
        self.after(
            120,
            lambda: self.username_entry.winfo_exists() and self.username_entry.focus_set()
        )

    def toggle_password_visibility(self):
        self.password_entry.configure(
            show="" if self.show_password_var.get() else "•"
        )

    def do_login(self):
        try:
            result = self.api("POST", "/auth/login", json={"username": self.username_entry.get().strip(), "password": self.password_entry.get()})
            if result["user"]["role"] != "PETUGAS":
                raise RuntimeError("Akun ini bukan akun Petugas")
            self.token = result["access_token"]
            self.user = result["user"]
            self.dashboard()
        except Exception as exc:
            messagebox.showerror("Login gagal", str(exc))

    def dashboard(self):
        """Workspace Petugas dengan navigasi horizontal dan tema BantuPack."""
        self.clear()
        self.configure(fg_color="#F4F7F2")

        header = ctk.CTkFrame(
            self, height=78, corner_radius=0, fg_color="#FFFFFF",
            border_width=0
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        if LOGO_PATH.exists():
            logo_source = Image.open(LOGO_PATH).convert("RGB")
            self.logo_ctk = ctk.CTkImage(
                light_image=logo_source, dark_image=logo_source, size=(178, 42)
            )
            ctk.CTkLabel(header, text="", image=self.logo_ctk).pack(
                side="left", padx=(25, 20), pady=17
            )
        else:
            ctk.CTkLabel(
                header, text="BantuPack", text_color="#174638",
                font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold")
            ).pack(side="left", padx=25)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", fill="y", pady=14)
        ctk.CTkLabel(
            title_box, text="Ruang Kerja Petugas", anchor="w",
            text_color="#174638",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box, text="Aplikasi penyusunan dan pemeriksaan paket bantuan",
            anchor="w", text_color="#839087",
            font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(anchor="w", pady=(2, 0))

        account = ctk.CTkFrame(
            header, fg_color="#F1F6F0", corner_radius=12,
            border_width=1, border_color="#E1EADF"
        )
        account.pack(side="right", padx=(10, 23), pady=17)
        ctk.CTkLabel(
            account, text="●", text_color="#2D7957",
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=(11, 5), pady=8)
        ctk.CTkLabel(
            account, text=f"{self.user['username']}  ·  Petugas",
            text_color="#345849",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        ).pack(side="left", padx=(0, 11), pady=8)
        ctk.CTkButton(
            header, text="Keluar", width=88, height=36, corner_radius=9,
            fg_color="#B76543", hover_color="#9F5437",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            command=self.logout
        ).pack(side="right", padx=(0, 12), pady=20)

        # Navigasi utama dibuat horizontal, tepat di bawah header.
        nav_shell = ctk.CTkFrame(
            self, fg_color="#FFFFFF", corner_radius=0,
            border_width=1, border_color="#E8EEE6", height=66
        )
        nav_shell.pack(fill="x", padx=0, pady=(0, 1))
        nav_shell.pack_propagate(False)
        nav_inner = ctk.CTkFrame(nav_shell, fg_color="transparent")
        nav_inner.pack(fill="both", expand=True, padx=23, pady=9)

        # Navigasi horizontal dengan efek hover/aktif yang tampak terangkat.
        # Lapisan bawah berfungsi sebagai bayangan lembut, bukan animasi berat.
        page_names = [
            ("Ringkasan", "ringkasan"),
            ("Barang", "barang"),
            ("Penerima", "penerima"),
            ("Paket", "paket"),
            ("Riwayat", "riwayat"),
        ]
        for index in range(len(page_names)):
            nav_inner.grid_columnconfigure(index, weight=1, uniform="nav")
        self.nav_buttons = {}
        self.nav_icons = {}
        self.nav_shadows = {}
        self._active_nav_page = None
        for index, (name, symbol) in enumerate(page_names):
            tile = ctk.CTkFrame(
                nav_inner, fg_color="transparent", corner_radius=13, height=47
            )
            tile.grid(row=0, column=index, sticky="nsew", padx=5)
            tile.grid_propagate(False)

            shadow = ctk.CTkFrame(
                tile, fg_color="#EEF2EC", corner_radius=12
            )
            shadow.place(x=0, y=0, relwidth=1, relheight=1)

            btn = ctk.CTkButton(
                tile,
                text=name if name != "Paket" else "Paket Bantuan",
                image=icon_image(symbol, "#426253", 17),
                compound="left",
                height=43, corner_radius=11,
                fg_color="#174638" if name == "Ringkasan" else "#F7F9F5",
                hover_color="#245A45" if name == "Ringkasan" else "#EFF5EF",
                text_color="#FFFFFF" if name == "Ringkasan" else "#426253",
                border_width=2 if name == "Ringkasan" else 1,
                border_color="#E6A579" if name == "Ringkasan" else "#E6ECE4",
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                command=lambda selected=name: self.show_page(selected),
            )
            self.nav_icons[name] = {
                "idle": icon_image(symbol, "#426253", 17),
                "hover": icon_image(symbol, "#174638", 17),
                "active": icon_image(symbol, "#FFFFFF", 17),
            }
            btn.place(x=0, y=0, relwidth=1)
            btn.bind(
                "<Enter>",
                lambda _event, selected=name: self._set_nav_hover(selected, True),
                add="+",
            )
            btn.bind(
                "<Leave>",
                lambda _event, selected=name: self._set_nav_hover(selected, False),
                add="+",
            )
            self.nav_buttons[name] = btn
            self.nav_shadows[name] = shadow

        content_shell = ctk.CTkFrame(self, fg_color="transparent")
        content_shell.pack(fill="both", expand=True, padx=18, pady=14)
        content_shell.grid_rowconfigure(0, weight=1)
        content_shell.grid_columnconfigure(0, weight=1)
        self.content_host = content_shell

        self.page_frames = {}
        for name, _symbol in page_names:
            page = ctk.CTkScrollableFrame(
                self.content_host, fg_color="transparent", corner_radius=0,
                scrollbar_button_color="#B8CDBE",
                scrollbar_button_hover_color="#B76543"
            )
            # Halaman ditumpuk dengan grid: grid_remove menyimpan konfigurasi
            # sehingga halaman dapat dikembalikan utuh kapan pun.
            page.grid(row=0, column=0, sticky="nsew")
            page.grid_remove()
            # Jarak scroll roda/trackpad per unit (px): default Tk membuat
            # scroll trackpad macOS hampir tidak terasa.
            page._parent_canvas.configure(yscrollincrement=40)
            self.page_frames[name] = page

        self.build_summary_tab()
        self.build_items_tab()
        self.build_recipients_tab()
        self.build_packages_tab()
        self.build_history_tab()
        self.show_page("Ringkasan")

    def _set_nav_hover(self, name, hovered):
        """Memberi efek terangkat saat pointer diarahkan ke menu."""
        button = self.nav_buttons.get(name)
        shadow = self.nav_shadows.get(name)
        if button is None or shadow is None:
            return

        active = self._active_nav_page == name
        lifted = active or hovered

        if active:
            button.configure(
                fg_color="#174638" if not hovered else "#205A45",
                hover_color="#205A45",
                text_color="#FFFFFF",
                image=self.nav_icons.get(name, {}).get("active"),
                border_width=2,
                border_color="#E8A477",
                corner_radius=12,
            )
            shadow.configure(fg_color="#E8D1C1" if hovered else "#DCE7DC")
        elif hovered:
            button.configure(
                fg_color="#EDF5EE",
                hover_color="#EDF5EE",
                text_color="#174638",
                image=self.nav_icons.get(name, {}).get("hover"),
                border_width=2,
                border_color="#D68B61",
                corner_radius=12,
            )
            shadow.configure(fg_color="#D5E3D6")
        else:
            button.configure(
                fg_color="#F7F9F5",
                hover_color="#EFF5EF",
                text_color="#426253",
                image=self.nav_icons.get(name, {}).get("idle"),
                border_width=1,
                border_color="#E6ECE4",
                corner_radius=10,
            )
            shadow.configure(fg_color="#EEF2EC")

        # Sedikit ruang bayangan di bagian bawah membuat tombol terasa timbul.
        button.place(x=0, y=-1 if lifted else 0, relwidth=1)

    def show_page(self, name):
        """Menampilkan halaman terpilih dan memperbarui highlight navigasi."""
        if name not in self.page_frames:
            return

        for page_name, page in self.page_frames.items():
            if page_name == name:
                page.grid()
                page.lift()
            else:
                page.grid_remove()

        self._active_nav_page = name
        for page_name in self.nav_buttons:
            self._set_nav_hover(page_name, False)
        self._slide_page_in(name)

    def _slide_page_in(self, name):
        """Transisi pindah halaman: konten slide-in halus dari kanan.

        Aman untuk kontrak grid (halaman tetap ter-grid, hanya padx yang
        dianimasikan), dibatalkan otomatis jika pengguna pindah halaman lagi.
        """
        page = self.page_frames[name]
        if getattr(self, "_page_anim_job", None) is not None:
            self.after_cancel(self._page_anim_job)
            self._page_anim_job = None
        steps, max_px = 5, 14

        def tick(step=0):
            if name != self._active_nav_page or not page.winfo_exists():
                return
            remaining = steps - step
            if remaining <= 0:
                page.grid(padx=0)
                self._page_anim_job = None
                return
            offset = max(1, int(max_px * remaining / steps))
            page.grid(padx=(offset, 0))
            self._page_anim_job = self.after(18, lambda: tick(step + 1))

        tick()

    def run_with_busy(self, button, busy_text, action):
        """Umpan balik aksi: tombol nonaktif dengan teks status selama
        panggilan API berjalan, lalu kembali normal setelah selesai."""
        original_text = button.cget("text")
        button.configure(state="disabled", text=busy_text)

        def run():
            try:
                action()
            finally:
                if button.winfo_exists():
                    button.configure(state="normal", text=original_text)

        # Tunda sesaat agar status busy sempat digambar sebelum panggilan
        # API memblokir loop utama.
        self.after(80, run)

    def page_intro(self, parent, eyebrow, title, description):
        """Header halaman dengan aksen oranye khas BantuPack."""
        block = ctk.CTkFrame(parent, fg_color="transparent")
        block.pack(fill="x", padx=7, pady=(8, 15))
        ctk.CTkLabel(
            block, text=eyebrow.upper(), anchor="w", text_color="#B76543",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        ctk.CTkLabel(
            block, text=title, anchor="w", text_color="#174638",
            font=ctk.CTkFont(family="Segoe UI", size=25, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            block, text=description, anchor="w", text_color="#748278",
            font=ctk.CTkFont(family="Segoe UI", size=11)
        ).pack(anchor="w", pady=(4, 0))

    def logout(self):
        self.token = None
        self.user = None
        self.logo_ctk = None
        self.login_screen()

    def text_box(self, parent, height=12):
        box = ctk.CTkTextbox(
            parent, height=height, corner_radius=13,
            fg_color="#FFFFFF", text_color="#30463A",
            border_width=1, border_color="#E3EAE2",
            font=ctk.CTkFont(family="Consolas", size=11),
            scrollbar_button_color="#C6D5C9",
            scrollbar_button_hover_color="#9AB4A0"
        )
        box.pack(fill="both", expand=True, padx=4, pady=8)
        return box

    def build_summary_tab(self):
        page = self.page_frames["Ringkasan"]

        top = ctk.CTkFrame(page, fg_color="transparent")
        top.pack(fill="x", padx=5, pady=(8, 20))
        left = ctk.CTkFrame(top, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            left, text="PUSAT KENDALI BANTUAN", anchor="w",
            text_color="#B66D45",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
        ).pack(anchor="w", pady=(0, 5))
        ctk.CTkLabel(
            left, text=f"Selamat datang, {self.user['username']}!",
            anchor="w", text_color="#1B4638",
            font=ctk.CTkFont(family="Segoe UI", size=27, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            left,
            text="Pantau persediaan, kebutuhan penerima, dan proses penyaluran bantuan",
            anchor="w", text_color="#758278",
            font=ctk.CTkFont(family="Segoe UI", size=11)
        ).pack(anchor="w", pady=(5, 0))
        ctk.CTkButton(
            top, text="↻  Perbarui data", width=132, height=38,
            corner_radius=10, fg_color="#28634B", hover_color="#1D503B",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            command=self.refresh_summary
        ).pack(side="right", padx=(12, 0), pady=(12, 0))

        # Kartu metrik utama
        metrics = ctk.CTkFrame(page, fg_color="transparent")
        metrics.pack(fill="x", padx=2, pady=(0, 18))
        for col in range(4):
            metrics.grid_columnconfigure(col, weight=1, uniform="metric")

        metric_specs = [
            ("jumlah_barang", "Jenis barang aktif", "barang", "#E9F3EA", "#28634B"),
            ("jumlah_penerima", "Total penerima", "penerima", "#F9EFE7", "#B66D45"),
            ("jumlah_paket", "Paket bantuan", "paket", "#F8EEE7", "#B76543"),
            ("paket_siap_diambil", "Siap diambil", "siap", "#F5F1E5", "#9A7837"),
        ]
        self.summary_metric_labels = {}
        for index, (key, label, icon, tint, accent) in enumerate(metric_specs):
            card = ctk.CTkFrame(
                metrics, fg_color="#FFFFFF", corner_radius=16,
                border_width=1, border_color="#E5EBE4", height=132
            )
            card.grid(row=0, column=index, sticky="nsew", padx=6)
            card.grid_propagate(False)
            icon_badge = ctk.CTkLabel(
                card, image=icon_image(icon, accent, 22), text="",
                width=36, height=36,
                corner_radius=11, fg_color=tint
            )
            icon_badge.pack(anchor="w", padx=15, pady=(14, 7))
            value_label = ctk.CTkLabel(
                card, text="0", anchor="w", text_color="#1B4638",
                font=ctk.CTkFont(family="Segoe UI", size=25, weight="bold")
            )
            value_label.pack(anchor="w", padx=16)
            ctk.CTkLabel(
                card, text=label, anchor="w", text_color="#78857C",
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
            ).pack(anchor="w", padx=16, pady=(1, 0))
            self.summary_metric_labels[key] = value_label

        # Bagian bawah: pintasan kerja + alur sistem
        bottom = ctk.CTkFrame(page, fg_color="transparent")
        bottom.pack(fill="both", expand=True, padx=2, pady=(0, 12))
        bottom.grid_columnconfigure(0, weight=5, uniform="bottom_panels")
        bottom.grid_columnconfigure(1, weight=6, uniform="bottom_panels")

        shortcuts = ctk.CTkFrame(
            bottom, fg_color="#FFFFFF", corner_radius=17,
            border_width=1, border_color="#E5EBE4"
        )
        shortcuts.grid(row=0, column=0, sticky="nsew", padx=6)
        ctk.CTkLabel(
            shortcuts, text="Pintasan pekerjaan", anchor="w",
            text_color="#1B4638",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        ).pack(anchor="w", padx=18, pady=(17, 3))
        ctk.CTkLabel(
            shortcuts, text="Mulai dari aktivitas yang ingin kamu kerjakan",
            anchor="w", text_color="#849087",
            font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(anchor="w", padx=18, pady=(0, 12))

        shortcut_rows = [
            ("barang", "Tambah barang bantuan", "Catat jenis, stok, berat, dan karakteristik barang", "Barang"),
            ("penerima", "Daftarkan penerima", "Simpan identitas dan daftar kebutuhan penerima", "Penerima"),
            ("paket", "Susun paket bantuan", "Pilih penerima lalu susun dan periksa isi paket", "Paket"),
        ]
        for symbol, title, detail, destination in shortcut_rows:
            row = ctk.CTkFrame(shortcuts, fg_color="#F7F9F6", corner_radius=12)
            row.pack(fill="x", padx=15, pady=5)
            ctk.CTkLabel(
                row, image=icon_image(symbol, "#28634B", 19), text="",
                width=35, height=35,
                corner_radius=10, fg_color="#E7F0E8"
            ).pack(side="left", padx=(10, 9), pady=9)
            copy = ctk.CTkFrame(row, fg_color="transparent")
            copy.pack(side="left", fill="x", expand=True, pady=8)
            ctk.CTkLabel(
                copy, text=title, anchor="w", text_color="#2B493B",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
            ).pack(anchor="w")
            ctk.CTkLabel(
                copy, text=detail, anchor="w", text_color="#879188",
                font=ctk.CTkFont(family="Segoe UI", size=9)
            ).pack(anchor="w", pady=(2, 0))
            ctk.CTkButton(
                row, text="Buka  →", width=76, height=30,
                corner_radius=8, fg_color="#28634B", hover_color="#1D503B",
                font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
                command=lambda dest=destination: self.show_page(dest)
            ).pack(side="right", padx=10, pady=9)

        workflow = ctk.CTkFrame(
            bottom, fg_color="#FFFFFF", corner_radius=17,
            border_width=1, border_color="#E5EBE4"
        )
        workflow.grid(row=0, column=1, sticky="nsew", padx=6)
        ctk.CTkLabel(
            workflow, text="Alur penyaluran bantuan", anchor="w",
            text_color="#1B4638",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        ).pack(anchor="w", padx=18, pady=(17, 3))
        ctk.CTkLabel(
            workflow, text="Ikuti tahapan agar paket sesuai kebutuhan penerima",
            anchor="w", text_color="#849087",
            font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(anchor="w", padx=18, pady=(0, 14))

        steps = [
            ("01", "Catat penerima", "Identitas dan kebutuhan bantuan"),
            ("02", "Susun isi paket", "Atur barang, jumlah, dan pelindung"),
            ("03", "Periksa kelayakan", "Cek stok, kebutuhan, dan batas berat"),
            ("04", "Konfirmasi & salurkan", "Atur pengambilan dan catat penyerahan"),
        ]
        for number, title, detail in steps:
            row = ctk.CTkFrame(workflow, fg_color="transparent")
            row.pack(fill="x", padx=17, pady=5)
            ctk.CTkLabel(
                row, text=number, width=35, height=35,
                corner_radius=10, fg_color="#F8EEE6", text_color="#B66D45",
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
            ).pack(side="left", padx=(0, 10))
            copy = ctk.CTkFrame(row, fg_color="transparent")
            copy.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                copy, text=title, anchor="w", text_color="#2B493B",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
            ).pack(anchor="w")
            ctk.CTkLabel(
                copy, text=detail, anchor="w", text_color="#879188",
                font=ctk.CTkFont(family="Segoe UI", size=9)
            ).pack(anchor="w", pady=(2, 0))

        note = ctk.CTkFrame(
            page, fg_color="#FFF8EF", corner_radius=12,
            border_width=1, border_color="#F0E3D5"
        )
        note.pack(fill="x", padx=8, pady=(0, 12))
        ctk.CTkLabel(
            note,
            text="CATATAN  •  Paket baru berstatus ‘Sedang disiapkan’ setelah konfirmasi. "
                 "Paket menjadi ‘Siap diambil’ setelah pengemasan selesai dan informasi pengambilan diatur",
            anchor="w", justify="left", wraplength=850, text_color="#8C654B",
            font=ctk.CTkFont(family="Segoe UI", size=9)
        ).pack(fill="x", padx=14, pady=11)

        self.summary_updated_label = ctk.CTkLabel(
            page, text="Data ringkasan dimuat dari server BantuPack",
            anchor="e", text_color="#9AA49B",
            font=ctk.CTkFont(family="Segoe UI", size=9)
        )
        self.summary_updated_label.pack(fill="x", padx=10, pady=(0, 8))
        self.refresh_summary()

    def refresh_summary(self):
        try:
            data = self.api("GET", "/staff/dashboard")
            for key, label in self.summary_metric_labels.items():
                label.configure(text=str(data.get(key, 0)))
            self.summary_updated_label.configure(
                text="Ringkasan berhasil diperbarui dari database BantuPack"
            )
        except Exception as exc:
            self.summary_updated_label.configure(
                text="Tidak dapat memperbarui ringkasan. Periksa koneksi backend"
            )
            self.show_error(exc)

    def build_items_tab(self):
        tab = self.page_frames["Barang"]
        self.page_intro(
            tab, "Inventaris bantuan", "Barang dan Stok",
            "Catat persediaan, berat, kategori, serta aturan kelayakan setiap barang"
        )
        _card, form = self.section_card(
            tab, "Data inventaris", "Tambah barang bantuan",
            "Lengkapi informasi barang agar dapat dipilih saat menyusun paket"
        )
        for col in range(3):
            form.grid_columnconfigure(col, weight=1, uniform="item_fields")

        self.item_fields = {}
        fields = [
            ("kode_barang", "Kode barang", "Contoh: BRG-001", 0, 0),
            ("nama", "Nama barang", "Contoh: Beras 5 kg", 0, 1),
            ("satuan", "Satuan", "pcs / kg / liter", 1, 0),
            ("stok", "Jumlah stok", "Contoh: 50", 1, 1),
            ("berat_satuan", "Berat per satuan (kg)", "Contoh: 5 atau 0.5", 2, 0),
            ("tanggal_kedaluwarsa", "Tanggal kedaluwarsa", "YYYY-MM-DD • khusus makanan", 2, 1),
            ("ukuran", "Ukuran pakaian", "Contoh: S, M, L, XL", 3, 0),
        ]
        for key, label, placeholder, row, col in fields:
            self.item_fields[key] = self.add_labeled_entry(
                form, label, placeholder, row, col, width=250
            )

        category_wrap = ctk.CTkFrame(form, fg_color="transparent")
        category_wrap.grid(row=0, column=2, sticky="ew", padx=9, pady=8)
        ctk.CTkLabel(
            category_wrap, text="KATEGORI BARANG", anchor="w",
            text_color="#526A5D", font=ctk.CTkFont(size=9, weight="bold")
        ).pack(fill="x", pady=(0, 6))
        self.item_category = ctk.CTkOptionMenu(
            category_wrap,
            values=["MAKANAN", "PAKAIAN", "BARANG_RAPUH", "LAINNYA"],
            height=42, corner_radius=10,
            fg_color="#F2E3D8", button_color="#B76543",
            button_hover_color="#9F5437", text_color="#74452F",
            dropdown_fg_color="#FFFFFF", dropdown_text_color="#29483B",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
        )
        self.item_category.pack(fill="x")

        self.fragile_var = tk.BooleanVar(value=False)
        check_wrap = ctk.CTkFrame(form, fg_color="transparent")
        check_wrap.grid(row=3, column=1, columnspan=2, sticky="ew", padx=9, pady=8)
        ctk.CTkLabel(
            check_wrap, text="ATURAN KELAYAKAN", anchor="w",
            text_color="#526A5D", font=ctk.CTkFont(size=9, weight="bold")
        ).pack(anchor="w", pady=(0, 9))
        ctk.CTkCheckBox(
            check_wrap, text="Barang rapuh wajib menggunakan pelindung",
            variable=self.fragile_var, onvalue=True, offvalue=False,
            text_color="#435C4E", fg_color="#28634B",
            hover_color="#1B503B", border_color="#B8C8BB",
            font=ctk.CTkFont(family="Segoe UI", size=11)
        ).pack(anchor="w")

        action_row = ctk.CTkFrame(form, fg_color="transparent")
        action_row.grid(row=4, column=0, columnspan=3, sticky="ew", padx=9, pady=(8, 4))
        self.item_save_btn = ctk.CTkButton(
            action_row, text="＋  Simpan barang",
            command=lambda: self.run_with_busy(self.item_save_btn, "Menyimpan…", self.create_item),
            height=42, width=190, corner_radius=10,
            fg_color="#B76543", hover_color="#9F5437", text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
        )
        self.item_save_btn.pack(side="left")
        ctk.CTkLabel(
            action_row, text="Tips: gunakan kode barang yang unik untuk memudahkan pencarian",
            text_color="#89958B", font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(side="left", padx=14)

        self.items_tree = self.create_table_panel(
            tab, "Daftar barang bantuan", "Persediaan yang tersimpan di database BantuPack",
            ("id", "kode", "nama", "kategori", "stok", "berat"),
            ("ID", "Kode barang", "Nama barang", "Kategori", "Stok", "Berat / unit"),
            (55, 125, 260, 150, 100, 120), self.refresh_items, height=7
        )
        self.refresh_items()

    def create_item(self):
        try:
            values = {key: entry.get().strip() for key, entry in self.item_fields.items()}
            payload = {
                "kode_barang": values["kode_barang"], "nama": values["nama"],
                "kategori": self.item_category.get(), "satuan": values["satuan"],
                "stok": int(values["stok"]), "berat_satuan": float(values["berat_satuan"]),
                "wajib_pelindung": self.fragile_var.get(),
            }
            if values["tanggal_kedaluwarsa"]:
                payload["tanggal_kedaluwarsa"] = values["tanggal_kedaluwarsa"]
            if values["ukuran"]:
                payload["ukuran"] = values["ukuran"]
            result = self.api("POST", "/staff/items", json=payload)
            messagebox.showinfo("Berhasil", result["message"])
            for entry in self.item_fields.values():
                entry.delete(0, "end")
            self.refresh_items()
            self.refresh_summary()
        except Exception as exc:
            self.show_error(exc)

    def refresh_items(self):
        try:
            rows = self.api("GET", "/staff/items")
            self.fill_tree(self.items_tree, [
                (row["id"], row["kode_barang"], row["nama"], row["kategori"],
                 f"{row['stok']} {row['satuan']}", f"{row['berat_satuan']} kg")
                for row in rows
            ])
        except Exception as exc:
            self.show_error(exc)

    def build_recipients_tab(self):
        tab = self.page_frames["Penerima"]
        self.page_intro(
            tab, "Data penerima", "Penerima dan Kebutuhan",
            "Daftarkan identitas penerima, buat akun akses, lalu catat kebutuhan bantuannya"
        )
        _card, form = self.section_card(
            tab, "Registrasi penerima", "Tambah penerima dan akun",
            "Akun penerima akan terhubung langsung dengan identitas yang didaftarkan"
        )
        for col in range(3):
            form.grid_columnconfigure(col, weight=1, uniform="recipient_fields")
        self.recipient_fields = {}
        fields = [
            ("kode_penerima", "Kode penerima", "Contoh: PNR-001", 0, 0, None),
            ("nama", "Nama lengkap", "Nama penerima bantuan", 0, 1, None),
            ("no_hp", "Nomor HP", "08xxxxxxxxxx", 0, 2, None),
            ("alamat", "Alamat", "Alamat lengkap penerima", 1, 0, None),
            ("username", "Username akun", "Buat username untuk login", 1, 1, None),
            ("password", "Password awal", "Minimal 8 karakter", 1, 2, "•"),
        ]
        for key, label, placeholder, row, col, show in fields:
            self.recipient_fields[key] = self.add_labeled_entry(
                form, label, placeholder, row, col, width=250, show=show
            )
        action = ctk.CTkFrame(form, fg_color="transparent")
        action.grid(row=2, column=0, columnspan=3, sticky="ew", padx=9, pady=(7, 4))
        self.recipient_save_btn = ctk.CTkButton(
            action, text="＋  Daftarkan penerima & buat akun",
            command=lambda: self.run_with_busy(self.recipient_save_btn, "Mendaftarkan…", self.create_recipient),
            height=42, width=275,
            corner_radius=10, fg_color="#B76543", hover_color="#9F5437",
            text_color="#FFFFFF", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
        )
        self.recipient_save_btn.pack(side="left")
        ctk.CTkLabel(
            action, text="Berikan password awal secara pribadi kepada penerima",
            text_color="#89958B", font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(side="left", padx=14)

        _need_card, need = self.section_card(
            tab, "Pencatatan kebutuhan", "Tambah kebutuhan penerima",
            "Contoh: beras 5 kg, pakaian ukuran L, atau perlengkapan sekolah"
        )
        need.grid_columnconfigure(0, weight=1)
        need.grid_columnconfigure(1, weight=2)
        need.grid_columnconfigure(2, weight=1)
        need.grid_columnconfigure(3, weight=1)
        need.grid_columnconfigure(4, weight=2)
        need.grid_columnconfigure(5, weight=1)
        self.need_recipient_id = self.add_labeled_entry(need, "ID penerima", "ID", 0, 0, width=100)
        self.need_name = self.add_labeled_entry(need, "Nama kebutuhan", "Nama barang/kebutuhan", 0, 1, width=210)
        self.need_quantity = self.add_labeled_entry(need, "Jumlah", "Contoh: 2", 0, 2, width=95)
        self.need_unit = self.add_labeled_entry(need, "Satuan", "pcs/kg", 0, 3, width=100)
        self.need_note = self.add_labeled_entry(need, "Catatan tambahan", "Mis. ukuran pakaian: L", 0, 4, width=190)
        self.need_save_btn = ctk.CTkButton(
            need, text="Tambah kebutuhan",
            command=lambda: self.run_with_busy(self.need_save_btn, "Menyimpan…", self.add_recipient_need),
            height=42, corner_radius=10, fg_color="#28634B", hover_color="#1D503B",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        )
        self.need_save_btn.grid(row=0, column=5, sticky="sew", padx=9, pady=(26, 8))

        self.recipients_tree = self.create_table_panel(
            tab, "Daftar penerima", "Identitas dan akun penerima yang telah terdaftar",
            ("id", "kode", "nama", "hp", "username"),
            ("ID", "Kode penerima", "Nama lengkap", "Nomor HP", "Username"),
            (55, 130, 270, 160, 180), self.refresh_recipients, height=6
        )
        self.refresh_recipients()

    def create_recipient(self):
        try:
            payload = {key: entry.get().strip() for key, entry in self.recipient_fields.items()}
            result = self.api("POST", "/staff/recipients", json=payload)
            messagebox.showinfo(
                "Akun penerima dibuat",
                f"Penerima: {result['nama']}\nUsername: {result['username']}\n\n"
                "Sampaikan password awal secara aman kepada penerima. "
                "Minta penerima menggantinya setelah login pertama"
            )
            for entry in self.recipient_fields.values():
                entry.delete(0, "end")
            self.refresh_recipients()
            self.refresh_summary()
        except Exception as exc:
            self.show_error(exc)

    def add_recipient_need(self):
        try:
            recipient_id = int(self.need_recipient_id.get().strip())
            payload = {
                "nama_kebutuhan": self.need_name.get().strip(),
                "jumlah": float(self.need_quantity.get().strip()),
                "satuan": self.need_unit.get().strip(),
                "catatan": self.need_note.get().strip() or None,
            }
            result = self.api("POST", f"/staff/recipients/{recipient_id}/needs", json=payload)
            messagebox.showinfo("Berhasil", result["message"])
            for entry in [self.need_name, self.need_quantity, self.need_unit, self.need_note]:
                entry.delete(0, "end")
        except Exception as exc:
            self.show_error(exc)

    def refresh_recipients(self):
        try:
            rows = self.api("GET", "/staff/recipients")
            self.fill_tree(self.recipients_tree, [
                (row["id"], row["kode_penerima"], row["nama"],
                 row["no_hp"] or "-", row["username"] or "-")
                for row in rows
            ])
        except Exception as exc:
            self.show_error(exc)

    def build_packages_tab(self):
        tab = self.page_frames["Paket"]
        self.page_intro(
            tab, "Pengemasan bantuan", "Paket Bantuan",
            "Pilih penerima, susun isi paket, periksa kelayakan, lalu atur pengambilan dan penyerahan"
        )

        _create_card, create = self.section_card(
            tab, "Langkah 01  •  Paket baru", "Buat paket bantuan",
            "Setiap paket ditujukan kepada satu penerima dan memiliki batas berat opsional"
        )
        for col in range(4):
            create.grid_columnconfigure(col, weight=1, uniform="new_package")
        self.package_code = self.add_labeled_entry(
            create, "Kode paket", "Contoh: PKT-001", 0, 0, width=190
        )
        self.package_recipient = self.add_labeled_entry(
            create, "ID penerima", "Masukkan ID penerima", 0, 1, width=190
        )
        self.package_limit = self.add_labeled_entry(
            create, "Batas berat (kg)", "Opsional, mis. 10", 0, 2, width=170
        )
        self.package_create_btn = ctk.CTkButton(
            create, text="＋  Buat paket",
            command=lambda: self.run_with_busy(self.package_create_btn, "Membuat…", self.create_package),
            height=42, corner_radius=10, fg_color="#B76543", hover_color="#9F5437",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")
        )
        self.package_create_btn.grid(row=0, column=3, sticky="sew", padx=9, pady=(26, 8))

        _items_card, items = self.section_card(
            tab, "Langkah 02  •  Isi paket", "Tambahkan barang dan atur pelindung",
            "Masukkan ID paket dan ID barang. Penyusunan belum mengurangi stok"
        )
        for col in range(4):
            items.grid_columnconfigure(col, weight=1, uniform="package_items")
        self.package_id = self.add_labeled_entry(items, "ID paket", "ID paket", 0, 0, width=150)
        self.package_item_id = self.add_labeled_entry(items, "ID barang", "ID barang", 0, 1, width=150)
        self.package_quantity = self.add_labeled_entry(items, "Jumlah barang", "Contoh: 2", 0, 2, width=150)
        self.package_protect_weight = self.add_labeled_entry(
            items, "Berat pelindung / unit (kg)", "0 jika tidak ada", 0, 3, width=190
        )
        self.package_protected = tk.BooleanVar(value=False)
        protection = ctk.CTkFrame(items, fg_color="#FFF8F1", corner_radius=10)
        protection.grid(row=1, column=0, columnspan=4, sticky="ew", padx=9, pady=(3, 10))
        ctk.CTkCheckBox(
            protection, text="Gunakan pelindung untuk barang rapuh",
            variable=self.package_protected, onvalue=True, offvalue=False,
            text_color="#79523C", fg_color="#B76543", hover_color="#9F5437",
            border_color="#D7B8A4", font=ctk.CTkFont(family="Segoe UI", size=11)
        ).pack(side="left", padx=12, pady=9)
        ctk.CTkLabel(
            protection, text="Pelindung dihitung ke total berat paket",
            text_color="#9B7B66", font=ctk.CTkFont(family="Segoe UI", size=10)
        ).pack(side="right", padx=12)

        actions = ctk.CTkFrame(items, fg_color="transparent")
        actions.grid(row=2, column=0, columnspan=4, sticky="ew", padx=9, pady=(3, 5))
        ctk.CTkButton(
            actions, text="＋ Tambah barang", command=self.add_package_item,
            height=39, corner_radius=9, fg_color="#28634B", hover_color="#1D503B",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            actions, text="Mulai penyiapan", command=self.start_package,
            height=39, corner_radius=9, fg_color="#E8F1E8", hover_color="#DCE9DC",
            text_color="#28634B", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions, text="✓  Validasi paket", command=self.validate_package,
            height=39, corner_radius=9, fg_color="#E8F1E8", hover_color="#DCE9DC",
            text_color="#28634B", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions, text="Konfirmasi & kunci", command=self.confirm_package,
            height=39, corner_radius=9, fg_color="#B76543", hover_color="#9F5437",
            text_color="#FFFFFF", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        ).pack(side="left", padx=4)

        _pickup_card, pickup = self.section_card(
            tab, "Langkah 03  •  Penyaluran", "Informasi pengambilan dan penyerahan",
            "Paket baru siap diambil setelah pengemasan selesai dan lokasi serta waktu ditentukan"
        )
        for col in range(4):
            pickup.grid_columnconfigure(col, weight=1, uniform="pickup")
        self.pickup_location = self.add_labeled_entry(
            pickup, "Lokasi pengambilan", "Contoh: Aula Fakultas Vokasi", 0, 0, width=230
        )
        self.pickup_time = self.add_labeled_entry(
            pickup, "Waktu pengambilan", "Contoh: 12 Des 2026, 09.00", 0, 1, width=230
        )
        self.mark_ready_btn = ctk.CTkButton(
            pickup, text="Tandai siap diambil",
            command=lambda: self.run_with_busy(self.mark_ready_btn, "Memproses…", self.mark_ready),
            height=42, corner_radius=10, fg_color="#28634B", hover_color="#1D503B",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        )
        self.mark_ready_btn.grid(row=0, column=2, sticky="sew", padx=9, pady=(26, 8))
        self.handover_btn = ctk.CTkButton(
            pickup, text="Catat penyerahan",
            command=lambda: self.run_with_busy(self.handover_btn, "Memproses…", self.handover),
            height=42, corner_radius=10, fg_color="#B76543", hover_color="#9F5437",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        )
        self.handover_btn.grid(row=0, column=3, sticky="sew", padx=9, pady=(26, 8))

        self.packages_tree = self.create_table_panel(
            tab, "Daftar paket bantuan", "Status, penerima, dan berat setiap paket",
            ("id", "kode", "penerima", "status", "berat"),
            ("ID", "Kode paket", "Penerima", "Status paket", "Total berat"),
            (55, 140, 270, 190, 130), self.refresh_packages, height=6
        )
        self.refresh_packages()

    def package_id_value(self):
        value = self.package_id.get().strip()
        if not value.isdigit():
            raise ValueError("Isi ID paket dengan angka")
        return int(value)

    def create_package(self):
        try:
            payload = {"kode_paket": self.package_code.get().strip(), "penerima_id": int(self.package_recipient.get())}
            if self.package_limit.get().strip():
                payload["batas_berat"] = float(self.package_limit.get())
            result = self.api("POST", "/staff/packages", json=payload)
            self.package_id.delete(0, "end")
            self.package_id.insert(0, str(result["id"]))
            messagebox.showinfo("Berhasil", f"Paket dibuat. ID paket: {result['id']}")
            self.refresh_packages()
        except Exception as exc:
            self.show_error(exc)

    def add_package_item(self):
        try:
            package_id = self.package_id_value()
            weight = self.package_protect_weight.get().strip()
            payload = {"barang_id": int(self.package_item_id.get()), "jumlah": int(self.package_quantity.get()),
                       "pelindung": self.package_protected.get(), "berat_pelindung": float(weight) if weight else 0}
            result = self.api("POST", f"/staff/packages/{package_id}/items", json=payload)
            messagebox.showinfo("Berhasil", result["message"])
            self.refresh_packages()
        except Exception as exc:
            self.show_error(exc)

    def start_package(self):
        self.package_action("start", "Paket masuk tahap penyiapan")

    def validate_package(self):
        try:
            result = self.api("POST", f"/staff/packages/{self.package_id_value()}/validate")
            detail = "\n".join(result["errors"]) if result["errors"] else "Semua pemeriksaan lolos"
            messagebox.showinfo("Hasil validasi", f"Lolos: {result['lolos']}\nTotal berat: {result['total_berat']} kg\n\n{detail}")
        except Exception as exc:
            self.show_error(exc)

    def confirm_package(self):
        if not messagebox.askyesno("Konfirmasi paket", "Konfirmasi paket? Stok barang akan dikurangi dan isi paket dikunci"):
            return
        self.package_action("confirm", "Paket berhasil dikonfirmasi")

    def mark_ready(self):
        try:
            payload = {"lokasi_ambil": self.pickup_location.get().strip(), "waktu_ambil": self.pickup_time.get().strip()}
            result = self.api("POST", f"/staff/packages/{self.package_id_value()}/ready", json=payload)
            messagebox.showinfo("Berhasil", result["message"])
            self.refresh_packages()
        except Exception as exc:
            self.show_error(exc)

    def handover(self):
        if not messagebox.askyesno("Penyerahan bantuan", "Catat bahwa bantuan sudah diserahkan kepada penerima?"):
            return
        self.package_action("handover", "Penyerahan bantuan berhasil dicatat")

    def package_action(self, action, success_message):
        try:
            result = self.api("POST", f"/staff/packages/{self.package_id_value()}/{action}")
            messagebox.showinfo("Berhasil", result.get("message", success_message))
            self.refresh_packages()
            self.refresh_summary()
        except Exception as exc:
            self.show_error(exc)

    def refresh_packages(self):
        try:
            rows = self.api("GET", "/staff/packages")
            self.fill_tree(self.packages_tree, [
                (row["id"], row["kode_paket"], row["nama_penerima"],
                 row["status"], f"{row['total_berat']} kg")
                for row in rows
            ])
        except Exception as exc:
            self.show_error(exc)

    def build_history_tab(self):
        tab = self.page_frames["Riwayat"]
        self.page_intro(tab, "Audit aktivitas", "Riwayat Penyaluran", "Lihat catatan perubahan status dan penyerahan bantuan yang tersimpan")
        ctk.CTkButton(
            tab, text="↻  Muat ulang riwayat", command=self.refresh_history,
            height=36, corner_radius=9, fg_color="#B76543", hover_color="#9F5437",
            text_color="#FFFFFF", font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
        ).pack(anchor="w", padx=12, pady=8)
        self.history_box = self.text_box(tab, 300)
        self.refresh_history()

    def refresh_history(self):
        try:
            rows = self.api("GET", "/staff/history")
            self.history_box.delete("1.0", "end")
            for row in rows:
                self.history_box.insert("end", f"{row['created_at']} | {row['kode_paket']} | {row['aktivitas']} | {row['username']} | {row['keterangan'] or ''}\n")
        except Exception as exc:
            self.show_error(exc)

    @staticmethod
    def show_error(error):
        messagebox.showerror("BantuPack", str(error))


if __name__ == "__main__":
    BantuPackDesktop().mainloop()
