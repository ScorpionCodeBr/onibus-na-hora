"""Convert simple spreadsheet templates (CSV files a city-hall clerk can
fill in any spreadsheet program) into a valid GTFS zip.

Input folder: agency.csv, stops.csv, routes.csv, calendar.csv, trips.csv,
stop_times.csv (see examples/cidade-ficticia). Optional inputs:
calendar_dates.csv, fare_attributes.csv, fare_rules.csv and
shapes.csv — when a city fills them in, they are converted too.
shapes.csv is a simple list of map points (one row per point, in travel
order) that describes the line a route draws on the map; trips.csv may
carry a shape_id column linking each trip to its shape. Output: a GTFS
feed zip with the corresponding .txt files plus a generated feed_info.txt.
"""

import csv
import io
import zipfile
from datetime import date
from pathlib import Path

from . import __version__

REQUIRED_INPUTS = ["agency", "stops", "routes", "calendar", "trips", "stop_times"]
OPTIONAL_INPUTS = ["calendar_dates", "fare_attributes", "fare_rules",
                   "shapes"]

# Columns kept (and their order) for each GTFS table.
COLUMNS = {
    "agency": ["agency_id", "agency_name", "agency_url", "agency_timezone",
               "agency_lang", "agency_phone"],
    "stops": ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_desc",
               "zone_id"],
    "routes": ["route_id", "agency_id", "route_short_name", "route_long_name",
               "route_type", "route_desc"],
    "calendar": ["service_id", "monday", "tuesday", "wednesday", "thursday",
                 "friday", "saturday", "sunday", "start_date", "end_date"],
    "trips": ["route_id", "service_id", "trip_id", "trip_headsign",
              "direction_id", "shape_id"],
    "stop_times": ["trip_id", "arrival_time", "departure_time", "stop_id",
                   "stop_sequence"],
    "calendar_dates": ["service_id", "date", "exception_type"],
    "feed_info": ["feed_publisher_name", "feed_publisher_url", "feed_lang",
                  "feed_start_date", "feed_end_date", "feed_version"],
    "fare_attributes": ["fare_id", "price", "currency_type",
                        "payment_method", "transfers", "agency_id",
                        "transfer_duration"],
    "fare_rules": ["fare_id", "route_id", "origin_id", "destination_id",
                   "contains_id"],
    "shapes": ["shape_id", "shape_pt_lat", "shape_pt_lon",
               "shape_pt_sequence", "shape_dist_traveled"],
}


def _read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return [dict(r) for r in csv.DictReader(fh)]


def _render(rows, columns):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore",
                            lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({c: (row.get(c) or "").strip() for c in columns})
    return buf.getvalue()


def convert(input_dir, out_zip, publisher_name="Municipio",
            publisher_url="", lang="pt"):
    """Convert a template folder into a GTFS zip. Returns a summary dict."""
    input_dir = Path(input_dir)
    missing = [t for t in REQUIRED_INPUTS
               if not (input_dir / f"{t}.csv").exists()]
    if missing:
        raise FileNotFoundError(
            "missing template files: " + ", ".join(m + ".csv" for m in missing))

    tables = {}
    for table in REQUIRED_INPUTS + OPTIONAL_INPUTS:
        path = input_dir / f"{table}.csv"
        if path.exists():
            tables[table] = _read_csv(path)

    today = date.today().strftime("%Y%m%d")
    tables["feed_info"] = [{
        "feed_publisher_name": publisher_name,
        "feed_publisher_url": publisher_url,
        "feed_lang": lang,
        "feed_start_date": min(
            (r["start_date"] for r in tables["calendar"] if r.get("start_date")),
            default=today),
        "feed_end_date": max(
            (r["end_date"] for r in tables["calendar"] if r.get("end_date")),
            default=today),
        "feed_version": f"onibus-na-hora-{__version__}-{today}",
    }]

    out_zip = Path(out_zip)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for table, rows in tables.items():
            zf.writestr(table + ".txt", _render(rows, COLUMNS[table]))
    return {"output": str(out_zip),
            "counts": {t: len(r) for t, r in tables.items()}}
