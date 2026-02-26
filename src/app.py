# -*- coding: utf-8 -*-
import json
import os
import csv
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser

from core.utils import resource_path, parse_price, parse_lines_block
from core.backups import make_backup, list_backups
from core.persistence import (
    load_products, save_products, load_categories, save_categories,
    load_settings, save_settings, load_templates,
    load_products_from_file, save_products_to_file
)
from dialogs.edit_product import EditProductDialog
from dialogs.category_manager import CategoryManagerDialog

APP_NAME = "JSON Converter"
APP_AUTHOR = "Jarek Putaj"
APP_WEBSITE = "https://app.ai-api.pl"
APP_GITHUB = "https://github.com/Solarigrafia/json-converter"
APP_LICENSE = "LICENSE.txt"
APP_VERSION = "1.2.0"


def ask_duplicate_mode_once():
    ans = messagebox.askyesnocancel(
        "Duplikaty",
        "Produkty o tym samym KOD już istnieją.\n\n"
        "TAK = aktualizuj istniejące\n"
        "NIE = pomijaj duplikaty\n"
        "ANULUJ = przerwij import",
    )
    if ans is True:
        return "update"
    if ans is False:
        return "skip"
    return "cancel"


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} — TSV/CSV/XLSX → JSON")
        self.root.geometry("1280x820")
        self.root.configure(bg="#f3f3f3")

        try:
            self.root.iconbitmap(resource_path("json-converter.ico"))
        except Exception:
            pass

        # style
        self._configure_style()

        # data
        self.products = load_products()
        self.categories = load_categories()
        self.checked_codes = set()
        self.sort_by = "seq"
        self.sort_dir = "asc"
        self.import_dup_mode = None

        self._ensure_seq()

        self.settings = load_settings()
        self.templates = load_templates()

        self.active_template = self.settings.get("active_template", "default")
        if self.active_template not in self.templates:
            self.active_template = "default"
            self.settings["active_template"] = self.active_template
            save_settings(self.settings)

        # GUI
        self._build_menubar()
        self._build_top_bars()
        self._build_search()
        self._build_import_panel()
        self._build_record_toolbar()
        self._build_tree()
        self._build_bottom_bar()

        self.load_tree()

    # ---------------- SEQ
    def _ensure_seq(self):
        seq = 1
        for p in self.products:
            if "seq" not in p:
                p["seq"] = seq
            seq = max(seq, p["seq"] + 1)
        self._next_seq = seq

    def _new_seq(self):
        s = self._next_seq
        self._next_seq += 1
        return s

    # ---------------- STYLE
    def _configure_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(".", background="#f3f3f3", foreground="#1a1a1a")
        style.configure("TLabel", background="#f3f3f3", foreground="#1a1a1a")
        style.configure("TFrame", background="#f3f3f3")
        style.configure("TButton",
                        background="#e5e5e5",
                        foreground="#1a1a1a",
                        padding=4,
                        relief="flat")
        style.map("TButton", background=[("active", "#dcdcdc")])

        style.configure(
            "Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#1a1a1a",
            bordercolor="#d0d0d0",
            borderwidth=1,
        )
        style.map("Treeview",
                  background=[("selected", "#0a84ff")],
                  foreground=[("selected", "#ffffff")])

        style.configure(
            "TCombobox",
            fieldbackground="#ffffff",
            background="#ffffff",
            foreground="#1a1a1a"
        )

    # ---------------- MENU
    def _build_menubar(self):
        menubar = tk.Menu(self.root)

        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label="Przywróć z kopii zapasowej…", command=self.restore_from_backup)
        m_file.add_separator()
        m_file.add_command(label="Zakończ", command=self.root.quit)
        menubar.add_cascade(label="Plik", menu=m_file)

        m_set = tk.Menu(menubar, tearoff=0)
        m_set.add_command(label="Szablony mapowania kolumn…", command=self.open_templates_dialog)
        menubar.add_cascade(label="Ustawienia", menu=m_set)

        self.root.config(menu=menubar)

    # ---------------- TOP BUTTON BARS
    def _build_top_bars(self):

        bar1 = tk.Frame(self.root, bg="#ffffff", height=40, bd=1, relief="solid")
        bar1.pack(fill="x", side="top", pady=(8, 0), padx=8)

        def btn(parent, text, cmd):
            tk.Button(
                parent, text=text, command=cmd,
                bg="#e5e5e5", fg="#1a1a1a",
                activebackground="#dcdcdc",
                relief="flat", padx=10, pady=4
            ).pack(side="left", padx=4, pady=4)

        btn(bar1, "📄 Otwórz XLSX", self.open_xlsx_file)
        btn(bar1, "📄 Otwórz CSV", self.open_csv_file)
        btn(bar1, "💾 Zapisz XLSX", self.save_xlsx_file)
        btn(bar1, "📤 Eksport CSV", self.export_csv)

        bar2 = tk.Frame(self.root, bg="#ffffff", height=40, bd=1, relief="solid")
        bar2.pack(fill="x", side="top", pady=(4, 0), padx=8)

        btn(bar2, "📂 Otwórz JSON", self.open_json_file)
        btn(bar2, "💾 Zapisz JSON", self.save_json_file)

        right = tk.Frame(bar2, bg="#ffffff")
        right.pack(side="right", padx=10)

        tk.Button(
            right, text="ℹ️ O programie", command=self.show_about,
            bg="#e5e5e5", fg="#1a1a1a",
            activebackground="#dcdcdc",
            relief="flat", padx=10, pady=4
        ).pack(side="top", anchor="e", pady=(4, 0))

        lbl = tk.Label(right, text=APP_WEBSITE, bg="#ffffff", fg="#0050c8", cursor="hand2")
        lbl.pack(side="top", anchor="e")
        lbl.bind("<Button-1>", lambda e: webbrowser.open(APP_WEBSITE))

    # ---------------- SEARCH
    def _build_search(self):
        f = tk.Frame(self.root, bg="#f3f3f3")
        f.pack(fill="x", padx=10, pady=(10, 5))

        tk.Label(f, text="Szukaj (kod / nazwa):", bg="#f3f3f3", fg="#1a1a1a").pack(side="left")

        self.search_entry = tk.Entry(f, width=40)
        self.search_entry.pack(side="left", padx=5)

        tk.Button(f, text="Szukaj", command=self.search_item).pack(side="left", padx=5)
        tk.Button(f, text="Pokaż wszystko", command=self.load_tree).pack(side="left", padx=5)

    # ---------------- IMPORT TSV
    def _build_import_panel(self):
        frame = tk.LabelFrame(
            self.root,
            text="Import TSV (wklej do 100 wierszy — TAB-separated)",
            bg="#f3f3f3", padx=10, pady=10
        )
        frame.pack(fill="x", padx=10, pady=10)

        self.input_text = tk.Text(frame, height=6, width=100, bg="#ffffff")
        self.input_text.grid(row=0, column=0, columnspan=4, sticky="we", padx=5, pady=5)

        tk.Label(frame, text="Kategoria:", bg="#f3f3f3", fg="#1a1a1a").grid(row=1, column=0, sticky="e")

        self.category_var = tk.StringVar(value=self.categories[0] if self.categories else "")
        self.category_combo = ttk.Combobox(
            frame, textvariable=self.category_var,
            values=self.categories, state="readonly", width=40
        )
        self.category_combo.grid(row=1, column=1, sticky="w", padx=5, pady=5)

        tk.Button(frame, text="Zarządzaj kategoriami…", command=self.open_category_manager)\
            .grid(row=1, column=2, sticky="w", padx=5)

        tk.Button(frame, text="Dodaj (wszystkie wiersze)", command=self.add_products_bulk)\
            .grid(row=2, column=1, sticky="w", pady=5)

    # ---------------- RECORD TOOLBAR
    def _build_record_toolbar(self):
        bar = tk.Frame(self.root, bg="#f3f3f3")
        bar.pack(fill="x", padx=10, pady=(0, 5))

        def b(label, cmd):
            tk.Button(bar, text=label, command=cmd,
                      bg="#e5e5e5", relief="flat", padx=10, pady=4)\
                .pack(side="left", padx=4, pady=4)

        b("✏️ Edytuj zaznaczone", self.edit_checked)
        b("❌ Usuń zaznaczone", self.delete_checked)
        b("🧹 Wyczyść wszystko", self.clear_all)
        b("☑️ Zaznacz wszystko", self.check_all)
        b("⬜ Odznacz wszystko", self.uncheck_all)

    # ---------------- TREEVIEW
    def _build_tree(self):
        list_frame = tk.LabelFrame(self.root, text="Lista produktów", bg="#f3f3f3")
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        container = tk.Frame(list_frame, bg="#f3f3f3")
        container.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            container,
            columns=("sel", "kod", "nazwa", "cena", "kategoria"),
            show="headings",
            height=18,
            selectmode="browse",
        )
        self.tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=vsb.set)

        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)

        self.tree.heading("sel", text=" ")
        self.tree.heading("kod", text="Kod", command=lambda: self.toggle_sort("kod"))
        self.tree.heading("nazwa", text="Nazwa", command=lambda: self.toggle_sort("nazwa"))
        self.tree.heading("cena", text="Cena netto", command=lambda: self.toggle_sort("cena"))
        self.tree.heading("kategoria", text="Kategoria", command=lambda: self.toggle_sort("kategoria"))

        self.tree.column("sel", width=40, anchor="center")
        self.tree.column("kod", width=180)
        self.tree.column("nazwa", width=620)
        self.tree.column("cena", width=120, anchor="e")
        self.tree.column("kategoria", width=220)

        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<Double-1>", self.on_tree_double_click)

    # ---------------- BOTTOM BAR
    def _build_bottom_bar(self):
        bar = tk.Frame(self.root, bg="#f3f3f3")
        bar.pack(fill="x", pady=6, padx=10)

        tk.Button(bar, text="Odśwież", command=self.load_tree)\
            .pack(side="left", padx=5)

        self.status_var = tk.StringVar(value="")
        tk.Label(bar, textvariable=self.status_var, bg="#f3f3f3", fg="#555")\
            .pack(side="left", padx=15)

        tk.Label(bar, text=f"© {APP_AUTHOR} | {APP_NAME} v{APP_VERSION}",
                 bg="#f3f3f3", fg="#555")\
            .pack(side="right")

    # ---------------- STATUS
    def update_status(self):
        total = len(self.products)
        sel = len(self.checked_codes)
        cats = len(self.categories)
        self.status_var.set(
            f"Produkty: {total} | Zaznaczone: {sel} | Kategorie: {cats} | Szablon: {self.active_template}"
        )

    # ---------------- SORT
    def toggle_sort(self, key):
        if self.sort_by != key:
            self.sort_by = key
            self.sort_dir = "asc"
        else:
            if self.sort_dir == "asc":
                self.sort_dir = "desc"
            elif self.sort_dir == "desc":
                self.sort_dir = "asc"
                self.sort_by = "seq"

        self.load_tree()

    def _sorted(self, data):
        key = self.sort_by
        rev = self.sort_dir == "desc"

        def k(p):
            if key == "seq":
                return p.get("seq", 0)
            if key == "cena":
                return float(p.get("cena", 0))
            return (p.get(key) or "").lower()

        return sorted(data, key=k, reverse=rev)

    # ---------------- TREE RENDER
    def load_tree(self, filtered=None):
        if not hasattr(self, "tree"):
            return

        for r in self.tree.get_children():
            self.tree.delete(r)

        self.checked_codes = {
            c for c in self.checked_codes
            if any(p.get("kod") == c for p in self.products)
        }

        data = filtered if filtered else self.products
        data = self._sorted(data)

        for p in data:
            kod = p.get("kod", "")
            checked = "☑" if kod in self.checked_codes else "☐"
            self.tree.insert(
                "", "end",
                values=(checked, kod, p.get("nazwa", ""),
                        f"{p.get('cena', 0):.2f} zł", p.get("kategoria", ""))
            )

        self.update_status()

    # ---------------- TREE CLICKS
    def on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        col = self.tree.identify_column(event.x)
        if col != "#1":
            return

        row = self.tree.identify_row(event.y)
        if not row:
            return

        values = list(self.tree.item(row, "values"))
        kod = values[1]

        if kod in self.checked_codes:
            self.checked_codes.remove(kod)
            values[0] = "☐"
        else:
            self.checked_codes.add(kod)
            values[0] = "☑"

        self.tree.item(row, values=values)
        self.update_status()

    def on_tree_double_click(self, event):
        row = self.tree.identify_row(event.y)
        if not row:
            return

        values = list(self.tree.item(row, "values"))
        if len(values) < 2:
            return

        kod = values[1]
        self.checked_codes = {kod}
        self.edit_checked()

    # ---------------- CHECKBOXES
    def check_all(self):
        self.checked_codes = {p.get("kod") for p in self.products}
        self.load_tree()

    def uncheck_all(self):
        self.checked_codes.clear()
        self.load_tree()

    # ---------------- SEARCH
    def search_item(self):
        txt = self.search_entry.get().lower().strip()
        if not txt:
            self.load_tree()
            return

        filtered = [
            p for p in self.products
            if txt in p.get("kod", "").lower()
            or txt in p.get("nazwa", "").lower()
        ]
        self.load_tree(filtered)

    # ---------------- EDIT PRODUCT
    def edit_checked(self):
        if not self.checked_codes:
            messagebox.showinfo("Info", "Zaznacz rekord do edycji.")
            return

        if len(self.checked_codes) > 1:
            messagebox.showinfo("Info", "Zaznacz tylko jeden rekord.")
            return

        kod = next(iter(self.checked_codes))
        item = next((p for p in self.products if p.get("kod") == kod), None)

        if not item:
            messagebox.showerror("Błąd", "Nie znaleziono produktu.")
            return

        def on_save(_):
            save_products(self.products)
            self.load_tree()

        EditProductDialog(self.root, item, self.categories, on_save)

    # ---------------- DELETE PRODUCTS
    def delete_checked(self):
        if not self.checked_codes:
            messagebox.showinfo("Info", "Zaznacz rekordy do usunięcia.")
            return

        if not messagebox.askyesno("Potwierdź", "Usunąć zaznaczone?"):
            return

        make_backup(self.products)

        self.products = [
            p for p in self.products
            if p.get("kod") not in self.checked_codes
        ]

        self.checked_codes.clear()
        save_products(self.products, do_backup=False)
        self.load_tree()

    # ---------------- CLEAR ALL
    def clear_all(self):
        if not self.products:
            messagebox.showinfo("Info", "Brak produktów.")
            return

        if not messagebox.askyesno("Potwierdź", "Usunąć WSZYSTKO?"):
            return

        make_backup(self.products)

        self.products.clear()
        self.checked_codes.clear()
        save_products(self.products, do_backup=False)
        self.load_tree()

    # ---------------- CATEGORY REFRESH
    def refresh_categories_from_products(self):
        cats = set(self.categories)
        for p in self.products:
            if p.get("kategoria"):
                cats.add(p["kategoria"])

        new = sorted(cats, key=str.lower)
        if new != self.categories:
            self.categories = new
            save_categories(new)
            self.category_combo["values"] = new

    # ---------------- DUPLICATES
    def _dup_mode_for_session(self):
        if self.import_dup_mode is None:
            self.import_dup_mode = ask_duplicate_mode_once()
        return self.import_dup_mode

    # ---------------- TSV IMPORT
    def add_products_bulk(self):
        block = self.input_text.get("1.0", tk.END)
        chosen_cat = self.category_var.get().strip()

        if not chosen_cat:
            messagebox.showerror("Błąd", "Wybierz kategorię.")
            return

        ok, bad = parse_lines_block(block, max_lines=100)
        if bad and bad[0][0] == "LIMIT":
            messagebox.showerror("Błąd", bad[0][1])
            return

        existing = {p["kod"]: p for p in self.products}
        self.import_dup_mode = None

        added = 0
        updated = 0
        skipped = 0

        for kod, nazwa, netto, _ in ok:
            if kod in existing:
                mode = self._dup_mode_for_session()
                if mode == "cancel":
                    break
                if mode == "skip":
                    skipped += 1
                    continue

                item = existing[kod]
                item["nazwa"] = nazwa
                item["cena"] = round(float(netto), 2)
                item["kategoria"] = chosen_cat
                updated += 1
            else:
                self.products.append({
                    "seq": self._new_seq(),
                    "kod": kod,
                    "nazwa": nazwa,
                    "cena": round(float(netto), 2),
                    "kategoria": chosen_cat,
                })
                existing[kod] = self.products[-1]
                added += 1

        if added or updated:
            make_backup(self.products)
            save_products(self.products, do_backup=False)
            self.refresh_categories_from_products()

        self.load_tree()

        if added:
            self.input_text.delete("1.0", tk.END)

        if bad or skipped:
            msg = [
                f"Dodano: {added}",
                f"Zaktualizowano: {updated}",
                f"Pominięto: {skipped}",
            ]
            if bad:
                msg.append("Nie sparsowano:")
                for i, ln in bad:
                    msg.append(f"  - linia {i}: {ln}")
            messagebox.showwarning("Częściowy sukces", "\n".join(msg))
        else:
            messagebox.showinfo("OK", f"Dodano: {added}, Zaktualizowano: {updated}")

    # ---------------- CSV IMPORT
    def open_csv_file(self):
        path = filedialog.askopenfilename(
            title="Otwórz CSV",
            filetypes=[("CSV", "*.csv"), ("Wszystkie pliki", "*.*")]
        )
        if not path:
            return

        try_encodings = ["utf-8-sig", "utf-8", "cp1250"]
        rows = None
        used_enc = None

        for enc in try_encodings:
            try:
                with open(path, "r", encoding=enc, newline="") as f:
                    sample = f.read(4096)
                    f.seek(0)

                    sniffer = csv.Sniffer()

                    try:
                        dialect = sniffer.sniff(sample, delimiters=";,|")
                    except Exception:
                        class Default(csv.excel):
                            delimiter = ";"
                        dialect = Default()

                    has_header = sniffer.has_header(sample)
                    f.seek(0)
                    rows = list(csv.reader(f, dialect))
                    used_enc = enc
                    break
            except Exception:
                continue

        if not rows:
            messagebox.showerror("Błąd", "Nie można odczytać CSV.")
            return

        # detect header
        sniffer = csv.Sniffer()
        try:
            header_present = sniffer.has_header(
                "\n".join(r[0] for r in rows[:10])
            )
        except Exception:
            header_present = True

        if header_present:
            headers = [h.strip() for h in rows[0]]
            data_rows = rows[1:]
        else:
            max_len = max(len(r) for r in rows)
            headers = [f"col{i+1}" for i in range(max_len)]
            data_rows = [r + [""] * (max_len - len(r)) for r in rows]

        headers_norm = [h.lower().strip() for h in headers]

        c_code, c_name, c_price, c_cat = self._pick_cols_from_headers(headers_norm)
        if not (c_code and c_name and c_price):
            messagebox.showerror(
                "Błąd",
                "Brak wymaganych kolumn (kod/nazwa/cena)."
            )
            return

        idx = {headers_norm[i]: i for i in range(len(headers_norm))}
        i_code = idx[c_code]
        i_name = idx[c_name]
        i_price = idx[c_price]
        i_cat = idx.get(c_cat)

        existing = {p["kod"]: p for p in self.products}
        self.import_dup_mode = None

        added = 0
        updated = 0
        skipped = 0

        for row in data_rows:
            try:
                kod = str(row[i_code]).strip()
                nazwa = str(row[i_name]).strip()
                cena = parse_price(row[i_price])
                kat = str(row[i_cat]).strip() if i_cat is not None else ""
            except Exception:
                continue

            if not kod or not nazwa or cena is None:
                continue

            if kod in existing:
                mode = self._dup_mode_for_session()
                if mode == "cancel":
                    break
                if mode == "skip":
                    skipped += 1
                    continue

                item = existing[kod]
                item["nazwa"] = nazwa
                item["cena"] = round(float(cena), 2)
                if kat:
                    item["kategoria"] = kat
                updated += 1

            else:
                self.products.append({
                    "seq": self._new_seq(),
                    "kod": kod,
                    "nazwa": nazwa,
                    "cena": round(float(cena), 2),
                    "kategoria": kat,
                })
                existing[kod] = self.products[-1]
                added += 1

        if added or updated:
            make_backup(self.products)
            save_products(self.products, do_backup=False)
            self.refresh_categories_from_products()

        self.load_tree()

        messagebox.showinfo(
            "Import CSV",
            f"Kodowanie: {used_enc}\nDodano: {added}\n"
            f"Zaktualizowano: {updated}\nPominięto duplikaty: {skipped}"
        )

    # ---------------- XLSX IMPORT
    def _ensure_pandas(self):
        try:
            import pandas as pd
            return True
        except ImportError:
            messagebox.showerror(
                "Brak biblioteki",
                "Do obsługi XLS/XLSX potrzebne są biblioteki:\n"
                "pandas, openpyxl, xlrd"
            )
            return False

    def _pick_cols_from_headers(self, headers):
        tpl = self.templates.get(self.active_template, {})
        base = self.templates.get("default", {})

        def syn(key):
            items = []
            items += tpl.get(key, [])
            items += base.get(key, [])
            out = []
            for x in items:
                x = x.lower().strip()
                if x and x not in out:
                    out.append(x)
            return out

        def pick(lst):
            for c in lst:
                if c in headers:
                    return c
            return None

        return (
            pick(syn("kod")),
            pick(syn("nazwa")),
            pick(syn("cena")),
            pick(syn("kategoria")),
        )

    def open_xlsx_file(self):
        if not self._ensure_pandas():
            return
        import pandas as pd

        path = filedialog.askopenfilename(
            title="Otwórz XLSX/XLS",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if not path:
            return

        try:
            if path.lower().endswith(".xlsx"):
                df = pd.read_excel(path, engine="openpyxl")
            else:
                df = pd.read_excel(path, engine="xlrd")
        except Exception as e:
            messagebox.showerror("Błąd", f"Nie można otworzyć pliku:\n{e}")
            return

        if df.empty:
            messagebox.showwarning("Uwaga", "Arkusz jest pusty.")
            return

        df.columns = [str(c).lower().strip() for c in df.columns]
        cols = list(df.columns)

        c_code, c_name, c_price, c_cat = self._pick_cols_from_headers(cols)
        if not (c_code and c_name and c_price):
            messagebox.showerror(
                "Błąd",
                "Nie znaleziono wymaganych kolumn (kod/nazwa/cena)."
            )
            return

        if c_cat is None:
            chosen = self.category_var.get().strip()
            if not chosen:
                messagebox.showerror(
                    "Brak kategorii",
                    "W arkuszu brak kolumny 'kategoria', a w formularzu nie wybrano kategorii."
                )
                return
        else:
            chosen = None

        existing = {p["kod"]: p for p in self.products}
        self.import_dup_mode = None

        added = 0
        updated = 0
        skipped = 0

        for _, row in df.iterrows():
            kod = str(row[c_code]).strip()
            nazwa = str(row[c_name]).strip()
            cena = parse_price(row[c_price])
            kat = str(row[c_cat]).strip() if c_cat and not pd.isna(row[c_cat]) else chosen

            if not kod or not nazwa or cena is None:
                continue

            if kod in existing:
                mode = self._dup_mode_for_session()
                if mode == "cancel":
                    break
                if mode == "skip":
                    skipped += 1
                    continue

                item = existing[kod]
                item["nazwa"] = nazwa
                item["cena"] = round(float(cena), 2)
                if kat:
                    item["kategoria"] = kat
                updated += 1
            else:
                self.products.append({
                    "seq": self._new_seq(),
                    "kod": kod,
                    "nazwa": nazwa,
                    "cena": round(float(cena), 2),
                    "kategoria": kat,
                })
                existing[kod] = self.products[-1]
                added += 1

        if added or updated:
            make_backup(self.products)
            save_products(self.products, do_backup=False)
            self.refresh_categories_from_products()

        self.load_tree()

        messagebox.showinfo(
            "Import XLSX",
            f"Dodano: {added}\nZaktualizowano: {updated}\nPominięto: {skipped}"
        )

    # ---------------- JSON IMPORT/EXPORT
    def open_json_file(self):
        path = filedialog.askopenfilename(
            title="Otwórz JSON",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")]
        )
        if not path:
            return

        data = load_products_from_file(path)
        if not isinstance(data, list):
            messagebox.showerror("Błąd", "Nieprawidłowy format JSON.")
            return

        make_backup(self.products)

        self.products = data
        self._ensure_seq()

        save_products(self.products, do_backup=False)
        self.refresh_categories_from_products()
        self.load_tree()

        messagebox.showinfo("OK", f"Wczytano {len(self.products)} produktów.")

    def save_json_file(self):
        path = filedialog.asksaveasfilename(
            title="Zapisz JSON",
            defaultextension=".json",
            filetypes=[("JSON", "*.json")]
        )
        if not path:
            return

        save_products_to_file(self.products, path)
        messagebox.showinfo("OK", f"Zapisano JSON:\n{path}")

    # ---------------- BACKUP RESTORE
    def restore_from_backup(self):
        files = list_backups()
        if not files:
            messagebox.showinfo("Backup", "Brak kopii zapasowych.")
            return

        top = tk.Toplevel(self.root)
        top.title("Przywracanie kopii zapasowej")
        top.geometry("640x400")
        top.configure(bg="#f3f3f3")

        tk.Label(top, text="Wybierz kopię:", bg="#f3f3f3").pack(anchor="w", padx=10, pady=10)

        lb = tk.Listbox(top, height=14)
        lb.pack(fill="both", expand=True, padx=10, pady=5)

        for f in files:
            ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(f)))
            lb.insert(tk.END, f"{os.path.basename(f)}   ({ts})")

        btns = tk.Frame(top, bg="#f3f3f3")
        btns.pack(fill="x", padx=10, pady=10)

        def selected():
            s = lb.curselection()
            return files[s[0]] if s else None

        def do_restore():
            path = selected()
            if not path:
                messagebox.showinfo("Info", "Wybierz plik.")
                return

            data = load_products_from_file(path)
            if not isinstance(data, list):
                messagebox.showerror("Błąd", "Nieprawidłowy plik.")
                return

            if not messagebox.askyesno("Potwierdź", "Przywrócić tę kopię?"):
                return

            make_backup(self.products)

            self.products = data
            self._ensure_seq()

            save_products(self.products, do_backup=False)
            self.refresh_categories_from_products()
            self.load_tree()

            top.destroy()
            messagebox.showinfo("OK", "Przywrócono kopię.")

        tk.Button(btns, text="Przywróć", command=do_restore).pack(side="right", padx=5)
        tk.Button(btns, text="Zamknij", command=top.destroy).pack(side="right", padx=5)

    # ---------------- UI STUBS
    def save_xlsx_file(self):
        messagebox.showinfo("Info", "Zapis XLSX: funkcja niezaimplementowana.")

    def export_csv(self):
        messagebox.showinfo("Info", "Eksport CSV: funkcja niezaimplementowana.")

    def open_templates_dialog(self):
        messagebox.showinfo("Info", "Edytor szablonów kolumn: jeszcze niezaimplementowany.")

    def show_about(self):
        messagebox.showinfo(
            "O programie",
            f"{APP_NAME} v{APP_VERSION}\n© {APP_AUTHOR}\n{APP_WEBSITE}\n{APP_GITHUB}"
        )

    # ---------------- CATEGORY MANAGER
    def open_category_manager(self):
        def on_save(new_list):
            self.categories = sorted(new_list, key=str.lower)
            save_categories(self.categories)
            self.category_combo["values"] = self.categories

        CategoryManagerDialog(self.root, self.categories, on_save)