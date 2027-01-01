# Templates

`cidade-ficticia/` holds the spreadsheet templates, fully filled for the
FICTIONAL city of Vale do Rio Claro (invented data, for demonstration and
tests): agency.csv, stops.csv, routes.csv, calendar.csv,
calendar_dates.csv, trips.csv, stop_times.csv — plus the optional
fare_attributes.csv and fare_rules.csv (the demo charges a fictional
single fare of 4.50 BRL, valid on both routes, one transfer within
7200 seconds), a zone_id column in stops.csv, used by fare rules, and
shapes.csv: the map points of each route (SHP1 for line 1, SHP2 for
line 2, points in travel order), linked from the shape_id column in
trips.csv, so the app can draw each route.

A municipality copies this folder, replaces the rows with its real
routes, and runs the converter. Times use HH:MM:SS; hours above 24 mean
after midnight of the same service day (e.g. 25:10:00 = 01:10).
