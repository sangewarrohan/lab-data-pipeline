"""Matplotlib chart generation for HTML report."""

import base64
import io
import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab_pipeline.config import settings
from lab_pipeline.reports.queries import run_all_reports

logger = logging.getLogger(__name__)

# Color palette (colorblind-friendly)
COLORS = {
    "primary": "#0173B2",
    "secondary": "#DE8F05",
    "accent": "#029E73",
    "muted": "#CC78BC",
    "light": "#ECE133",
    "dark": "#56B4E9",
    "background": "#FFFFFF",
    "grid": "#E0E0E0",
    "text": "#333333",
}

CHART_STYLE = {
    "figure.facecolor": COLORS["background"],
    "axes.facecolor": COLORS["background"],
    "axes.edgecolor": COLORS["grid"],
    "axes.labelcolor": COLORS["text"],
    "axes.titlecolor": COLORS["text"],
    "xtick.color": COLORS["text"],
    "ytick.color": COLORS["text"],
    "text.color": COLORS["text"],
    "grid.color": COLORS["grid"],
    "grid.alpha": 0.3,
}


def apply_style():
    """Apply consistent chart styling."""
    plt.rcParams.update(CHART_STYLE)


def fig_to_base64(fig: plt.Figure) -> str:
    """Convert matplotlib figure to base64 encoded PNG."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight", facecolor=COLORS["background"])
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.read()).decode("utf-8")
    plt.close(fig)
    return img_base64


def chart_test_type_counts(df: pd.DataFrame) -> str:
    """Bar chart: Sample count per test type."""
    apply_style()
    fig, ax = plt.subplots(figsize=(10, 6))

    # Sort by count descending
    df_sorted = df.sort_values("sample_count", ascending=True)

    bars = ax.barh(df_sorted["test_type"], df_sorted["sample_count"], color=COLORS["primary"], edgecolor="none")

    # Add value labels
    for bar, val in zip(bars, df_sorted["sample_count"]):
        ax.text(val + max(df_sorted["sample_count"]) * 0.01, bar.get_y() + bar.get_height()/2,
                f"{val}", va="center", fontsize=9, color=COLORS["text"])

    ax.set_xlabel("Number of Samples")
    ax.set_ylabel("Test Type")
    ax.set_title("Sample Count by Test Type", fontsize=14, fontweight="bold", pad=15)
    ax.grid(axis="x", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_test_type_avg_results(df: pd.DataFrame) -> str:
    """Bar chart: Average result value per test type (with error bars for stddev)."""
    apply_style()
    fig, ax = plt.subplots(figsize=(10, 6))

    df_sorted = df.sort_values("avg_result", ascending=True)

    bars = ax.barh(df_sorted["test_type"], df_sorted["avg_result"],
                   xerr=df_sorted["stddev_result"],
                   color=COLORS["secondary"], edgecolor="none",
                   error_kw={"ecolor": COLORS["text"], "capsize": 3, "alpha": 0.5})

    ax.set_xlabel("Average Result Value")
    ax.set_ylabel("Test Type")
    ax.set_title("Average Result Value by Test Type (±1 Std Dev)", fontsize=14, fontweight="bold", pad=15)
    ax.grid(axis="x", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_animal_type_distribution(df: pd.DataFrame) -> str:
    """Stacked bar: Test counts per animal type by clinic."""
    apply_style()
    fig, ax = plt.subplots(figsize=(12, 6))

    # Pivot for stacked bar
    pivot = df.pivot_table(
        index="animal_type",
        columns="clinic",
        values="animal_type_test_count",
        fill_value=0
    )

    # Sort clinics by total tests
    clinic_totals = pivot.sum().sort_values(ascending=False)
    pivot = pivot[clinic_totals.index]

    # Plot stacked
    bottom = np.zeros(len(pivot))
    colors = [COLORS["primary"], COLORS["secondary"], COLORS["accent"], COLORS["muted"],
              COLORS["light"], COLORS["dark"], "#F0F0F0", "#D0D0D0", "#B0B0B0", "#909090"]

    for i, clinic in enumerate(pivot.columns):
        values = pivot[clinic].values
        ax.bar(pivot.index, values, bottom=bottom, label=clinic,
               color=colors[i % len(colors)], edgecolor="none", width=0.6)
        bottom += values

    ax.set_xlabel("Animal Type")
    ax.set_ylabel("Number of Tests")
    ax.set_title("Test Distribution by Animal Type and Clinic", fontsize=14, fontweight="bold", pad=15)
    ax.legend(title="Clinic", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_window_function_changes(df: pd.DataFrame) -> str:
    """Line chart: Result changes over time per animal (from window function report)."""
    apply_style()
    fig, ax = plt.subplots(figsize=(12, 6))

    # Filter to animals with multiple tests
    animal_counts = df.groupby("animal_id").size()
    multi_test_animals = animal_counts[animal_counts > 1].index
    df_multi = df[df["animal_id"].isin(multi_test_animals)].copy()

    if df_multi.empty:
        # No multi-test animals, create empty chart with message
        ax.text(0.5, 0.5, "No animals with multiple tests of the same type",
                ha="center", va="center", transform=ax.transAxes, fontsize=12, color=COLORS["text"])
        ax.set_title("Result Trends Over Time (Per Animal)", fontsize=14, fontweight="bold", pad=15)
        fig.tight_layout()
        return fig_to_base64(fig)

    # Plot lines for each animal-test_type combination
    for (animal_id, test_type), group in df_multi.groupby(["animal_id", "test_type"]):
        group = group.sort_values("test_sequence")
        ax.plot(group["test_sequence"], group["result_value"],
                marker="o", markersize=4, linewidth=1.5, alpha=0.7,
                label=f"{animal_id[:12]} - {test_type}")

    ax.set_xlabel("Test Sequence (Chronological)")
    ax.set_ylabel("Result Value")
    ax.set_title("Result Trends Over Time (First 5 Tests per Animal/Test Type)", fontsize=14, fontweight="bold", pad=15)
    ax.grid(alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Limit legend
    handles, labels = ax.get_legend_handles_labels()
    if len(handles) > 10:
        ax.legend(handles[:10], labels[:10], title="Animal - Test",
                  bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=7)
    else:
        ax.legend(title="Animal - Test", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_data_quality_iqr(df: pd.DataFrame) -> str:
    """Box-plot style: IQR ranges per test type from data quality report."""
    apply_style()
    fig, ax = plt.subplots(figsize=(10, 6))

    df_sorted = df.sort_values("p50", ascending=True)

    # Plot IQR as horizontal bars
    for i, row in df_sorted.iterrows():
        y_pos = df_sorted.index.get_loc(i)
        # IQR box
        ax.barh(y_pos, row["iqr"], left=row["p25"], height=0.5,
                color=COLORS["primary"], alpha=0.6, edgecolor=COLORS["primary"])
        # Median line
        ax.plot([row["p50"], row["p50"]], [y_pos - 0.25, y_pos + 0.25],
                color=COLORS["text"], linewidth=2)
        # Whiskers
        ax.plot([row["lower_fence"], row["upper_fence"]], [y_pos, y_pos],
                color=COLORS["text"], linewidth=1, alpha=0.5)
        ax.plot([row["lower_fence"], row["lower_fence"]], [y_pos - 0.15, y_pos + 0.15],
                color=COLORS["text"], linewidth=1, alpha=0.5)
        ax.plot([row["upper_fence"], row["upper_fence"]], [y_pos - 0.15, y_pos + 0.15],
                color=COLORS["text"], linewidth=1, alpha=0.5)

    ax.set_yticks(range(len(df_sorted)))
    ax.set_yticklabels(df_sorted["test_type"])
    ax.set_xlabel("Result Value")
    ax.set_title("IQR Ranges by Test Type (Box Plot Summary)", fontsize=14, fontweight="bold", pad=15)
    ax.grid(axis="x", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    return fig_to_base64(fig)


def generate_all_charts() -> dict[str, str]:
    """Generate all charts and return as dict of base64 strings."""
    logger.info("Generating charts from SQL reports...")
    reports = run_all_reports()

    charts = {}

    # Chart 1: Test type sample counts
    if "test_type_summary" in reports:
        charts["test_type_counts"] = chart_test_type_counts(reports["test_type_summary"])
        charts["test_type_avg_results"] = chart_test_type_avg_results(reports["test_type_summary"])

    # Chart 2: Animal type distribution
    if "animal_type_summary" in reports:
        charts["animal_type_distribution"] = chart_animal_type_distribution(reports["animal_type_summary"])

    # Chart 3: Window function trends
    if "window_function_report" in reports:
        charts["window_function_trends"] = chart_window_function_changes(reports["window_function_report"])

    # Chart 4: Data quality IQR
    if "data_quality_report" in reports:
        charts["data_quality_iqr"] = chart_data_quality_iqr(reports["data_quality_report"])

    logger.info(f"Generated {len(charts)} charts")
    return charts


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    charts = generate_all_charts()
    for name, b64 in charts.items():
        print(f"{name}: {len(b64)} chars")

    # Optionally save to files for debugging
    if len(sys.argv) > 1 and sys.argv[1] == "--save":
        output_dir = Path("debug_charts")
        output_dir.mkdir(exist_ok=True)
        for name, b64 in charts.items():
            img_data = base64.b64decode(b64)
            (output_dir / f"{name}.png").write_bytes(img_data)
        print(f"Saved charts to {output_dir}/")