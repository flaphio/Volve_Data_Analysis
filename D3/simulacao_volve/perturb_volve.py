"""Build OPM Flow cases from the public Volve2OPM deck and existing restarts."""
import argparse
import calendar
import json
import re
import subprocess
from datetime import date
from pathlib import Path

from opm.io.ecl import ERst, ESmry

INJECTORS = ("I-F-4", "I-F-5")
TARGET_PRODUCERS = ("P-F-12", "P-F-14")
HISTORY = "SCH_010916_10DAYS.SCH"
INJECTOR_BHP_LIMIT = 500
DATES = re.compile(
    r"(?mi)^DATES[ \t]*\n\s*(\d+)\s+['\"]?([a-z]{3})['\"]?\s+(\d{4})\s*/[^\n]*\n[ \t]*/[^\n]*"
)


def make_baseline(upstream, workdir):
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "Includes").symlink_to(upstream.resolve() / "Includes", target_is_directory=True)
    deck = (upstream / "VOLVE_2020.DATA").read_text(encoding="latin-1")
    deck, count = re.subn(r"(?m)^\s*NOSIM\s*$", "\n-- NOSIM", deck, count=1)
    if count != 1:
        raise ValueError("Expected an inactive simulation in the upstream deck.")
    keywords = "\n".join(f"{name}\n/" for name in ("WOPR", "WWPR", "WWIR", "WBHP", "WOPT", "WWPT", "WWIT"))
    deck = re.sub(r"(?m)^SUMMARY\s*$", f"SUMMARY\n\n{keywords}\n", deck, count=1)
    (workdir / "BASE.DATA").write_text(deck, encoding="latin-1")


def with_restart(deck, restart, step):
    deck = re.sub(r"(?m)^RESTART[ \t]*\n[^\n]*\n", "", deck, count=1)
    deck = re.sub(r"(?m)^SOLUTION\b", f"SOLUTION\n\nRESTART\n '{restart}' {step} /", deck, count=1)
    deck = re.sub(r"(?ms)^EQUIL\n.*?(?=^THPRES\b)", "", deck, count=1)
    return deck.replace("--SKIPREST", "SKIPREST")


def continue_baseline(base, step, workdir):
    restart = base.resolve().with_suffix("")
    if step not in ERst(str(restart.with_suffix(".UNRST"))).report_steps:
        raise ValueError(f"Missing restart for report step {step}")
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "Includes").symlink_to(base.parent.resolve() / "Includes", target_is_directory=True)
    historical = base.read_text(encoding="latin-1")
    (workdir / "BASE.DATA").write_text(with_restart(historical, restart, step), encoding="latin-1")


def checkpoint_times(log):
    found = re.findall(
        r"Restart file written for report step\s+(\d+)/\d+, date = (\d{2})-([A-Za-z]{3})-(\d{4})",
        log.read_text(encoding="utf-8", errors="replace"),
    )
    return {
        int(step): date(int(year), list(calendar.month_abbr).index(month.title()), int(day))
        for step, day, month, year in found
    }


def get_controls(summary, index):
    def value(key):
        return float(summary[key][index])

    injection = {name: value(f"WWIR:{name}") for name in INJECTORS}
    active_producers = {
        key.split(":")[1]: value(key)
        for key in summary.keys()
        if key.startswith(("WBHP:P-", "WBHP:PIL-"))
        and value(f"WOPR:{key.split(':')[1]}") + value(f"WWPR:{key.split(':')[1]}") > 1.0
        and value(key) > 1.0
    }
    if min(injection.values()) < 1.0 or set(TARGET_PRODUCERS) - active_producers.keys():
        raise ValueError("Both injectors and both comparison producers must be active.")
    return injection, active_producers


def injection_controls(injection):
    lines = [
        f" '{name}' 'WATER' 'OPEN' 'RATE' {target:.7f} 1* {INJECTOR_BHP_LIMIT} /"
        for name, target in sorted(injection.items())
    ]
    return "\n".join(["WCONINJE", *lines, "/", ""])


