from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, HDBSCAN, KMeans
from sklearn.metrics import davies_bouldin_score, silhouette_score

from common import (
    DAILY_PROFILES,
    NORMALIZED_COLUMNS,
    PROCESSED_DIR,
    TABLES_DIR,
    ensure_output_dirs,
    load_profiles,
    shape_matrix,
    write_json,
)


def candidate_kmeans(
    values: np.ndarray, k_values: range, random_state: int
) -> tuple[pd.DataFrame, dict[int, KMeans]]:
    records: list[dict[str, float | int]] = []
    models: dict[int, KMeans] = {}
    for k in k_values:
        model = KMeans(n_clusters=k, n_init=20, random_state=random_state)
        labels = model.fit_predict(values)
        records.append(
            {
                "method": "kmeans",
                "k": k,
                "silhouette": silhouette_score(values, labels),
                "davies_bouldin": davies_bouldin_score(values, labels),
                "inertia": model.inertia_,
                "smallest_cluster": int(np.bincount(labels).min()),
            }
        )
        models[k] = model
    return pd.DataFrame(records), models


def nearest_centroid_labels(values: np.ndarray, centroids: np.ndarray) -> np.ndarray:
    squared = ((values[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
    return squared.argmin(axis=1)


def hierarchical_labels(
    values: np.ndarray,
    k: int,
    random_state: int,
    max_sample: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(random_state)
    if len(values) > max_sample:
        sample_indices = np.sort(rng.choice(len(values), size=max_sample, replace=False))
    else:
        sample_indices = np.arange(len(values))
    sample = values[sample_indices]
    sample_labels = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(sample)
    centroids = np.vstack([sample[sample_labels == label].mean(axis=0) for label in range(k)])
    labels = nearest_centroid_labels(values, centroids)
    return labels, centroids, sample_indices


def fit_clusters(
    profiles: pd.DataFrame,
    min_k: int = 2,
    max_k: int = 10,
    random_state: int = 172,
    hierarchical_sample: int = 5000,
    hdbscan_min_cluster_size: int = 100,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    values = shape_matrix(profiles)
    metrics, models = candidate_kmeans(
        values, range(min_k, max_k + 1), random_state=random_state
    )
    best_row = metrics.sort_values(
        ["silhouette", "davies_bouldin"], ascending=[False, True]
    ).iloc[0]
    best_k = int(best_row["k"])
    kmeans = models[best_k]
    kmeans_labels = kmeans.labels_.astype(int)

    hierarchical, hierarchical_centroids, sample_indices = hierarchical_labels(
        values,
        k=best_k,
        random_state=random_state,
        max_sample=hierarchical_sample,
    )
    metrics = pd.concat(
        [
            metrics,
            pd.DataFrame(
                [
                    {
                        "method": "hierarchical_ward_sampled",
                        "k": best_k,
                        "silhouette": silhouette_score(values, hierarchical),
                        "davies_bouldin": davies_bouldin_score(values, hierarchical),
                        "inertia": np.nan,
                        "smallest_cluster": int(np.bincount(hierarchical).min()),
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    hdbscan = HDBSCAN(
        min_cluster_size=hdbscan_min_cluster_size,
        min_samples=max(10, hdbscan_min_cluster_size // 5),
        metric="euclidean",
        store_centers="centroid",
        copy=True,
    )
    hdbscan_labels = hdbscan.fit_predict(values).astype(int)
    non_noise = hdbscan_labels >= 0
    hdbscan_clusters = int(len(set(hdbscan_labels[non_noise])))
    if hdbscan_clusters >= 2 and non_noise.sum() > hdbscan_clusters:
        hdb_silhouette = silhouette_score(values[non_noise], hdbscan_labels[non_noise])
        hdb_db = davies_bouldin_score(values[non_noise], hdbscan_labels[non_noise])
    else:
        hdb_silhouette = np.nan
        hdb_db = np.nan
    metrics = pd.concat(
        [
            metrics,
            pd.DataFrame(
                [
                    {
                        "method": "hdbscan",
                        "k": hdbscan_clusters,
                        "silhouette": hdb_silhouette,
                        "davies_bouldin": hdb_db,
                        "inertia": np.nan,
                        "smallest_cluster": (
                            int(np.bincount(hdbscan_labels[non_noise]).min())
                            if non_noise.any()
                            else 0
                        ),
                        "noise_points": int((~non_noise).sum()),
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    assignments = profiles[
        [
            "ProfileID",
            "Grid",
            "Date",
            "Year",
            "IsWeekend",
            "IsHoliday",
            "Season",
            "daily_mean_mw",
            "daily_peak_mw",
            "daily_energy_mwh",
            "peak_hour",
            "mean_temperature_c",
        ]
    ].copy()
    assignments["cluster_kmeans"] = kmeans_labels
    assignments["cluster_hierarchical"] = hierarchical
    assignments["cluster_hdbscan"] = hdbscan_labels

    artifacts: dict[str, object] = {
        "best_k": best_k,
        "normalization_columns": NORMALIZED_COLUMNS,
        "kmeans": kmeans,
        "hierarchical_centroids": hierarchical_centroids,
        "hierarchical_sample_indices": sample_indices,
        "hdbscan": hdbscan,
        "random_state": random_state,
    }
    return assignments, metrics, artifacts


def main() -> None:
    parser = argparse.ArgumentParser(description="Cluster normalized daily demand profiles.")
    parser.add_argument("--profiles", type=Path, default=DAILY_PROFILES)
    parser.add_argument("--min-k", type=int, default=2)
    parser.add_argument("--max-k", type=int, default=10)
    parser.add_argument("--hierarchical-sample", type=int, default=5000)
    parser.add_argument("--hdbscan-min-cluster-size", type=int, default=100)
    parser.add_argument("--random-state", type=int, default=172)
    args = parser.parse_args()
    if args.min_k < 2 or args.max_k < args.min_k:
        parser.error("Require 2 <= min-k <= max-k")

    ensure_output_dirs()
    profiles = load_profiles(args.profiles)
    assignments, metrics, artifacts = fit_clusters(
        profiles,
        min_k=args.min_k,
        max_k=args.max_k,
        random_state=args.random_state,
        hierarchical_sample=args.hierarchical_sample,
        hdbscan_min_cluster_size=args.hdbscan_min_cluster_size,
    )
    assignments.to_csv(PROCESSED_DIR / "cluster_assignments.csv", index=False)
    metrics.to_csv(TABLES_DIR / "cluster_candidate_metrics.csv", index=False)
    joblib.dump(artifacts, PROCESSED_DIR / "cluster_models.joblib")
    write_json(
        {
            "selected_k": artifacts["best_k"],
            "selection_rule": "highest K-means silhouette; Davies-Bouldin breaks ties",
            "hierarchical_method": "Ward clustering on a reproducible sample, followed by nearest-centroid assignment",
            "hdbscan_noise_label": -1,
        },
        TABLES_DIR / "cluster_run_metadata.json",
    )
    print(f"Selected K-means k={artifacts['best_k']} for {len(profiles):,} profiles.")


if __name__ == "__main__":
    main()
