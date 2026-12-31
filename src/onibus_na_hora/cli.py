import argparse
import json
import sys
from datetime import datetime

from .convert import convert
from .timetable import Timetable, generate_app
from .validate import summarise, validate


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="onibus-na-hora",
        description="Municipal GTFS kit: templates -> GTFS, validator, "
                    "offline timetable app.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("convert", help="convert CSV templates into a GTFS zip")
    p.add_argument("input_dir")
    p.add_argument("out_zip")
    p.add_argument("--publisher-name", default="Municipio")
    p.add_argument("--publisher-url", default="")
    p.add_argument("--lang", default="pt")

    p = sub.add_parser("validate", help="validate a GTFS zip or folder")
    p.add_argument("source")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("app", help="generate the offline timetable web app")
    p.add_argument("source")
    p.add_argument("out_html")
    p.add_argument("--lang", default="pt", choices=["pt", "en", "es"])

    p = sub.add_parser("next", help="next departures from a stop")
    p.add_argument("source")
    p.add_argument("stop_id")
    p.add_argument("--at", default=None,
                   help="datetime 'YYYY-MM-DD HH:MM' (default: now)")
    p.add_argument("--limit", type=int, default=5)

    args = parser.parse_args(argv)

    if args.cmd == "convert":
        print(json.dumps(convert(args.input_dir, args.out_zip,
                                 args.publisher_name, args.publisher_url,
                                 args.lang), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "validate":
        issues = validate(args.source)
        summary = summarise(issues)
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            for issue in issues:
                print(f"[{issue.level.upper()}] {issue.message}")
            print(f"\nErrors: {summary['errors']}  Warnings: "
                  f"{summary['warnings']}  Valid: {summary['valid']}")
        return 0 if summary["valid"] else 1
    if args.cmd == "app":
        print(json.dumps(generate_app(args.source, args.out_html, args.lang),
                         ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "next":
        when = (datetime.strptime(args.at, "%Y-%m-%d %H:%M")
                if args.at else datetime.now())
        tt = Timetable(args.source)
        deps = tt.next_departures(args.stop_id, when, args.limit)
        for d in deps:
            print(f"{d['departure']:%Y-%m-%d %H:%M}  line "
                  f"{d['route_short_name']}  -> {d['headsign']}")
        if not deps:
            print("No departures found.")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