def forecast_controls(injection, pressures, target, percent):
    lines = [
        f" '{name}' 'OPEN' 'BHP' 5* {bhp:.7f} /"
        for name, bhp in sorted(pressures.items())
    ]
    pulse = {name: rate * (1 + percent / 100 if target == name else 1) for name, rate in injection.items()}
    return "\n".join([
        "RPTRST\n 'BASIC=0' /\n",
        "WCONPROD", *lines, "/",
        injection_controls(pulse),
        "TSTEP\n 1 6 7 7 9 /\n",
        injection_controls(injection),
        "TSTEP\n 15 15 15 15 /\n",
        "END\n",
    ])


def make_cases(base, log, step, workdir, magnitudes):
    restart = base.resolve().with_suffix("")
    dates = checkpoint_times(log)
    anchor = dates[step]
    if step not in ERst(str(restart.with_suffix(".UNRST"))).report_steps:
        raise ValueError(f"Missing restart for report step {step}")
    summary = ESmry(str(restart.with_suffix(".ESMRY")))
    index = next((index for index, dt in enumerate(summary.dates()) if dt.date() == anchor), None)
    if index is None:
        raise ValueError(f"Could not locate {anchor.isoformat()} in the historical simulation summary.")
    injection, pressures = get_controls(summary, index)

    includes = base.parent.resolve() / "Includes"
    history = (includes / HISTORY).read_text(encoding="latin-1")
    end = next(match.end() for match in DATES.finditer(history) if (
        int(match[3]), list(calendar.month_abbr).index(match[2].title()), int(match[1])
    ) == (anchor.year, anchor.month, anchor.day))

    deck = base.read_text(encoding="latin-1")
    deck = with_restart(deck, restart, step)
    deck = deck.split(f"'Includes/{HISTORY}'", maxsplit=1)[0] + "'history.SCH' /\n\n"
    cases = {"REF": (None, 0)}
    for percent in magnitudes:
        cases.update({
            f"F{well[-1]}_{sign}{percent}": (well, percent * direction)
            for well in INJECTORS
            for sign, direction in (("PLUS", 1), ("MINUS", -1))
        })
    workdir.mkdir(parents=True, exist_ok=True)
    for label, (target, percent) in cases.items():
        directory = workdir / label
        directory.mkdir(exist_ok=True)
        (directory / "Includes").symlink_to(includes, target_is_directory=True)
        (directory / "history.SCH").write_text(history[:end] + "\n", encoding="latin-1")
        forecast = forecast_controls(injection, pressures, target, percent)
        (directory / f"{label}.DATA").write_text(deck + forecast, encoding="latin-1")
    revision = subprocess.run(
        ["git", "-C", str(includes.resolve().parent), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    config = {
        "upstream_revision": revision,
        "anchor": anchor.isoformat(),
        "historical_restart_step": step,
        "base_injection_m3_per_day": injection,
        "producer_bhp_barsa": pressures,
        "injector_bhp_limit_barsa": INJECTOR_BHP_LIMIT,
        "pulse_days": 30,
        "forecast_days": 90,
        "cases": cases,
    }
    (workdir / "experiment.json").write_text(json.dumps(config, indent=2) + "\n")
    print(json.dumps(config, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    baseline = subcommands.add_parser("baseline")
    baseline.add_argument("deck_repository", type=Path)
    baseline.add_argument("out_dir", type=Path)
    resume = subcommands.add_parser("resume")
    resume.add_argument("base_deck", type=Path)
    resume.add_argument("restart_step", type=int)
    resume.add_argument("out_dir", type=Path)
    cases = subcommands.add_parser("cases")
    cases.add_argument("base_deck", type=Path)
    cases.add_argument("base_log", type=Path)
    cases.add_argument("restart_step", type=int)
    cases.add_argument("out_dir", type=Path)
    cases.add_argument("--pulse-percent", type=int, nargs="+", default=[10])
    args = parser.parse_args()
    if args.command == "baseline":
        make_baseline(args.deck_repository, args.out_dir)
    elif args.command == "resume":
        continue_baseline(args.base_deck, args.restart_step, args.out_dir)
    else:
        if any(not 1 <= value < 100 for value in args.pulse_percent):
            parser.error("Pulse magnitudes must be between 1 and 99 percent.")
        make_cases(args.base_deck, args.base_log, args.restart_step, args.out_dir, args.pulse_percent)


if __name__ == "__main__":
    main()
