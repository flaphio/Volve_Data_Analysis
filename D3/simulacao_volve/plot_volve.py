"""Plot the OPM Flow liquid response for the two Volve producers."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

COLORS = {"I-F-4": "#2166ac", "I-F-5": "#b35806"}


def draw(source, target):
    with source.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    anchors = sorted({row["anchor"] for row in rows})
    producers = sorted({row["producer"] for row in rows})
    fig, axes = plt.subplots(
        len(anchors), len(producers), figsize=(8.1, 2.55 * len(anchors) + 1.2),
        sharex=True, layout="constrained", squeeze=False,
    )
    for row_index, anchor in enumerate(anchors):
        subset = [row for row in rows if row["anchor"] == anchor]
        date_label = anchor if not subset[0]["d3_window"] else f"{anchor} · W{subset[0]['d3_window']}"
        for col_index, producer in enumerate(producers):
            ax = axes[row_index, col_index]
            for injector, color in COLORS.items():
                group = [row for row in subset if row["producer"] == producer and row["injector"] == injector]
                for size in sorted({int(row["pulse_percent"]) for row in group}, reverse=True):
                    series = sorted(
                        [row for row in group if int(row["pulse_percent"]) == size],
                        key=lambda row: int(row["horizon_days"]),
                    )
                    days = [int(row["horizon_days"]) for row in series]
                    scores = [
                        float(row["delta_liquid_per_delta_injected"])
                        if row["controls_pass"] == "True" else float("nan")
                        for row in series
                    ]
                    ax.plot(days, scores, marker="o", lw=1.7, color=color,
                            linestyle="-" if size == 10 else "--", markersize=4,
                            label=f"{injector.removeprefix('I-')} · ±{size}%")
            ax.axhline(0, color="#676767", lw=0.7)
            ax.axvline(30, color="#909090", lw=0.8, ls=":")
            ax.set_title(f"{producer.removeprefix('P-')} · {date_label}", loc="left", fontsize=10)
            ax.set_xticks([1, 7, 30, 90])
            ax.yaxis.set_major_locator(MaxNLocator(5))
            ax.grid(axis="y", alpha=0.2)
            ax.spines[["top", "right"]].set_visible(False)
            if row_index == len(anchors) - 1:
                ax.set_xlabel("Dias desde o início do pulso")
            if col_index == 0:
                ax.set_ylabel("Δ líquido / Δ água injetada")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncols=len(handles), frameon=False)
    fig.savefig(target, dpi=320, facecolor="white")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("response_csv", type=Path)
    parser.add_argument("output_png", type=Path)
    args = parser.parse_args()
    draw(args.response_csv, args.output_png)


if __name__ == "__main__":
    main()
