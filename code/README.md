# Code

The Python scripts in this folder form the authoritative reproducible pipeline.

Planned execution order:

1. `prepare_data.py` — rebuild the hourly demand, weather, and merged tables from raw inputs.
2. `audit_data.py` — check timestamps, completeness, duplicates, and anomalies.
3. `build_profiles.py` — construct daily vectors and descriptive features.
4. `cluster_profiles.py` — fit the candidate clustering methods.
5. `validate_clusters.py` — compare validity, stability, and sensitivity.
6. `visualize_results.py` — produce final figures and tables.

Run every analysis stage with:

```bash
python code/run_pipeline.py
```

The hierarchical comparison uses Ward clustering on a reproducible sample and assigns all remaining profiles to the nearest sampled cluster centroid. This avoids the quadratic memory cost of fitting a full agglomerative model to more than 14,000 profiles. HDBSCAN labels noise as `-1`.

Generated analysis tables and models are written to `data/processed/` and `results/tables/`; figures are written to `results/figures/`.
