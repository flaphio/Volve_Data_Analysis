"""Measure differences in simulated volumes and compare ranks with the D3 tables."""
import argparse
import csv
import json
import math
from datetime import date, timedelta
from pathlib import Path

from opm.io.ecl import ESmry

from perturb_volve import INJECTORS, TARGET_PRODUCERS

HORIZONS = (1, 7, 30, 90)
RANK_GAP = 0.05
MIN_REALIZED_PULSE = 0.90
MAX_OTHER_INJECTOR_FRACTION = 0.01
MAX_PRODUCER_BHP_DEVIATION = 0.10


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def metrics(case_dir, label, anchor, producers, starting_totals):
    case = case_dir / label
    log = (case / "run.log").read_text(encoding="utf-8", errors="replace")
    if "Flow return status 0" not in log:
        raise ValueError(f"Flow did not complete successfully in {case}.")
    summary = ESmry(str(case / f"{label}.ESMRY"))
    dates = summary.dates()
    by_day = {}
    for index, value in enumerate(dates):
        by_day.setdefault(value.date(), index)
    keys = set(summary.keys())
    cumulative = {
        key: summary[key]
        for key in keys
        if key.startswith(("WWIT:", "WGIT:", "WOPT:", "WWPT:")) and key.count(":") == 1
    }
    pressures = {well: summary[f"WBHP:{well}"] for well in producers}
    for horizon in HORIZONS:
        end = by_day[anchor + timedelta(days=horizon)]
        snapshot = {key: float(values[end]) - starting_totals[key] for key, values in cumulative.items()}
        if any(not math.isfinite(value) for value in snapshot.values()):
            raise ValueError(f"Non-finite cumulative well volumes in {case} at day {horizon}.")
        snapshot["max_bhp_deviation_barsa"] = max(
            abs(float(values[index]) - producers[well])
            for well, values in pressures.items()
            for index in range(end + 1)
        )
        snapshot["report_date"] = dates[end]
        yield horizon, snapshot


def choose_rank(values):
    ordered = sorted(values, key=values.get, reverse=True)
    first, second = (values[well] for well in ordered)
    if first <= 0 or first - second <= RANK_GAP * max(abs(first), abs(second)):
        return "indeterminado"
    return ordered[0].removeprefix("I-")


