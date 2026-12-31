# Roadmap and ruler

The ruler measures only what this project controls — *só nós e código*
(only us and code): design, engine, tests and site. No sub-milestone
depends on hardware, a regulator, a supplier, a calendar date or
adoption by any municipality. Law No. 15,432/2026 taking effect in June
2027 is the reason the kit exists, not a milestone: nothing here waits
for it.

## Sub-milestones (12)

| # | Sub-milestone | Status |
|---|---|---|
| A1 | CSV templates (agency, stops, routes, calendar, trips, stop_times, calendar_dates) | done |
| A2 | Spreadsheet → GTFS converter with feed_info | done |
| A3 | GTFS validator: required files/fields, referential integrity, time sanity, duplicate IDs, plain-language reports | done |
| A4 | Next-departure engine: calendar + exceptions, after-midnight trips, no-service days | done |
| A5 | Offline timetable app generator (single static HTML, embedded feed) | done |
| A6 | Fictional demo city (Vale do Rio Claro) fully filled, incl. after-midnight trip and holiday exception | done |
| B1 | Technical note in PT/EN/ES with sourced statistics and verified legal framing | done |
| B2 | README and manifesto in PT/EN/ES, open-implementation note | done |
| B3 | Trilingual site with the live demo app embedded | done |
| B4 | Test suite: converter round-trip, seeded validator errors, timetable edge cases | done |
| C1 | Fares support (fare_attributes / fare_rules templates + validation) | done |
| C2 | Shapes support (shapes.txt template from a list of map points, drawn route in the app) | open |

**Progress: 11/12 = 92% of v1.0.** Version stays 0.1.x until 12/12.

Post-v1.0, explicitly outside the ruler: GTFS-Realtime (needs vehicle
GPS — hardware and operations, not code alone), a hosted multi-city
portal, and any integration with official aggregators.
