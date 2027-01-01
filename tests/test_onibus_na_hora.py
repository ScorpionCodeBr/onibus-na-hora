import csv
import io
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from onibus_na_hora.convert import convert
from onibus_na_hora.timetable import Timetable, generate_app
from onibus_na_hora.validate import summarise, validate

EXAMPLES = Path(__file__).resolve().parent.parent / "examples" / "cidade-ficticia"


@pytest.fixture(scope="module")
def feed_zip(tmp_path_factory):
    out = tmp_path_factory.mktemp("feed") / "gtfs.zip"
    convert(EXAMPLES, out, publisher_name="Vale do Rio Claro (ficticia)")
    return out


def read_table(zip_path, name):
    with zipfile.ZipFile(zip_path) as zf:
        return list(csv.DictReader(io.StringIO(zf.read(name).decode("utf-8"))))


# ---------- converter ----------

def test_convert_produces_all_required_files(feed_zip):
    with zipfile.ZipFile(feed_zip) as zf:
        names = set(zf.namelist())
    for required in ("agency.txt", "stops.txt", "routes.txt", "trips.txt",
                     "stop_times.txt", "calendar.txt", "feed_info.txt"):
        assert required in names


def test_convert_roundtrip_rows_match_templates(feed_zip):
    stops = read_table(feed_zip, "stops.txt")
    assert len(stops) == 6
    assert stops[0]["stop_id"] == "P01"
    with open(EXAMPLES / "stop_times.csv", encoding="utf-8") as fh:
        template_rows = list(csv.DictReader(fh))
    feed_rows = read_table(feed_zip, "stop_times.txt")
    assert len(feed_rows) == len(template_rows)
    assert feed_rows[10]["departure_time"] == "24:20:00"  # after-midnight kept


def test_convert_missing_template_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        convert(tmp_path, tmp_path / "x.zip")


# ---------- validator ----------

def test_example_feed_is_valid(feed_zip):
    summary = summarise(validate(feed_zip))
    assert summary["valid"], summary["issues"]
    assert summary["errors"] == 0


def _broken_feed(feed_zip, tmp_path, mutate):
    dest = tmp_path / "broken"
    with zipfile.ZipFile(feed_zip) as zf:
        zf.extractall(dest)
    mutate(dest)
    return dest


