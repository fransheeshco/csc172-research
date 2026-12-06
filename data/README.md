# Philippine hourly electricity demand and temperature

This folder combines two sources for educational exploratory analysis:

1. NGCP hourly demand per grid for Luzon, Visayas, and Mindanao, 2013–2025.
2. Open-Meteo historical hourly 2 m temperature for representative locations: Metro Manila, Cebu City, and Davao City.

## Layout

- `raw/` contains the original NGCP workbook and Open-Meteo JSON responses.
- `processed/` contains the normalized hourly demand, temperature, and merged analysis tables.
- `source_manifest.json` records source URLs, coordinates, checksums, coverage, and row counts.

All raw and processed datasets are tracked with Git LFS. A pointer-only clone avoids downloading them until required:

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/fransheeshco/csc172-research.git
```

`processed/philippines_demand_temperature_2013_2025.csv` is the merged analysis table. Weather locations are proxies rather than grid-wide averages. NGCP hour numbers 1–24 are mapped to local timestamps 00:00–23:00 on each stated date because the workbook does not document whether the values represent hour-start or hour-ending intervals.

Run `python code/prepare_data.py` to rebuild the processed files from the raw inputs.

The analysis pipeline adds these reproducible derived artifacts to `processed/`:

- `daily_demand_profiles.csv` and its metadata;
- `cluster_assignments.csv`; and
- `cluster_models.joblib`.

The model file records the fitted exploratory solutions and the exact profile columns used. It can always be regenerated with `python code/cluster_profiles.py`.
