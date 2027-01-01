"""GTFS structural validator with plain-language reports.

Every finding is an Issue(level, code, message) where the message is
written for a non-technical clerk: what is wrong, where, and how to fix it.
"""

from collections import Counter, namedtuple
from datetime import datetime

from .gtfsio import parse_gtfs_time, read_feed

Issue = namedtuple("Issue", ["level", "code", "message"])

REQUIRED_FILES = ["agency", "stops", "routes", "trips", "stop_times"]
REQUIRED_FIELDS = {
    "agency": ["agency_name", "agency_url", "agency_timezone"],
    "stops": ["stop_id", "stop_name", "stop_lat", "stop_lon"],
    "routes": ["route_id", "route_type"],
    "trips": ["route_id", "service_id", "trip_id"],
    "stop_times": ["trip_id", "arrival_time", "departure_time", "stop_id",
                   "stop_sequence"],
    "calendar": ["service_id", "monday", "tuesday", "wednesday", "thursday",
                 "friday", "saturday", "sunday", "start_date", "end_date"],
    "calendar_dates": ["service_id", "date", "exception_type"],
    "fare_attributes": ["fare_id", "price", "currency_type",
                        "payment_method"],
    "fare_rules": ["fare_id"],
    "shapes": ["shape_id", "shape_pt_lat", "shape_pt_lon",
               "shape_pt_sequence"],
}


def _dup_check(rows, field, table, issues):
    counts = Counter(r.get(field, "") for r in rows)
    for value, n in counts.items():
        if value and n > 1:
            issues.append(Issue(
                "error", "duplicate_id",
                f"{table}: the code '{value}' in column {field} appears "
                f"{n} times. Each code must be unique — rename the duplicates."))


