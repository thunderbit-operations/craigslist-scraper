"""Command-line interface for craigslist-scraper."""

import argparse
import csv
import io
import json
import sys

from .scraper import CATEGORIES, scrape


def _format(rows: list[dict], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(rows, indent=2, ensure_ascii=False)
    if fmt == "jsonl":
        return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
    # csv
    if not rows:
        return ""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().rstrip("\n")


def _category_help() -> str:
    return "Common category codes:\n" + "\n".join(
        f"  {code:<5} {desc}" for code, desc in CATEGORIES.items()
    )


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="craigslist",
        description="Scrape Craigslist listings to CSV/JSON — no code, no API key.",
        epilog="Example:\n"
        "  craigslist seattle apa --format csv -o seattle-apartments.csv\n\n"
        + _category_help(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "city",
        help="Craigslist city subdomain, e.g. seattle, newyork, losangeles",
    )
    p.add_argument(
        "category",
        nargs="?",
        default="apa",
        help="Category code (default: apa). e.g. apa, sss, jjj, cta",
    )
    p.add_argument(
        "--limit", type=int, default=None,
        help="Max listings to return (default: all on the page)",
    )
    p.add_argument(
        "--delay", type=float, default=2.0,
        help="Seconds to wait before the request (rate limiting, default: 2.0)",
    )
    p.add_argument(
        "-f", "--format", choices=["csv", "json", "jsonl"], default="json"
    )
    p.add_argument("-o", "--output", help="Write to file (default: stdout)")
    p.add_argument("--count", action="store_true", help="Print only the listing count")
    args = p.parse_args(argv)

    try:
        rows = scrape(
            args.city,
            args.category,
            limit=args.limit,
            delay=args.delay,
        )
    except Exception as e:  # noqa: BLE001 — surface a clean CLI error
        print(f"craigslist: error: {e}", file=sys.stderr)
        return 1

    if args.count:
        print(len(rows))
        return 0

    out = _format(rows, args.format)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out + "\n")
        print(f"Wrote {len(rows)} listings to {args.output}", file=sys.stderr)
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
