"""
MXP Journal - Parser Service
Parse les exports CSV/TSV MT5 et futurs brokers.
"""

import re
from typing import List, Dict


def normalize_header(value: str) -> str:
    h = value.strip().lower()
    h = h.replace(" ", "_")
    h = h.replace("-", "_")
    h = h.replace(".", "")
    h = h.replace("/", "_")
    h = h.replace("(", "")
    h = h.replace(")", "")

    aliases = {
        "p_l": "profit",
        "pl": "profit",
        "pnl": "profit",
        "profit_loss": "profit",
        "gain": "profit",
        "profits": "profit",
        "lots": "volume",
    }

    return aliases.get(h, h)


def parse_mt5_csv(content: str) -> List[Dict[str, str]]:
    trades = []
    lines = content.strip().splitlines()
    header = None

    for line in lines:
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if "\t" in line:
            parts = [p.strip().strip('"') for p in line.split("\t")]
        elif ";" in line:
            parts = [p.strip().strip('"') for p in line.split(";")]
        else:
            parts = [p.strip().strip('"') for p in line.split(",")]

        if not parts or len(parts) < 2:
            continue

        if header is None:
            header = [normalize_header(h) for h in parts]
            continue

        if len(parts) < len(header):
            parts = parts + [""] * (len(header) - len(parts))

        trades.append(dict(zip(header, parts[:len(header)])))

    return trades


def safe_filename(filename: str) -> str:
    name = filename or "upload.csv"
    name = name.replace("\\", "_").replace("/", "_")
    name = re.sub(r"[^a-zA-Z0-9_.@-]", "_", name)
    return name[:180]
