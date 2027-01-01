# Ônibus na Hora — Municipal GTFS Kit

**From the spreadsheet the city hall already has to the timetable every
passenger app understands — no server, no hardware, no vendor.**

Outside the capitals, bus schedules often exist only on paper at the
operator's garage. ITDP Brazil (2024) found that 62% of Brazilian
bus transit systems already have GTFS data, but only 35% publish it —
and Brazil's Law No. 15,432/2026 makes active publication of planned
and actual service supply mandatory from June 2027 (art. 14, V). This
kit is the step-by-step bridge for a small municipality:

1. **Templates → GTFS.** Fill simple CSV spreadsheets (agency, stops,
   routes, calendar, trips, times); the converter emits a valid GTFS
   zip that Google Maps and transit apps already consume.
2. **Plain-language validator.** Structural checks — required files and
   fields, referential integrity, time sanity, duplicate IDs — reported
   as instructions a non-technical clerk can act on.
3. **Fares (optional).** Fill `fare_attributes` / `fare_rules` and the
   feed carries the fare (price, currency, payment method, transfers);
   the validator checks them and the app shows the fare. Without them
   the feed stays valid.
4. **Shapes (optional).** Fill `shapes` with a list of map points (one
   row per point, in travel order) and link trips to a `shape_id`; the
   feed carries `shapes.txt`, the validator checks the points, and the
   app draws the route as a schematic map (no street tiles, offline).
   Without it the feed stays valid.
5. **Offline timetable app.** One static HTML page generated from the
   feed: passengers search a stop and see the next scheduled departures,
   computed on-device. After the first load it works without internet.

Honest limits: **static schedule data only** — no real-time GPS, no
delay prediction, no hardware anywhere. The demo city (Vale do Rio
Claro) is fictional.

## Quick start

```bash
PYTHONPATH=src python -m onibus_na_hora convert examples/cidade-ficticia gtfs.zip
PYTHONPATH=src python -m onibus_na_hora validate gtfs.zip
PYTHONPATH=src python -m onibus_na_hora app gtfs.zip horarios.html --lang pt
PYTHONPATH=src python -m onibus_na_hora next gtfs.zip P01 --at "2027-01-04 05:30"
```

## Read more

- Technical note: [docs/design.md](docs/design.md) ·
  [Português](docs/design.pt-BR.md) · [Español](docs/design.es.md)
- Manifesto: [MANIFESTO.md](MANIFESTO.md)
- Roadmap and ruler: [docs/ROADMAP.md](docs/ROADMAP.md)

> The ideas, architecture and methods published here are open: **any
> country, government, public body or regulator, institution or company
> may apply and implement them — in whole or in part, as applicable to
> its competence and legal order — adapting them to its own reality,
> without any need for authorization.**

Open source under AGPLv3.
