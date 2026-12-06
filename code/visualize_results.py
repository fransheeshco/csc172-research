from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from common import (
    DAILY_PROFILES,
    FIGURES_DIR,
    HOUR_COLUMNS,
    PROCESSED_DIR,
    TABLES_DIR,
    ensure_output_dirs,
    load_profiles,
)


def save_cluster_curves(frame: pd.DataFrame) -> None:
    long = frame.melt(
        id_vars=["cluster_kmeans"],
        value_vars=HOUR_COLUMNS,
        var_name="hour_label",
        value_name="Demand_MW",
    )
    long["Hour"] = long["hour_label"].str[-2:].astype(int)
    summary = (
        long.groupby(["cluster_kmeans", "Hour"], observed=True)["Demand_MW"]
        .agg(["mean", "std"])
        .reset_index()
    )

    figure, axis = plt.subplots(figsize=(11, 6))
    for cluster, group in summary.groupby("cluster_kmeans", observed=True):
        axis.plot(group["Hour"], group["mean"], label=f"Cluster {cluster}")
    axis.set(
        title="Mean daily demand profile by K-means cluster",
        xlabel="Hour of day",
        ylabel="Demand (MW)",
        xticks=range(0, 24, 2),
    )
    axis.legend(ncol=2, frameon=False)
    figure.tight_layout()
    figure.savefig(FIGURES_DIR / "cluster_mean_profiles.png", dpi=180)
    plt.close(figure)
    summary.to_csv(TABLES_DIR / "cluster_hourly_profile_summary.csv", index=False)


def save_cluster_frequencies(frame: pd.DataFrame) -> None:
    grid_counts = (
        frame.groupby(["Grid", "cluster_kmeans"], observed=True)
        .size()
        .rename("days")
        .reset_index()
    )
    grid_counts["share"] = grid_counts["days"] / grid_counts.groupby("Grid")[
        "days"
    ].transform("sum")
    grid_counts.to_csv(TABLES_DIR / "cluster_frequency_by_grid.csv", index=False)

    figure, axis = plt.subplots(figsize=(10, 6))
    sns.barplot(
        data=grid_counts,
        x="cluster_kmeans",
        y="share",
        hue="Grid",
        ax=axis,
    )
    axis.set(
        title="Cluster frequency by grid",
        xlabel="K-means cluster",
        ylabel="Share of grid-days",
    )
    figure.tight_layout()
    figure.savefig(FIGURES_DIR / "cluster_frequency_by_grid.png", dpi=180)
    plt.close(figure)

    yearly = (
        frame.groupby(["Year", "Grid", "cluster_kmeans"], observed=True)
        .size()
        .rename("days")
        .reset_index()
    )
    yearly["share"] = yearly["days"] / yearly.groupby(["Year", "Grid"])[
        "days"
    ].transform("sum")
    yearly.to_csv(TABLES_DIR / "cluster_frequency_by_year_grid.csv", index=False)


def save_peak_temperature(frame: pd.DataFrame) -> None:
    figure, axis = plt.subplots(figsize=(10, 6))
    sns.scatterplot(
        data=frame,
        x="mean_temperature_c",
        y="daily_peak_mw",
        hue="cluster_kmeans",
        style="Grid",
        alpha=0.35,
        s=22,
        palette="tab10",
        ax=axis,
    )
    axis.set(
        title="Peak demand and mean temperature by cluster",
        xlabel="Daily mean temperature (°C; city proxy)",
        ylabel="Daily peak demand (MW)",
    )
    figure.tight_layout()
    figure.savefig(FIGURES_DIR / "peak_demand_temperature.png", dpi=180)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create clustering figures and tables.")
    parser.add_argument("--profiles", type=Path, default=DAILY_PROFILES)
    parser.add_argument(
        "--assignments",
        type=Path,
        default=PROCESSED_DIR / "cluster_assignments.csv",
    )
    args = parser.parse_args()

    ensure_output_dirs()
    sns.set_theme(style="whitegrid", context="talk")
    profiles = load_profiles(args.profiles)
    assignments = pd.read_csv(args.assignments, parse_dates=["Date"])
    frame = profiles.merge(
        assignments[["ProfileID", "cluster_kmeans", "cluster_hdbscan"]],
        on="ProfileID",
        validate="one_to_one",
    )
    save_cluster_curves(frame)
    save_cluster_frequencies(frame)
    save_peak_temperature(frame)
    print(f"Wrote figures to {FIGURES_DIR}")


if __name__ == "__main__":
    main()
