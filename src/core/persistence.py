# -*- coding: utf-8 -*-
import json
import os
from tkinter import messagebox

PRODUCTS_FILE = "produkty.json"
CATEGORIES_FILE = "kategorie.json"
TEMPLATES_FILE = "column_templates.json"
SETTINGS_FILE = "settings.json"

# -------------------- load/save helpers --------------------


def load_products_from_file(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and "produkty" in data:
            return data["produkty"]
        if isinstance(data, list):
            return data
        return []
    except Exception as e:
        messagebox.showerror("Błąd", f"Problem z JSON:\n{e}")
        return []


def load_products():
    return load_products_from_file(PRODUCTS_FILE)


def save_products_to_file(products, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=4)


def save_products(products, do_backup=True):
    if do_backup:
        # lokalny import aby uniknąć zależności cyklicznych
        from .backups import make_backup
        make_backup(products)
    save_products_to_file(products, PRODUCTS_FILE)


def load_categories():
    if not os.path.exists(CATEGORIES_FILE):
        return []
    try:
        with open(CATEGORIES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_categories(categories):
    with open(CATEGORIES_FILE, "w", encoding="utf-8") as f:
        json.dump(categories, f, ensure_ascii=False, indent=4)


def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        return {}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(data):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def default_templates():
    return {
        "default": {
            "kod": ["kod", "sku", "symbol", "indeks", "index", "code"],
            "nazwa": ["nazwa", "name", "produkt", "product", "itemname"],
            "cena": ["cena netto", "netto", "cena", "price", "netprice"],
            "kategoria": ["kategoria", "category"],
        }
    }


def load_templates():
    if not os.path.exists(TEMPLATES_FILE):
        with open(TEMPLATES_FILE, "w", encoding="utf-8") as f:
            json.dump(default_templates(), f, ensure_ascii=False, indent=4)

    try:
        with open(TEMPLATES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else default_templates()
    except Exception:
        return default_templates()


def save_templates(t):
    with open(TEMPLATES_FILE, "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=4)