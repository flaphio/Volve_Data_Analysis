"""Compare overlapping historical well diagnostics after a simulator restart."""
import argparse
import csv
from datetime import date
from pathlib import Path

from opm.io.ecl import ESmry

VECTORS = ("WWIR:I-F-4", "WWIR:I-F-5", "WBHP:P-F-12", "WBHP:P-F-14", "WOPR:P-F-12", "WOPR:P-F-14")


def report_indices(summary):
    by_date = {}
    for index, point in enumerate(summary.dates()):
        by_date.setdefault(point.date(), index)
    return by_date


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior_summary")
    parser.add_argument("resumed_summary")
    parser.add_argument("out_csv", type=Path)
    parser.add_argument("report_dates", type=date.fromisoformat, nargs="+")
    args = parser.parse_args()
    prior, resumed = ESmry(args.prior_summary), ESmry(args.resumed_summary)
    prior_days, resumed_days = report_indices(prior), report_indices(resumed)
    rows = []
    for day in args.report_dates:
        for key in VECTORS:
            before = float(prior[key][prior_days[day]])
            after = float(resumed[key][resumed_days[day]])
            rows.append({
                "report_date": day, "vector": key, "unit": prior.units(key),
                "uninterrupted": before, "after_restart": after, "after_minus_before": after - before,
            })
    with args.out_csv.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
