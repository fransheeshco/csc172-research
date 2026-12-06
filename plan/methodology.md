# Proposed methodology

## 1. Audit the data

Verify chronological completeness, duplicates, missing hours, units, timestamp conventions, and implausible values. Preserve source values and quarantine rather than silently correct questionable observations. The flagged Mindanao value of 9,807 MW should remain outside clean modelling until verified.

## 2. Construct daily profiles

Represent each complete grid-day as a vector of 24 hourly demand values. Keep the grid, date, calendar labels, weather summaries, and data-quality flags as metadata.

## 3. Separate shape from magnitude

Use normalized daily profiles for the primary shape analysis so clusters are not determined only by grid size or demand growth. Retain daily mean, maximum, minimum, energy, load factor, variability, peak time, and ramp rates for interpretation.

Run a sensitivity analysis that includes magnitude because a 3,000 MW day and a 12,000 MW day may have similar normalized shapes but different planning consequences.

## 4. Compare methods

- K-means as the interpretable baseline.
- Hierarchical clustering to examine relationships among pattern families.
- HDBSCAN as an exploratory check for irregular clusters and noise points.

Test appropriate distance measures and normalization choices. Consider correlation distance or time-series distances if small shifts in peak time materially affect the results.

## 5. Select and validate the solution

Use silhouette score and Davies–Bouldin index together with:

- cluster size and operational interpretability;
- bootstrap or resampling stability;
- sensitivity to preprocessing and algorithm choices;
- held-out-year assignment or another time-aware validation; and
- comparison against weekday/weekend/holiday categories.

The final number of clusters will be selected from the combined evidence rather than fixed beforehand.

## 6. Interpret the clusters

Describe each cluster using its mean curve, dispersion, magnitude statistics, ramping, peak time, grid, year, temperature, season, and calendar status. Review rare and unclustered days as possible extreme-demand events, disruptions, or data-quality issues.

## 7. Analyze change over time

Estimate yearly and grid-specific cluster frequencies. Treat the COVID-19 period and other structural changes explicitly rather than assuming that all years are exchangeable.

## Important limitations

- Metro Manila, Cebu City, and Davao City temperatures are proxies, not grid-wide weather measures.
- Unsupervised clusters are descriptive constructs and require substantive interpretation.
- Internal validity scores do not establish policy usefulness by themselves.
- Normalization removes magnitude information unless it is deliberately restored during interpretation.