def validate(source):
    tables = read_feed(source)
    issues = []

    for name in REQUIRED_FILES:
        if name not in tables:
            issues.append(Issue(
                "error", "missing_file",
                f"The file {name}.txt is missing. A GTFS feed must contain "
                f"it — check that the converter ran on all templates."))
    if "calendar" not in tables and "calendar_dates" not in tables:
        issues.append(Issue(
            "error", "missing_file",
            "Neither calendar.txt nor calendar_dates.txt exists. Without "
            "one of them, no app can tell on which days the buses run."))
    if any(i.code == "missing_file" for i in issues):
        return issues

    for table, fields in REQUIRED_FIELDS.items():
        if table not in tables:
            continue
        for row in tables[table]:
            for field in fields:
                if not (row.get(field) or "").strip():
                    issues.append(Issue(
                        "error", "empty_field",
                        f"{table}: a row has an empty {field}. Fill it in "
                        f"the spreadsheet and convert again. Row: "
                        f"{ {k: v for k, v in row.items() if v} }"))
                    break

    _dup_check(tables.get("stops", []), "stop_id", "stops", issues)
    _dup_check(tables.get("routes", []), "route_id", "routes", issues)
    _dup_check(tables.get("trips", []), "trip_id", "trips", issues)
    _dup_check(tables.get("calendar", []), "service_id", "calendar", issues)
    _dup_check(tables.get("fare_attributes", []), "fare_id",
               "fare_attributes", issues)

    stop_ids = {r["stop_id"] for r in tables["stops"]}
    route_ids = {r["route_id"] for r in tables["routes"]}
    trip_ids = {r["trip_id"] for r in tables["trips"]}
    shape_ids = {r["shape_id"] for r in tables.get("shapes", [])
                 if r.get("shape_id")}
    service_ids = ({r["service_id"] for r in tables.get("calendar", [])}
                   | {r["service_id"] for r in tables.get("calendar_dates", [])})

    for row in tables["trips"]:
        if row["route_id"] not in route_ids:
            issues.append(Issue(
                "error", "unknown_route",
                f"trips: trip '{row['trip_id']}' refers to route "
                f"'{row['route_id']}', which does not exist in routes. "
                f"Add the route or correct the code."))
        shape_ref = (row.get("shape_id") or "").strip()
        if shape_ref and shape_ref not in shape_ids:
            issues.append(Issue(
                "error", "unknown_shape",
                f"trips: trip '{row['trip_id']}' refers to shape "
                f"'{shape_ref}', which does not exist in shapes. Add the "
                f"shape points to the shapes spreadsheet or correct the "
                f"code."))
        if row["service_id"] not in service_ids:
            issues.append(Issue(
                "error", "unknown_service",
                f"trips: trip '{row['trip_id']}' refers to service "
                f"'{row['service_id']}', which does not exist in calendar. "
                f"Add the service calendar or correct the code."))

    by_trip = {}
    for row in tables["stop_times"]:
        by_trip.setdefault(row["trip_id"], []).append(row)
        if row["stop_id"] not in stop_ids:
            issues.append(Issue(
                "error", "unknown_stop",
                f"stop_times: trip '{row['trip_id']}' stops at "
                f"'{row['stop_id']}', which does not exist in stops. Add "
                f"the stop to the stops spreadsheet or correct the code."))
        if row["trip_id"] not in trip_ids:
            issues.append(Issue(
                "error", "unknown_trip",
                f"stop_times: times were given for trip '{row['trip_id']}', "
                f"which does not exist in trips. Add the trip or remove "
                f"these rows."))

    for trip_id, rows in by_trip.items():
        try:
            seqs = [int(r["stop_sequence"]) for r in rows]
        except ValueError:
            issues.append(Issue(
                "error", "bad_sequence",
                f"stop_times: trip '{trip_id}' has a stop_sequence that is "
                f"not a whole number. Use 1, 2, 3... in travel order."))
            continue
        if len(set(seqs)) != len(seqs):
            issues.append(Issue(
                "error", "duplicate_sequence",
                f"stop_times: trip '{trip_id}' repeats a stop_sequence "
                f"number. Each stop of a trip needs its own number."))
        ordered = sorted(rows, key=lambda r: int(r["stop_sequence"]))
        last = -1
        for row in ordered:
            for field in ("arrival_time", "departure_time"):
                try:
                    secs = parse_gtfs_time(row[field])
                except (ValueError, IndexError):
                    issues.append(Issue(
                        "error", "bad_time",
                        f"stop_times: trip '{trip_id}' has {field} "
                        f"'{row[field]}', which is not a valid time. Use "
                        f"HH:MM:SS (hours above 24 are allowed after "
                        f"midnight, e.g. 25:10:00)."))
                    secs = last
                if secs < last:
                    issues.append(Issue(
                        "error", "time_goes_backwards",
                        f"stop_times: on trip '{trip_id}', the time at stop "
                        f"'{row['stop_id']}' ({row[field]}) is earlier than "
                        f"the previous stop. Times must always move "
                        f"forward along the trip — check for a typo."))
                last = max(last, secs)

    for row in tables["stops"]:
        try:
            lat, lon = float(row["stop_lat"]), float(row["stop_lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except ValueError:
            issues.append(Issue(
                "error", "bad_coordinates",
                f"stops: stop '{row['stop_id']}' has invalid coordinates "
                f"({row['stop_lat']}, {row['stop_lon']}). Copy them from a "
                f"map, with a dot as decimal separator."))

    for row in tables.get("calendar", []):
        try:
            start = datetime.strptime(row["start_date"], "%Y%m%d")
            end = datetime.strptime(row["end_date"], "%Y%m%d")
            if end < start:
                issues.append(Issue(
                    "error", "calendar_inverted",
                    f"calendar: service '{row['service_id']}' ends "
                    f"({row['end_date']}) before it starts "
                    f"({row['start_date']}). Swap or correct the dates."))
        except ValueError:
            issues.append(Issue(
                "error", "bad_date",
                f"calendar: service '{row['service_id']}' has a date that "
                f"is not in YYYYMMDD format (e.g. 20270104)."))
        if not any((row.get(d) or "").strip() == "1" for d in
                   ("monday", "tuesday", "wednesday", "thursday", "friday",
                    "saturday", "sunday")):
            issues.append(Issue(
                "warning", "service_never_runs",
                f"calendar: service '{row['service_id']}' has 0 on every "
                f"weekday, so it never runs. Mark at least one day with 1."))

    # ---- fares (optional tables: checked only when present) ----
    agency_ids = {r.get("agency_id", "") for r in tables.get("agency", [])
                  if r.get("agency_id")}
    fare_ids = {r["fare_id"] for r in tables.get("fare_attributes", [])
                if r.get("fare_id")}
    zone_ids = {r["zone_id"] for r in tables["stops"] if r.get("zone_id")}

    for row in tables.get("fare_attributes", []):
        fid = row.get("fare_id", "?")
        try:
            price = float(row["price"])
            if price < 0:
                raise ValueError
        except (ValueError, KeyError):
            issues.append(Issue(
                "error", "bad_fare_price",
                f"fare_attributes: fare '{fid}' has price "
                f"'{row.get('price', '')}', which is not a valid amount. "
                f"Write the price with a dot as decimal separator and "
                f"never negative, e.g. 4.50."))
        currency = (row.get("currency_type") or "").strip()
        if not (len(currency) == 3 and currency.isalpha()
                and currency == currency.upper()):
            issues.append(Issue(
                "error", "bad_currency",
                f"fare_attributes: fare '{fid}' has currency_type "
                f"'{currency}'. Use the 3-letter code of the currency, "
                f"e.g. BRL for Brazilian reais."))
        if (row.get("payment_method") or "").strip() not in ("0", "1"):
            issues.append(Issue(
                "error", "bad_payment_method",
                f"fare_attributes: fare '{fid}' has payment_method "
                f"'{row.get('payment_method', '')}'. Use 0 when the "
                f"passenger pays on board, or 1 when the fare is paid "
                f"before boarding."))
        transfers = (row.get("transfers") or "").strip()
        if transfers not in ("", "0", "1", "2"):
            issues.append(Issue(
                "error", "bad_transfers",
                f"fare_attributes: fare '{fid}' has transfers "
                f"'{transfers}'. Leave it empty for unlimited transfers, "
                f"or use 0 (no transfer), 1 (one transfer) or 2 (two "
                f"transfers)."))
        duration = (row.get("transfer_duration") or "").strip()
        if duration:
            try:
                if int(duration) < 0:
                    raise ValueError
            except ValueError:
                issues.append(Issue(
                    "error", "bad_transfer_duration",
                    f"fare_attributes: fare '{fid}' has "
                    f"transfer_duration '{duration}'. Write the number "
                    f"of seconds a transfer stays valid, e.g. 7200 for "
                    f"two hours, or leave it empty."))
        agency = (row.get("agency_id") or "").strip()
        if agency and agency_ids and agency not in agency_ids:
            issues.append(Issue(
                "error", "unknown_agency",
                f"fare_attributes: fare '{fid}' refers to agency "
                f"'{agency}', which does not exist in agency. Add the "
                f"agency or correct the code."))

    for row in tables.get("fare_rules", []):
        fid = row.get("fare_id", "?")
        if fid not in fare_ids:
            issues.append(Issue(
                "error", "unknown_fare",
                f"fare_rules: a rule refers to fare '{fid}', which does "
                f"not exist in fare_attributes. Add the fare there or "
                f"correct the code."))
        route = (row.get("route_id") or "").strip()
        if route and route not in route_ids:
            issues.append(Issue(
                "error", "unknown_route",
                f"fare_rules: the rule for fare '{fid}' refers to route "
                f"'{route}', which does not exist in routes. Add the "
                f"route or correct the code."))
        for field in ("origin_id", "destination_id", "contains_id"):
            zone = (row.get(field) or "").strip()
            if zone and zone not in zone_ids:
                issues.append(Issue(
                    "error", "unknown_zone",
                    f"fare_rules: the rule for fare '{fid}' uses "
                    f"{field} '{zone}', but no stop has that zone_id. "
                    f"Fill the zone_id column in stops or correct the "
                    f"code."))

    # ---- shapes (optional table: checked only when present) ----
    by_shape = {}
    for row in tables.get("shapes", []):
        by_shape.setdefault(row.get("shape_id", ""), []).append(row)
    for shape_id, rows in by_shape.items():
        label = shape_id or "?"
        if len(rows) < 2:
            issues.append(Issue(
                "warning", "shape_too_short",
                f"shapes: shape '{label}' has only {len(rows)} point(s). "
                f"A drawn route needs at least 2 map points — add the "
                f"points of the route, in travel order, to the shapes "
                f"spreadsheet."))
        seqs = []
        last_dist = None
        def _seq_key(r):
            try:
                return int(r.get("shape_pt_sequence", ""))
            except ValueError:
                return 0
        for row in sorted(rows, key=_seq_key):
            try:
                lat = float(row["shape_pt_lat"])
                lon = float(row["shape_pt_lon"])
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError
            except (ValueError, KeyError):
                issues.append(Issue(
                    "error", "bad_shape_coordinates",
                    f"shapes: shape '{label}' has a point with invalid "
                    f"coordinates ({row.get('shape_pt_lat', '')}, "
                    f"{row.get('shape_pt_lon', '')}). Copy them from a "
                    f"map, with a dot as decimal separator."))
            try:
                seqs.append(int(row["shape_pt_sequence"]))
            except (ValueError, KeyError):
                issues.append(Issue(
                    "error", "bad_shape_sequence",
                    f"shapes: shape '{label}' has a shape_pt_sequence "
                    f"'{row.get('shape_pt_sequence', '')}' that is not a "
                    f"whole number. Use 1, 2, 3... in the order the bus "
                    f"travels."))
            dist = (row.get("shape_dist_traveled") or "").strip()
            if dist:
                try:
                    dist_value = float(dist)
                    if dist_value < 0 or (last_dist is not None
                                          and dist_value < last_dist):
                        raise ValueError
                    last_dist = dist_value
                except ValueError:
                    issues.append(Issue(
                        "error", "bad_shape_dist",
                        f"shapes: shape '{label}' has "
                        f"shape_dist_traveled '{dist}'. Write the distance "
                        f"from the start of the route, never negative and "
                        f"never going backwards, or leave the column "
                        f"empty."))
        if len(seqs) != len(set(seqs)):
            issues.append(Issue(
                "error", "duplicate_shape_sequence",
                f"shapes: shape '{label}' repeats a shape_pt_sequence "
                f"number. Each point of a shape needs its own number, in "
                f"travel order."))

    return issues


def summarise(issues):
    errors = sum(1 for i in issues if i.level == "error")
    warnings = sum(1 for i in issues if i.level == "warning")
    return {"valid": errors == 0, "errors": errors, "warnings": warnings,
            "issues": [i._asdict() for i in issues]}
