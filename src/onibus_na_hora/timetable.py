"""Next-departure logic over a static GTFS feed, and generation of the
offline timetable web app (a single static HTML file with the schedule
embedded; after the first load it needs no internet).
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

from .gtfsio import format_gtfs_time, parse_gtfs_time, read_feed

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday"]


class Timetable:
    def __init__(self, source):
        self.tables = read_feed(source)
        self.stops = {r["stop_id"]: r for r in self.tables.get("stops", [])}
        self.routes = {r["route_id"]: r for r in self.tables.get("routes", [])}
        self.trips = {r["trip_id"]: r for r in self.tables.get("trips", [])}
        self.calendar = {r["service_id"]: r
                         for r in self.tables.get("calendar", [])}
        self.exceptions = {}
        for r in self.tables.get("calendar_dates", []):
            self.exceptions[(r["service_id"], r["date"])] = r["exception_type"]
        self.by_stop = {}
        for row in self.tables.get("stop_times", []):
            self.by_stop.setdefault(row["stop_id"], []).append(row)

    def service_runs(self, service_id, day):
        """Does service_id run on date `day` (a datetime.date)?"""
        key = (service_id, day.strftime("%Y%m%d"))
        if key in self.exceptions:
            return self.exceptions[key] == "1"
        cal = self.calendar.get(service_id)
        if cal is None:
            return False
        if not (cal["start_date"] <= day.strftime("%Y%m%d") <= cal["end_date"]):
            return False
        return (cal.get(WEEKDAYS[day.weekday()]) or "0").strip() == "1"

    def next_departures(self, stop_id, when, limit=5):
        """Next departures from stop_id at/after datetime `when`.

        Handles trips that run past midnight: a departure written 25:10:00
        on the service day belongs to 01:10 on the following civil day, so
        yesterday's service day is checked too.
        """
        results = []
        for offset in (-1, 0, 1, 2):
            service_day = (when + timedelta(days=offset)).date()
            base = datetime(service_day.year, service_day.month,
                            service_day.day)
            for row in self.by_stop.get(stop_id, []):
                trip = self.trips.get(row["trip_id"])
                if trip is None:
                    continue
                if not self.service_runs(trip["service_id"], service_day):
                    continue
                try:
                    secs = parse_gtfs_time(row["departure_time"])
                except ValueError:
                    continue
                moment = base + timedelta(seconds=secs)
                if moment >= when:
                    results.append({
                        "departure": moment,
                        "time": format_gtfs_time(secs),
                        "trip_id": trip["trip_id"],
                        "route_id": trip["route_id"],
                        "route_short_name": self.routes.get(
                            trip["route_id"], {}).get("route_short_name", ""),
                        "headsign": trip.get("trip_headsign", ""),
                        "stop_id": stop_id,
                        "stop_name": self.stops.get(stop_id, {}).get(
                            "stop_name", stop_id),
                    })
        results.sort(key=lambda r: r["departure"])
        return results[:limit]

    def feed_json(self):
        return {
            "stops": self.tables.get("stops", []),
            "routes": self.tables.get("routes", []),
            "trips": self.tables.get("trips", []),
            "stop_times": self.tables.get("stop_times", []),
            "calendar": self.tables.get("calendar", []),
            "calendar_dates": self.tables.get("calendar_dates", []),
            "fare_attributes": self.tables.get("fare_attributes", []),
            "fare_rules": self.tables.get("fare_rules", []),
        }


APP_TEMPLATE = """<!DOCTYPE html>
<html lang="__LANG__"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
body{font-family:system-ui,Arial,sans-serif;margin:0;background:#0b1220;color:#f4f6f8}
main{max-width:760px;margin:0 auto;padding:20px}
h1{font-size:1.4rem} input,select{width:100%;padding:12px;font-size:1rem;border-radius:8px;border:1px solid #3a4a63;background:#fff;color:#111}
.card{background:#fff;color:#111;border-radius:10px;padding:14px;margin-top:12px}
.dep{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #e2e8f0}
.dep:last-child{border-bottom:none}.time{font-weight:700;font-size:1.2rem}
.note{color:#b9c6d8;font-size:.9rem}
</style></head><body><main>
<h1>__TITLE__</h1>
<p class="note">__SUBTITLE__</p>
<div id="fares"></div>
<label>__PICK_STOP__</label>
<input id="q" list="stops" placeholder="...">
<datalist id="stops"></datalist>
<div id="out"></div>
<p class="note">__OFFLINE_NOTE__</p>
</main>
<script>
const FEED = __FEED_JSON__;
const WD = ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"];
const stopsById = {}, routesById = {}, tripsById = {}, calById = {}, exc = {};
FEED.stops.forEach(s => stopsById[s.stop_id] = s);
FEED.routes.forEach(r => routesById[r.route_id] = r);
FEED.trips.forEach(t => tripsById[t.trip_id] = t);
FEED.calendar.forEach(c => calById[c.service_id] = c);
FEED.calendar_dates.forEach(d => exc[d.service_id + "|" + d.date] = d.exception_type);
function ymd(d){ return "" + d.getFullYear() + String(d.getMonth()+1).padStart(2,"0") + String(d.getDate()).padStart(2,"0"); }
function runs(sid, day){
  const k = sid + "|" + ymd(day);
  if (k in exc) return exc[k] === "1";
  const c = calById[sid]; if (!c) return false;
  const s = ymd(day); if (s < c.start_date || s > c.end_date) return false;
  return (c[WD[(day.getDay()+6)%7]] || "0") === "1";
}
function secs(t){ const p = t.split(":").map(Number); return p[0]*3600 + p[1]*60 + (p[2]||0); }
function nextDeps(stopId, when, limit){
  const out = [];
  for (let off = -1; off <= 2; off++){
    const day = new Date(when.getFullYear(), when.getMonth(), when.getDate()+off);
    FEED.stop_times.filter(r => r.stop_id === stopId).forEach(r => {
      const trip = tripsById[r.trip_id]; if (!trip) return;
      if (!runs(trip.service_id, day)) return;
      const m = new Date(day.getTime() + secs(r.departure_time)*1000);
      if (m >= when) out.push({m, r, trip});
    });
  }
  out.sort((a,b) => a.m - b.m);
  return out.slice(0, limit || 8);
}
const faresBox = document.getElementById("fares");
if (FEED.fare_attributes && FEED.fare_attributes.length){
  faresBox.innerHTML = '<div class="card">' + FEED.fare_attributes.map(f =>
    '<div class="dep"><span>__FARE__</span><span class="time">' +
    f.price + ' ' + f.currency_type + '</span></div>').join("") + '</div>';
}
const q = document.getElementById("q"), dl = document.getElementById("stops"), out = document.getElementById("out");
FEED.stops.forEach(s => { const o = document.createElement("option"); o.value = s.stop_name; o.dataset.id = s.stop_id; dl.appendChild(o); });
q.addEventListener("change", () => {
  const opt = [...dl.options].find(o => o.value === q.value);
  if (!opt) { out.innerHTML = ""; return; }
  const deps = nextDeps(opt.dataset.id, new Date());
  if (!deps.length){ out.innerHTML = '<div class="card">__NO_SERVICE__</div>'; return; }
  out.innerHTML = '<div class="card">' + deps.map(d => {
    const route = routesById[d.trip.route_id] || {};
    return '<div class="dep"><span><strong>' + (route.route_short_name||"") + '</strong> ' +
      (d.trip.trip_headsign||"") + '<br><small>' + d.m.toLocaleDateString() + '</small></span>' +
      '<span class="time">' + d.m.toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"}) + '</span></div>';
  }).join("") + '</div>';
});
</script></body></html>
"""

TEXTS = {
    "pt": dict(title="Horários de Ônibus", subtitle="Horários programados (dados estáticos). Sem previsão em tempo real.",
               pick="Escolha o ponto de ônibus", fare="Tarifa", no="Nenhuma saída encontrada nos próximos dias para este ponto.",
               offline="Feito com Ônibus na Hora. Depois do primeiro acesso, esta página funciona sem internet."),
    "en": dict(title="Bus Timetable", subtitle="Scheduled times (static data). No real-time prediction.",
               pick="Choose your bus stop", fare="Fare", no="No departures found in the next days for this stop.",
               offline="Made with Ônibus na Hora. After the first load, this page works without internet."),
    "es": dict(title="Horarios de Autobús", subtitle="Horarios programados (datos estáticos). Sin predicción en tiempo real.",
               pick="Elige tu parada", fare="Tarifa", no="No se encontraron salidas en los próximos días para esta parada.",
               offline="Hecho con Ônibus na Hora. Después de la primera carga, esta página funciona sin internet."),
}


def generate_app(source, out_path, lang="pt"):
    tt = Timetable(source)
    texts = TEXTS.get(lang, TEXTS["en"])
    html = (APP_TEMPLATE
            .replace("__LANG__", {"pt": "pt-BR"}.get(lang, lang))
            .replace("__TITLE__", texts["title"])
            .replace("__SUBTITLE__", texts["subtitle"])
            .replace("__PICK_STOP__", texts["pick"])
            .replace("__FARE__", texts["fare"])
            .replace("__NO_SERVICE__", texts["no"])
            .replace("__OFFLINE_NOTE__", texts["offline"])
            .replace("__FEED_JSON__", json.dumps(tt.feed_json(),
                                                  ensure_ascii=False)))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return {"output": str(out_path), "stops": len(tt.stops),
            "routes": len(tt.routes), "trips": len(tt.trips)}
