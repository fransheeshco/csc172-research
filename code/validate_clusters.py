from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    adjusted_mutual_info_score,
    davies_bouldin_score,
    normalized_mutual_info_score,
    silhouette_score,
)

from common import (
    DAILY_PROFILES,
    PROCESSED_DIR,
    TABLES_DIR,
    ensure_output_dirs,
    load_profiles,
    shape_matrix,
    write_json,
)


def stability_scores(
    values: np.ndarray,
    reference_labels: np.ndarray,
    k: int,
    repeats: int,
    random_state: int,
) -> list[float]:
    scores: list[float] = []
    for offset in range(repeats):
        labels = KMeans(
            n_clusters=k,
            n_init=10,
            random_state=random_state + offset + 1,
        ).fit_predict(values)
        scores.append(adjusted_rand_score(reference_labels, labels))
    return scores


def validate(
    profiles: pd.DataFrame,
    assignments: pd.DataFrame,
    repeats: int,
    random_state: int,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    merged = profiles.merge(
        assignments[["ProfileID", "cluster_kmeans", "cluster_hierarchical", "cluster_hdbscan"]],
        on="ProfileID",
        validate="one_to_one",
    )
    values = shape_matrix(merged)
    kmeans_labels = merged["cluster_kmeans"].to_numpy(dtype=int)
    k = int(np.unique(kmeans_labels).size)

    validation_records: list[dict[str, object]] = []
    for method, column in {
        "kmeans": "cluster_kmeans",
        "hierarchical": "cluster_hierarchical",
        "hdbscan": "cluster_hdbscan",
    }.items():
        labels = merged[column].to_numpy(dtype=int)
        mask = labels >= 0
        n_clusters = int(np.unique(labels[mask]).size)
        valid = mask.sum() > n_clusters and n_clusters >= 2
        validation_records.append(
            {
                "method": method,
                "profiles_evaluated": int(mask.sum()),
                "noise_profiles": int((~mask).sum()),
                "clusters": n_clusters,
                "silhouette": silhouette_score(values[mask], labels[mask]) if valid else np.nan,
                "davies_bouldin": (
                    davies_bouldin_score(values[mask], labels[mask]) if valid else np.nan
                ),
                "agreement_with_kmeans_ari": (
                    adjusted_rand_score(kmeans_labels[mask], labels[mask])
                    if mask.any()
                    else np.nan
                ),
            }
        )

    calendar_label = np.where(
        merged["IsHoliday"].astype(bool),
        "holiday",
        np.where(merged["IsWeekend"].astype(bool), "weekend", "weekday"),
    )
    calendar_nmi = normalized_mutual_info_score(calendar_label, kmeans_labels)
    calendar_ami = adjusted_mutual_info_score(calendar_label, kmeans_labels)

    stability = stability_scores(values, kmeans_labels, k, repeats, random_state)
    latest_year = int(merged["Year"].max())
    training_mask = merged["Year"].lt(latest_year).to_numpy()
    holdout_mask = ~training_mask
    holdout_model = KMeans(n_clusters=k, n_init=20, random_state=random_state).fit(
        values[training_mask]
    )
    holdout_labels = holdout_model.predict(values[holdout_mask])
    holdout_distances = holdout_model.transform(values[holdout_mask]).min(axis=1)

    cluster_summary = (
        merged.groupby("cluster_kmeans", observed=True)
        .agg(
            profiles=("ProfileID", "size"),
            grids=("Grid", "nunique"),
            first_date=("Date", "min"),
            last_date=("Date", "max"),
            mean_demand_mw=("daily_mean_mw", "mean"),
            mean_peak_mw=("daily_peak_mw", "mean"),
            mean_energy_mwh=("daily_energy_mwh", "mean"),
            mean_peak_hour=("peak_hour", "mean"),
            mean_temperature_c=("mean_temperature_c", "mean"),
            weekend_share=("IsWeekend", "mean"),
            holiday_share=("IsHoliday", "mean"),
        )
        .reset_index()
    )

    report: dict[str, object] = {
        "kmeans_k": k,
        "random_seed_stability_ari": {
            "repeats": repeats,
            "mean": float(np.mean(stability)),
            "minimum": float(np.min(stability)),
            "scores": stability,
        },
        "calendar_association": {
            "categories": ["weekday", "weekend", "holiday"],
            "normalized_mutual_information": float(calendar_nmi),
            "adjusted_mutual_information": float(calendar_ami),
        },
        "held_out_year": {
            "year": latest_year,
            "profiles": int(holdout_mask.sum()),
            "assigned_cluster_counts": {
                str(label): int(count)
                for label, count in zip(*np.unique(holdout_labels, return_counts=True))
            },
            "mean_nearest_centroid_distance": float(holdout_distances.mean()),
            "p95_nearest_centroid_distance": float(np.quantile(holdout_distances, 0.95)),
        },
    }
    return pd.DataFrame(validation_records), cluster_summary, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate clustering solutions.")
    parser.add_argument("--profiles", type=Path, default=DAILY_PROFILES)
    parser.add_argument(
        "--assignments",
        type=Path,
        default=PROCESSED_DIR / "cluster_assignments.csv",
    )
    parser.add_argument("--stability-repeats", type=int, default=10)
    parser.add_argument("--random-state", type=int, default=172)
    args = parser.parse_args()

    ensure_output_dirs()
    profiles = load_profiles(args.profiles)
    assignments = pd.read_csv(args.assignments, parse_dates=["Date"])
    metrics, summary, report = validate(
        profiles,
        assignments,
        repeats=args.stability_repeats,
        random_state=args.random_state,
    )
    metrics.to_csv(TABLES_DIR / "cluster_validation_metrics.csv", index=False)
    summary.to_csv(TABLES_DIR / "cluster_summary.csv", index=False)
    write_json(report, TABLES_DIR / "cluster_validation_report.json")
    print(f"Validated {len(profiles):,} profiles across {len(summary)} K-means clusters.")


if __name__ == "__main__":
    main()
