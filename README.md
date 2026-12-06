# Philippine Electricity Demand Clustering

This repository studies recurring 24-hour electricity-demand patterns across the Luzon, Visayas, and Mindanao grids from 2013 to 2025.

The project asks a different question from conventional load forecasting. Instead of predicting only how much electricity will be needed, it identifies the distinct kinds of demand days that repeatedly occur, when they occur, and how their frequency differs by grid, calendar conditions, temperature, and year.

## Why this research matters

An average demand curve can hide operationally important differences among weekdays, weekends, holidays, hot-weather days, rare peaks, and disruptions. Clustering reduces thousands of daily curves to a small set of representative demand patterns that can support:

- grid, generation, and storage planning;
- renewable-energy integration;
- peak management and demand response;
- anomaly and disruption identification;
- cluster-specific load forecasting; and
- comparison of long-term changes across the three Philippine grids.

The novelty is the empirical scope rather than a new clustering algorithm: a long-term, system-level comparison of recurring daily demand shapes across all three major Philippine grids.

## Research questions

The main question is: **What distinct and recurring 24-hour electricity-demand patterns can be identified across Luzon, Visayas, and Mindanao from 2013 to 2025?**

Supporting questions examine differences in peak timing, magnitude, daily energy, variability, grid distribution, temperature and calendar associations, rare events, and changes in cluster frequency over time.

## Repository guide

- [`literature/`](literature/) — prior research and bibliography.
- [`plan/`](plan/) — concept note, methodology, milestones, and original PDF.
- [`code/`](code/) — reproducible Python pipeline.
- [`notebooks/`](notebooks/) — exploratory and explanatory notebooks.
- [`data/`](data/) — documented raw and processed datasets tracked with Git LFS.
- [`results/`](results/) — generated figures and tables.

## Data and Git LFS

The data files are tracked through [Git LFS](https://git-lfs.com/). To clone the repository without immediately downloading the datasets:

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/fransheeshco/csc172-research.git
cd csc172-research
```

Fetch only the merged analysis table when it is needed:

```bash
git lfs pull --include="data/processed/philippines_demand_temperature_2013_2025.csv"
```

Fetch all tracked datasets with `git lfs pull`. See [`data/README.md`](data/README.md) for provenance and limitations.

## Reproducible pipeline

Create a Python environment and install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python code/run_pipeline.py
```

The pipeline audits the merged hourly table, builds complete normalized daily profiles, compares K-means, sampled hierarchical clustering, and HDBSCAN, validates the solutions, and produces figures and summary tables. Run `python code/prepare_data.py` first only when rebuilding the merged hourly data from the raw source files.

Individual stages can also be run separately:

```bash
python code/audit_data.py
python code/build_profiles.py
python code/cluster_profiles.py
python code/validate_clusters.py
python code/visualize_results.py
```

Automated checks use Python's standard test runner:

```bash
python -m unittest discover -s tests -v
```

## Status

The reproducible analysis pipeline is implemented. Any generated cluster solution remains exploratory until its substantive interpretation is reviewed and documented.
