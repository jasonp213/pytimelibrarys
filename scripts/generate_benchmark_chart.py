"""Read resources/benchmark.json → write resources/benchmark.png."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

ROOT = Path(__file__).parent.parent
JSON_PATH = ROOT / "resources" / "benchmark.json"
IMG_PATH = ROOT / "resources" / "benchmark.png"


def parse(benchmarks: list[dict]) -> list[dict]:
    rows = []
    for b in benchmarks:
        # name format: test_bench_{serialize|deserialize}_{library}
        parts = b["name"].replace("test_bench_", "").split("_", 1)
        operation, library = parts[0], parts[1]
        s = b["stats"]
        rows.append(
            {
                "operation": operation,
                "library": library,
                "mean_us": s["mean"] * 1e6,
                "median_us": s["median"] * 1e6,
                "stddev_us": s["stddev"] * 1e6,
                "min_us": s["min"] * 1e6,
                "max_us": s["max"] * 1e6,
                "ops_kops": s["ops"] / 1_000,
            }
        )
    return rows


def plot(rows: list[dict]) -> None:
    LIBRARY_LABELS = {
        "stdlib": "stdlib",
        "whenever": "whenever",
        "arrow": "Arrow",
        "pendulum": "Pendulum",
    }
    COLORS = {
        "stdlib": "#4C72B0",
        "whenever": "#55A868",
        "arrow": "#C44E52",
        "pendulum": "#DD8452",
    }
    OPERATIONS = ["serialize", "deserialize"]
    libraries = ["stdlib", "whenever", "arrow", "pendulum"]

    # mean µs per (operation, library)
    data: dict[str, dict[str, float]] = {op: {} for op in OPERATIONS}
    for r in rows:
        data[r["operation"]][r["library"]] = r["mean_us"]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle(
        "Python Datetime Library Benchmark\n(lower is better · macOS M4 Pro · Python 3.13)",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )

    for ax, op in zip(axes, OPERATIONS, strict=True):
        means = [data[op][lib] for lib in libraries]
        labels = [LIBRARY_LABELS[lib] for lib in libraries]
        colors = [COLORS[lib] for lib in libraries]

        x = np.arange(len(libraries))
        bars = ax.bar(x, means, color=colors, width=0.55, zorder=3)

        # value labels on bars
        max_val = max(means)
        for bar, val in zip(bars, means, strict=True):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max_val * 0.015,
                f"{val:.3f} µs",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )

        ax.set_title(op.capitalize(), fontsize=12, pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=11)
        ax.set_ylabel("Mean latency (µs)", fontsize=10)
        ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))
        ax.grid(axis="y", linestyle="--", alpha=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)

    fig.tight_layout()
    fig.savefig(IMG_PATH, dpi=150, bbox_inches="tight")
    print(f"PNG → {IMG_PATH}")


def main() -> None:
    raw = json.loads(JSON_PATH.read_text())
    rows = parse(raw["benchmarks"])
    plot(rows)


if __name__ == "__main__":
    main()