def test_validator_catches_missing_stop_reference(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "stop_times.txt"
        p.write_text(p.read_text().replace("P06", "P99"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert not summary["valid"]
    assert any(i["code"] == "unknown_stop" for i in summary["issues"])


def test_validator_catches_inverted_times(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "stop_times.txt"
        text = p.read_text().replace(
            "T02,07:07:00,07:07:00,P02,2", "T02,06:07:00,06:07:00,P02,2")
        p.write_text(text)
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "time_goes_backwards" for i in summary["issues"])


def test_validator_catches_duplicate_stop_ids(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "stops.txt"
        p.write_text(p.read_text() + "P01,Copia,-21.0,-48.0,\n")
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "duplicate_id" for i in summary["issues"])


def test_validator_catches_missing_file(feed_zip, tmp_path):
    def mutate(dest):
        (dest / "routes.txt").unlink()
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "missing_file" for i in summary["issues"])


# ---------- timetable ----------

def test_next_departure_weekday(feed_zip):
    tt = Timetable(feed_zip)
    deps = tt.next_departures("P01", datetime(2027, 1, 4, 5, 30))  # Monday
    assert deps[0]["departure"] == datetime(2027, 1, 4, 6, 0)
    assert deps[0]["route_short_name"] == "1"


def test_next_departure_after_midnight(feed_zip):
    tt = Timetable(feed_zip)
    # 00:00 on Tuesday: the 24:05 departure of Monday's service day (00:05).
    deps = tt.next_departures("P02", datetime(2027, 1, 5, 0, 0))
    assert deps[0]["departure"] == datetime(2027, 1, 5, 0, 5)
    assert deps[0]["trip_id"] == "T09"


def test_no_service_on_sunday(feed_zip):
    tt = Timetable(feed_zip)
    deps = tt.next_departures("P01", datetime(2027, 1, 3, 6, 0), limit=1)
    # Sunday has no service; first departure is Monday 06:00.
    assert deps[0]["departure"] == datetime(2027, 1, 4, 6, 0)


def test_calendar_dates_exception_removes_holiday_service(feed_zip):
    tt = Timetable(feed_zip)
    # 2027-01-01 is a Friday but SEMANA is removed by calendar_dates;
    # the next departure is the Saturday service at 08:00.
    deps = tt.next_departures("P01", datetime(2027, 1, 1, 5, 0), limit=1)
    assert deps[0]["departure"] == datetime(2027, 1, 2, 8, 0)


def test_saturday_reduced_service(feed_zip):
    tt = Timetable(feed_zip)
    deps = tt.next_departures("P01", datetime(2027, 1, 2, 6, 0), limit=5)
    assert deps[0]["departure"] == datetime(2027, 1, 2, 8, 0)
    saturday = [d for d in deps if d["departure"].date().isoformat() == "2027-01-02"]
    assert saturday and all(d["trip_id"] == "T05" for d in saturday)  # line 2 off Sat


# ---------- app generation ----------

def test_generate_app_embeds_feed_and_logic(feed_zip, tmp_path):
    out = tmp_path / "app" / "index.html"
    info = generate_app(feed_zip, out, lang="pt")
    html = out.read_text(encoding="utf-8")
    assert info["stops"] == 6 and info["trips"] == 5
    assert "Terminal Central" in html
    assert "nextDeps" in html  # client-side next-departure logic present
    assert "24:20:00" in html  # after-midnight trip embedded


# ---------- fares (C1) ----------

def test_convert_includes_fare_files(feed_zip):
    with zipfile.ZipFile(feed_zip) as zf:
        names = set(zf.namelist())
    assert "fare_attributes.txt" in names
    assert "fare_rules.txt" in names
    fares = read_table(feed_zip, "fare_attributes.txt")
    assert fares == [{"fare_id": "UNICA", "price": "4.50",
                      "currency_type": "BRL", "payment_method": "0",
                      "transfers": "1", "agency_id": "VMR1",
                      "transfer_duration": "7200"}]
    rules = read_table(feed_zip, "fare_rules.txt")
    assert [r["route_id"] for r in rules] == ["L1", "L2"]
    assert all(r["fare_id"] == "UNICA" for r in rules)


def test_fares_are_optional(tmp_path):
    src = tmp_path / "sem-tarifas"
    shutil.copytree(EXAMPLES, src)
    (src / "fare_attributes.csv").unlink()
    (src / "fare_rules.csv").unlink()
    out = tmp_path / "gtfs.zip"
    summary = convert(src, out)
    assert "fare_attributes" not in summary["counts"]
    assert summarise(validate(out))["valid"]


def test_validator_catches_unknown_fare_in_rules(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "fare_rules.txt"
        p.write_text(p.read_text().replace("UNICA", "INEXISTENTE"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "unknown_fare" for i in summary["issues"])


def test_validator_catches_bad_fare_price(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "fare_attributes.txt"
        p.write_text(p.read_text().replace("4.50", "-4,50"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "bad_fare_price" for i in summary["issues"])


def test_validator_catches_bad_payment_method(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "fare_attributes.txt"
        p.write_text(p.read_text().replace(",BRL,0,", ",BRL,9,"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "bad_payment_method" for i in summary["issues"])


def test_validator_catches_unknown_zone_in_rules(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "fare_rules.txt"
        p.write_text(p.read_text().replace("UNICA,L1,,,",
                                           "UNICA,L1,Z9,,"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "unknown_zone" for i in summary["issues"])


def test_validator_catches_duplicate_fare_ids(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "fare_attributes.txt"
        p.write_text(p.read_text() + "UNICA,5.00,BRL,0,,VMR1,\n")
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "duplicate_id" for i in summary["issues"])


def test_app_shows_fare_when_present(feed_zip, tmp_path):
    out = tmp_path / "app.html"
    generate_app(feed_zip, out, lang="pt")
    html = out.read_text(encoding="utf-8")
    assert "fare_attributes" in html
    assert "4.50" in html and "BRL" in html
    assert "Tarifa" in html


# ---------- shapes (C2) ----------

def test_convert_includes_shapes_and_trip_links(feed_zip):
    with zipfile.ZipFile(feed_zip) as zf:
        assert "shapes.txt" in set(zf.namelist())
    shapes = read_table(feed_zip, "shapes.txt")
    assert len(shapes) == 12
    assert [r["shape_pt_sequence"] for r in shapes
            if r["shape_id"] == "SHP1"] == ["1", "2", "3", "4", "5", "6", "7"]
    trips = read_table(feed_zip, "trips.txt")
    assert {r["trip_id"]: r["shape_id"] for r in trips} == {
        "T01": "SHP1", "T02": "SHP1", "T09": "SHP1", "T05": "SHP1",
        "T07": "SHP2"}


def test_shapes_are_optional(tmp_path):
    src = tmp_path / "sem-trajetos"
    shutil.copytree(EXAMPLES, src)
    (src / "shapes.csv").unlink()
    out = tmp_path / "gtfs.zip"
    summary = convert(src, out)
    assert "shapes" not in summary["counts"]
    # trips still carry shape_id values, so validation must flag them
    summary_v = summarise(validate(out))
    assert any(i["code"] == "unknown_shape" for i in summary_v["issues"])


def test_shape_points_in_travel_order(feed_zip):
    tt = Timetable(feed_zip)
    points = tt.shape_points("SHP2")
    assert len(points) == 5
    assert points[0] == (-21.5501, -48.3001)
    assert points[-1] == (-21.5587, -48.3104)
    assert tt.shape_points("INEXISTENTE") == []


def test_validator_catches_unknown_shape(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "trips.txt"
        p.write_text(p.read_text().replace("SHP1", "SHP9"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "unknown_shape" for i in summary["issues"])


def test_validator_catches_bad_shape_coordinates(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "shapes.txt"
        p.write_text(p.read_text().replace("-21.549150", "-91.549150"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "bad_shape_coordinates"
               for i in summary["issues"])


def test_validator_catches_duplicate_shape_sequence(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "shapes.txt"
        p.write_text(p.read_text() + "SHP2,-21.556000,-48.308000,4,\n")
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "duplicate_shape_sequence"
               for i in summary["issues"])


def test_validator_catches_bad_shape_sequence(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "shapes.txt"
        p.write_text(p.read_text().replace(
            "SHP2,-21.551200,-48.302650,2,", "SHP2,-21.551200,-48.302650,dois,"))
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "bad_shape_sequence" for i in summary["issues"])


def test_validator_warns_shape_too_short(feed_zip, tmp_path):
    def mutate(dest):
        p = dest / "shapes.txt"
        rows = [r for r in p.read_text().splitlines()
                if not r.startswith("SHP2,")]
        rows.append("SHP2,-21.550100,-48.300100,1,")
        p.write_text("\n".join(rows) + "\n")
    summary = summarise(validate(_broken_feed(feed_zip, tmp_path, mutate)))
    assert any(i["code"] == "shape_too_short" for i in summary["issues"])


def test_app_draws_route_shape(feed_zip, tmp_path):
    out = tmp_path / "app.html"
    generate_app(feed_zip, out, lang="pt")
    html = out.read_text(encoding="utf-8")
    assert '"shapes"' in html and "SHP1" in html and "SHP2" in html
    assert "polyline" in html  # route drawn as an SVG polyline, offline
    assert "Mapa do trajeto" in html
