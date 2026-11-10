from __future__ import annotations

import csv
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name("dataset.tsv")


def load_dataset(path=DEFAULT_PATH) -> list:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for r in rows:
        r["id"] = int(r["id"])
    return rows
