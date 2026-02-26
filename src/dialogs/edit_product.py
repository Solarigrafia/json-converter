# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox


class EditProductDialog(tk.Toplevel):
    def __init__(self, master, item, categories, on_save):
        super().__init__(master)
        self.title(f"Edytuj: {item.get('kod', '')}")
        self.geometry("520x220")
        self.configure(bg="#f3f3f3")

        self.item = item
        self.categories = categories
        self.on_save = on_save

        frm = tk.Frame(self, bg="#f3f3f3")
        frm.pack(fill="both", expand=True, padx=12, pady=12)

        # --- nazwa
        tk.Label(frm, text="Nazwa:", bg="#f3f3f3", fg="#1a1a1a")\
            .grid(row=0, column=0, sticky="e", padx=5, pady=5)

        self.name_var = tk.StringVar(value=item.get("nazwa", ""))
        tk.Entry(frm, textvariable=self.name_var, width=50)\
            .grid(row=0, column=1, sticky="w", padx=5, pady=5)

        # --- cena
        tk.Label(frm, text="Cena netto:", bg="#f3f3f3", fg="#1a1a1a")\
            .grid(row=1, column=0, sticky="e", padx=5, pady=5)

        self.price_var = tk.StringVar(value=f"{item.get('cena', 0):.2f}")
        tk.Entry(frm, textvariable=self.price_var, width=20)\
            .grid(row=1, column=1, sticky="w", padx=5, pady=5)

        # --- kategoria
        tk.Label(frm, text="Kategoria:", bg="#f3f3f3", fg="#1a1a1a")\
            .grid(row=2, column=0, sticky="e", padx=5, pady=5)

        self.cat_var = tk.StringVar(value=item.get("kategoria", ""))

        self.cat_combo = ttk.Combobox(
            frm, textvariable=self.cat_var,
            values=self.categories, state="readonly", width=40
        )
        self.cat_combo.grid(row=2, column=1, sticky="w", padx=5, pady=5)

        # --- przyciski
        btns = tk.Frame(self, bg="#f3f3f3")
        btns.pack(fill="x", padx=12, pady=(0, 12))

        tk.Button(btns, text="Zapisz", command=self.save)\
            .pack(side="right", padx=5)
        tk.Button(btns, text="Anuluj", command=self.destroy)\
            .pack(side="right", padx=5)

        self.bind("<Return>", lambda e: self.save())

    def save(self):
        name = self.name_var.get().strip()
        price_raw = self.price_var.get().strip().replace(",", ".")
        cat = self.cat_var.get().strip()

        if not name:
            messagebox.showerror("Błąd", "Nazwa nie może być pusta.", parent=self)
            return

        try:
            price = float(price_raw)
        except ValueError:
            messagebox.showerror("Błąd", "Nieprawidłowa cena netto.", parent=self)
            return

        if not cat:
            messagebox.showerror("Błąd", "Wybierz kategorię.", parent=self)
            return

        # zapisz zmiany
        self.item["nazwa"] = name
        self.item["cena"] = round(price, 2)
        self.item["kategoria"] = cat

        if self.on_save:
            self.on_save(self.item)

        self.destroy()