def experiment(case_dir, window, baseline):
    config = json.loads((case_dir / "experiment.json").read_text())
    anchor = date.fromisoformat(config["anchor"])
    producers = config["producer_bhp_barsa"]
    starting_index = next(index for index, dt in enumerate(baseline.dates()) if dt.date() == anchor)
    starting_totals = {
        key: float(baseline[key][starting_index]) for key in baseline.keys()
        if key.startswith(("WWIT:", "WGIT:", "WOPT:", "WWPT:")) and key.count(":") == 1
    }
    cases = {
        label: dict(metrics(case_dir, label, anchor, producers, starting_totals))
        for label in config["cases"]
    }
    response, ranking = [], []
    for percent in sorted({abs(pulse) for _, pulse in config["cases"].values()} - {0}):
        for day in HORIZONS:
            scores = {well: {} for well in TARGET_PRODUCERS}
            for injector in INJECTORS:
                suffix = injector[-1]
                plus = cases[f"F{suffix}_PLUS{percent}"][day]
                minus = cases[f"F{suffix}_MINUS{percent}"][day]
                reference = cases["REF"][day]
                if len({case["report_date"] for case in (plus, minus, reference)}) != 1:
                    raise ValueError(f"The cases report different times for day {day} of {anchor}.")
                target_key = f"WWIT:{injector}"
                injected_plus = plus[target_key] - reference[target_key]
                injected_minus = minus[target_key] - reference[target_key]
                injected_delta = injected_plus - injected_minus
                pulse_end = cases["REF"][min(day, config["pulse_days"])]
                planned_one_sided = pulse_end[target_key] * percent / 100
                other_water = max(
                    abs(case[key] - reference[key])
                    for case in (plus, minus)
                    for key in plus
                    if key.startswith("WWIT:") and key != target_key
                )
                other_gas = max(
                    abs(case[key] - reference[key])
                    for case in (plus, minus)
                    for key in plus
                    if key.startswith("WGIT:")
                )
                bhp_deviation = max(c["max_bhp_deviation_barsa"] for c in (plus, minus, reference))
                interpretable = (
                    planned_one_sided > 0
                    and min(injected_plus, -injected_minus) >= MIN_REALIZED_PULSE * planned_one_sided
                    and other_water <= MAX_OTHER_INJECTOR_FRACTION * planned_one_sided
                    and other_gas < 1.0
                    and bhp_deviation <= MAX_PRODUCER_BHP_DEVIATION
                )
                for well in TARGET_PRODUCERS:
                    oil = plus[f"WOPT:{well}"] - minus[f"WOPT:{well}"]
                    water = plus[f"WWPT:{well}"] - minus[f"WWPT:{well}"]
                    liquid = (oil + water) / injected_delta if injected_delta > 0 else None
                    response.append({
                        "anchor": config["anchor"], "report_step": config["historical_restart_step"],
                        "d3_window": window, "pulse_percent": percent, "horizon_days": day,
                        "producer": well, "injector": injector,
                        "water_inj_plus_minus_ref_sm3": round(injected_plus, 5),
                        "water_inj_minus_minus_ref_sm3": round(injected_minus, 5),
                        "water_inj_plus_minus_minus_sm3": round(injected_delta, 5),
                        "expected_inj_one_sided_sm3": round(planned_one_sided, 5),
                        "max_other_water_inj_difference_sm3": round(other_water, 5),
                        "max_gas_inj_difference_sm3": round(other_gas, 5),
                        "max_producer_bhp_deviation_barsa": round(bhp_deviation, 5),
                        "delta_oil_sm3": round(oil, 5), "delta_water_sm3": round(water, 5),
                        "delta_oil_per_delta_injected": round(oil / injected_delta, 8) if liquid is not None else "",
                        "delta_water_per_delta_injected": round(water / injected_delta, 8) if liquid is not None else "",
                        "delta_liquid_per_delta_injected": round(liquid, 8) if liquid is not None else "",
                        "controls_pass": interpretable,
                    })
                    if interpretable and liquid is not None:
                        scores[well][injector] = liquid
            for well, values in scores.items():
                ranking.append({
                    "anchor": config["anchor"], "d3_window": window, "pulse_percent": percent,
                    "horizon_days": day, "producer": well,
                    "flow_top": choose_rank(values) if len(values) == len(INJECTORS) else "controle_falhou",
                })
    return response, ranking


def compare_d3(rows, tables):
    def read(name):
        with (tables / f"crm_integral_{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return [
                row for row in csv.DictReader(stream)
                if row["politica"] == "causal" and row["min_horas"] == "1"
            ]

    gains, xai = read("ganhos"), read("xai")
    result = []
    for row in rows:
        if not row["d3_window"]:
            continue
        producer = "15/9-" + row["producer"].removeprefix("P-")
        match = {"poco": producer, "janela": str(row["d3_window"])}
        crm = next(r for r in gains if all(r[key] == value for key, value in match.items()))
        models = [r for r in xai if all(r[key] == value for key, value in match.items())]
        result.append({
            **row,
            "crm_top": crm["crm_top"],
            "crm_gain_f4_minus_f5_ic_low": crm["ganho_delta_inf"],
            "crm_gain_f4_minus_f5_ic_high": crm["ganho_delta_sup"],
            "shap_by_seed": ";".join(f'{r["semente_modelo"]}={r["shap_top"]}' for r in models),
            "permutation_by_seed": ";".join(f'{r["semente_modelo"]}={r["perm_top"]}' for r in models),
        })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--experiment", nargs=3, metavar=("PATH", "D3_WINDOW", "BASE_ESMRY"), action="append", required=True)
    parser.add_argument("--d3-tables", type=Path, required=True)
    args = parser.parse_args()
    responses, rankings = [], []
    for directory, window, summary in args.experiment:
        baseline = ESmry(summary)
        response, ranking = experiment(Path(directory), int(window) if window != "-" else "", baseline)
        responses.extend(response)
        rankings.extend(ranking)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.out_dir / "resposta_dinamica_volve.csv", responses)
    write_csv(args.out_dir / "ordenacao_dinamica_volve.csv", rankings)
    comparison = compare_d3(rankings, args.d3_tables)
    if comparison:
        write_csv(args.out_dir / "comparacao_crm_shap_volve.csv", comparison)


if __name__ == "__main__":
    main()
