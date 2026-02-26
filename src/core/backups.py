# -*- coding: utf-8 -*-
import os
import time
import glob
import json
from tkinter import messagebox

BACKUP_DIR = "backups"
MAX_BACKUPS = 20


def ensure_dir(path: str):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def timestamp() -> str:
    return time.strftime("%Y-%m-%d-%H-%M-%S")


def make_backup(products):
    try:
        ensure_dir(BACKUP_DIR)
        fname = os.path.join(BACKUP_DIR, f"produkty-{timestamp()}.json")
        with open(fname, "w", encoding="utf-8") as f:
            json.dump(products, f, ensure_ascii=False, indent=4)
        files = sorted(
            glob.glob(os.path.join(BACKUP_DIR, "produkty-*.json")),
            key=os.path.getmtime,
            reverse=True,
        )
        for old in files[MAX_BACKUPS:]:
            try:
                os.remove(old)
            except Exception:
                pass
    except Exception as e:
        messagebox.showwarning("Backup", f"Nie udało się wykonać kopii:\n{e}")


def list_backups():
    return sorted(
        glob.glob(os.path.join(BACKUP_DIR, "produkty-*.json")),
        key=os.path.getmtime,
        reverse=True,
    )