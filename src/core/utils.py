# -*- coding: utf-8 -*-
import re
import os
import sys

# -------------------- zasoby (PyInstaller) --------------------


def resource_path(relative_path: str) -> str:
    """Zwraca ścieżkę do zasobu, działa także w exe PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base_path, relative_path)


# -------------------- parsowanie cen --------------------
CURRENCY_RE = re.compile(r"([-+]?\d+[ \u00A0]?\d*(?:[.,]\d{1,2})?)")


def parse_price(t):
    if t is None:
        return None
    s = str(t).replace("PLN", "").replace("zł", "").strip()
    m = CURRENCY_RE.search(s)
    if not m:
        return None
    n = m.group().replace(" ", "").replace(",", ".")
    try:
        return float(n)
    except Exception:
        return None


# -------------------- TSV parser --------------------
def parse_line_tsv(line):
    p = [x.strip() for x in line.split("\t")]
    if len(p) == 5:
        kod = p[1]
        nazwa = p[2]
        cena = parse_price(p[4])
        return (kod, nazwa, cena, None) if kod and nazwa and cena else None

    if len(p) >= 7:
        kod = p[1]
        nazwa = p[2]
        netto = parse_price(p[4])
        vat = parse_price(p[5])
        brutto = parse_price(p[6])
        if netto is None and brutto and vat:
            netto = brutto / (1 + vat / 100)
        return (kod, nazwa, netto, None) if kod and nazwa and netto else None

    return None


def parse_lines_block(block, max_lines=100):
    lines = [l for l in block.splitlines() if l.strip()]
    if len(lines) == 0:
        return [], []
    if len(lines) > max_lines:
        return [], [("LIMIT", f"Za dużo wierszy: {len(lines)} (max {max_lines})")]

    ok, bad = [], []
    for i, ln in enumerate(lines, 1):
        r = parse_line_tsv(ln)
        (ok if r else bad).append(r if r else (i, ln))
    return ok, bad