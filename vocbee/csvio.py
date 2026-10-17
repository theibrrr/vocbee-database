"""CSV files meant to be edited by hand in Excel.

Excel with a Turkish (or most European) locale uses ';' as the list separator:
a comma-separated file opens as one column and re-saving it breaks fields that
contain commas or semicolons. So we write ';'-separated, every field quoted,
UTF-8 with BOM, and on reading we detect the delimiter."""

from __future__ import annotations

import csv
from pathlib import Path

DELIMITER = ";"


def writer(f):
    return csv.writer(f, delimiter=DELIMITER, quoting=csv.QUOTE_ALL)


def read_dicts(path: str | Path) -> list[dict]:
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1254")  # Excel "CSV" without UTF-8 on Turkish Windows
    first = text.splitlines()[0] if text else ""
    delim = ";" if first.count(";") >= first.count(",") else ","
    return list(csv.DictReader(text.splitlines(), delimiter=delim))
