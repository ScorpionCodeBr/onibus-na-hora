"""Shared GTFS reading helpers (folder of .txt/.csv or a .zip feed)."""

import csv
import io
import zipfile
from pathlib import Path

TABLES = ["agency", "stops", "routes", "trips", "stop_times", "calendar",
          "calendar_dates", "feed_info", "fare_attributes", "fare_rules",
          "shapes"]


def _parse(text):
    reader = csv.DictReader(io.StringIO(text))
    return [dict(row) for row in reader]


def read_feed(source):
    """Return {table_name: [row, ...]} from a zip file or a folder."""
    source = Path(source)
    tables = {}
    if source.is_file() and source.suffix == ".zip":
        with zipfile.ZipFile(source) as zf:
            names = {n.split("/")[-1]: n for n in zf.namelist()}
            for table in TABLES:
                for ext in (".txt", ".csv"):
                    key = table + ext
                    if key in names:
                        tables[table] = _parse(zf.read(names[key]).decode("utf-8-sig"))
                        break
    else:
        for table in TABLES:
            for ext in (".txt", ".csv"):
                path = source / (table + ext)
                if path.exists():
                    tables[table] = _parse(path.read_text(encoding="utf-8-sig"))
                    break
    return tables


def parse_gtfs_time(value):
    """'25:10:00' -> seconds since service-day midnight (may exceed 86400)."""
    parts = str(value).strip().split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"invalid time: {value!r}")
    h = int(parts[0]); m = int(parts[1]); s = int(parts[2]) if len(parts) == 3 else 0
    if m >= 60 or s >= 60 or h < 0:
        raise ValueError(f"invalid time: {value!r}")
    return h * 3600 + m * 60 + s


def format_gtfs_time(seconds):
    seconds = int(seconds) % 86400
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"
