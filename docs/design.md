# Ônibus na Hora — Technical Note

## 1. The problem

Outside the state capitals, municipal bus passengers often have no
reliable timetable at all: the schedule lives on a sheet of paper at the
operator's garage or in the driver's memory. With no published data, no
map app can show the route, no researcher can measure the service, and
the municipality itself cannot oversee what it contracted.

The numbers show the problem is not missing data — it is missing
publication. According to ITDP Brazil (study *Inputs for the National
Urban Mobility Strategy*, 2024), **62% of bus-based public transit
systems have data in GTFS format, but only 35% of that data is publicly
available**; as for GPS, 75% of systems have the technology, but **only
13% of location data is accessible** to the public or to authorities.
Source: ITDP Brazil, https://itdpbrasil.org/diagnostico-realizado-pelo-itdp-aponta-para-necessidade-de-aprimorar-a-regulacao-do-transporte-publico-no-pais-2/
(accessed 2026-12-31).

## 2. The legal clock: Law No. 15,432/2026

Law No. 15,432 of June 13, 2026 establishes the legal framework for
urban public transit in Brazil (published in the Federal Official
Gazette on June 14, 2026; Ministry of Cities,
https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/mobilidade-urbana/marco-legal-do-transporte-publico-coletivo,
accessed 2026-12-31). Under its art. 44, the law takes effect one year
after publication — **June 2027**. Art. 14 requires the service's
granting authority to actively publish costs, free fares, fare setting,
oversight reports and, in item V, **planned and actual service supply**
(fleet, routes and distance travelled), among other items.

Two honest precisions:

- The law **does not name GTFS**. It requires publishing the data; GTFS
  is the open technical standard through which the apps passengers
  already use consume that data. Publishing in GTFS is the cheapest way
  to meet the supply-transparency duty — a technical choice, not a
  literal command of the law.
- Full legal compliance (costs, fares, indicators) is larger than this
  kit. This kit covers the timetable and itinerary slice — the part the
  passenger feels every day.

For a small city hall, June 2027 is tomorrow: the bottleneck is not
expensive technology, it is that nobody showed, step by step, how to
turn the spreadsheet that already exists at the mobility office into the
standard file.

## 3. What the kit does

Three pieces, all free software, no server required:

1. **Spreadsheet → GTFS converter.** The municipal clerk fills in simple
   CSV templates (agency, stops, routes, calendar, trips and times —
   editable in any spreadsheet program) and the converter emits the
   zipped GTFS feed, in the format Google Maps, transit apps and
   researchers already consume.
2. **Plain-language validator.** Full structural checking: required
   files and fields, referential integrity (a trip pointing at a
   nonexistent stop, an unknown route), time sanity (time going
   backwards, duplicated sequence), coordinates and calendar. Every
   error comes with an explanation of what is wrong and how to fix it —
   written for the clerk who filled the spreadsheet, not for a
   programmer.
3. **Fares (optional).** If the municipality fills in the
   `fare_attributes.csv` template (price, currency, payment method,
   transfer rules) and `fare_rules.csv` (which routes or zones the fare
   applies to), the converter emits `fare_attributes.txt` and
   `fare_rules.txt` in the feed, the validator checks price, currency,
   payment method and references in plain language, and the timetable
   app shows the fare to the passenger. Without the templates, the feed
   stays valid — fares are an optional GTFS layer.
4. **Shapes (optional).** If the municipality fills in the
   `shapes.csv` template — a simple list of map points, one row per
   point in travel order — and links each trip to a `shape_id` in
   `trips.csv`, the converter emits `shapes.txt` in the feed, the
   validator checks coordinates, point sequence and trip references in
   plain language, and the timetable app draws the route as a schematic
   map built only from those points (no street-map tiles, so it stays
   offline). Without the template, the feed stays valid — shapes are an
   optional GTFS layer.
5. **Generated offline timetable app.** From the GTFS, the kit generates
   a static timetable page: the passenger searches a stop and sees the
   next departures computed on their own device from the static
   schedule. After the first load it works **without internet** —
   which matters where the signal is worst exactly at the bus stop.
   The demo on this site uses the fictional city of Vale do Rio Claro.

## 4. Honest limits

- **Static data only.** The kit publishes the scheduled timetable. It
  does not show where the bus is (that is GTFS-Realtime/GPS), does not
  predict delays, and does not replace oversight of the service
  actually delivered.
- **No hardware.** None is needed — not on the bus, not at the stop. If
  a city one day has GPS, ITDP's 13% figure shows that publishing that
  data is a separate, later conversation.
- **Data quality is spreadsheet quality.** The validator catches
  structural errors; it cannot know whether the 06:00 departure is the
  true one. Checking the spreadsheet with the operator remains a human
  task.
- **Vale do Rio Claro does not exist.** The demo city is fictional and
  all of its data is invented for testing.

## 5. How a municipality adopts it

1. Download the CSV templates from `examples/` and fill them with the
   real routes.
2. Run the converter and the validator; fix what the validator flags.
3. Publish `gtfs.zip` on the city hall website and submit the feed URL
   to transit aggregators.
4. Generate the timetable app and link it from the city hall page —
   passengers get the timetable with no server for the city to run.
5. Repeat at every schedule change. The feed is a file; versioning it
   is republishing it.
