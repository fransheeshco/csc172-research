# Code

The Python scripts in this folder form the authoritative reproducible pipeline.

Planned execution order:

1. `prepare_data.py` — rebuild the hourly demand, weather, and merged tables from raw inputs.
2. `audit_data.py` — check timestamps, completeness, duplicates, and anomalies.
3. `build_profiles.py` — construct daily vectors and descriptive features.
4. `cluster_profiles.py` — fit the candidate clustering methods.
5. `validate_clusters.py` — compare validity, stability, and sensitivity.
6. `visualize_results.py` — produce final figures and tables.

Only the existing data-preparation logic is included in the initial repository build. The remaining scripts belong to the research implementation phase and should not contain fabricated placeholder results.
