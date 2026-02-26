# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import messagebox


class CategoryManagerDialog(tk.Toplevel):
    def __init__(self, master, categories, on_save):
        super().__init__(master)
        self.title("Zarządzanie kategoriami")
        self.geometry("420x360")
        self.configure(bg="#f3f3f3")

        self.categories = list(categories)
        self.on_save = on_save

        frame = tk.Frame(self, bg="#f3f3f3")
        frame.pack(fill="both", expand=True, padx=12, pady=12)

        self.lb = tk.Listbox(frame, height=12)
        self.lb.pack(fill="both", expand=True, pady=6)

        for c in self.categories:
            self.lb.insert(tk.END, c)

        btns = tk.Frame(frame, bg="#f3f3f3")
        btns.pack(fill="x", pady=6)

        tk.Button(btns, text="Dodaj", command=self.add_category).pack(side="left", padx=4)
        tk.Button(btns, text="Usuń", command=self.delete_selected).pack(side="left", padx=4)

        bottom = tk.Frame(self, bg="#f3f3f3")
        bottom.pack(fill="x", padx=12, pady=(0, 12))

        tk.Button(bottom, text="Zapisz", command=self.save).pack(side="right", padx=5)
        tk.Button(bottom, text="Zamknij", command=self.destroy).pack(side="right", padx=5)

    def add_category(self):
        name = tk.simpledialog.askstring("Nowa kategoria", "Podaj nazwę kategorii:", parent=self)
        if name:
            name = name.strip()
            if name and name not in self.categories:
                self.categories.append(name)
                self.lb.insert(tk.END, name)
            else:
                messagebox.showwarning("Uwaga", "Taka kategoria już istnieje.")

    def delete_selected(self):
        sel = self.lb.curselection()
        if not sel:
            return
        idx = sel[0]
        name = self.lb.get(idx)
        if messagebox.askyesno("Potwierdź", f"Usunąć kategorię:\n{name}?"):
            self.lb.delete(idx)
            self.categories.remove(name)

    def save(self):
        if self.on_save:
            self.on_save(self.categories)
        self.destroy()