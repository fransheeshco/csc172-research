# Literature review

## Established research area

Clustering daily electricity-load curves is an established method for turning long time series into representative demand profiles. Prior work has applied K-means, hierarchical clustering, fuzzy clustering, spectral clustering, mixture models, and other approaches to national grids, distribution systems, industries, and individual customers.

The method is useful because averaging suppresses variation. A single mean curve may combine weekday, weekend, holiday, seasonal, and abnormal behavior into a profile that is not representative of any actual operating day. Clustering instead identifies recurring groups of similarly shaped days.

Ferraro et al. compared daily electrical load clustering across eight European countries and emphasized physically interpretable load-shape features. Tsekouras et al. used pattern-recognition methods to identify typical daily profiles for large electricity customers. Haben et al. compared clustering approaches for demand-side management and showed that aggregation can suppress diversity in electricity-use patterns.

## Philippine precedent

Clustering has been applied in a narrower Philippine setting. Navarro and Navarro used K-means to group customer load profiles from a Philippine distribution company during the COVID-19 pandemic. Their study demonstrates local relevance, but its unit of analysis and scope differ from this project: it focuses on customer profiles within one distribution context rather than system-level daily demand across Luzon, Visayas, and Mindanao over 2013–2025.

Philippine planning documents also use load profiles and load-duration curves to distinguish baseload, mid-merit, and peaking needs. This study extends that planning logic by identifying several recurring curves from the observed data instead of relying on one average or manually selected representative profile.

## Research gap and contribution

The clustering algorithms themselves are not novel. The proposed contribution is a validated, long-term taxonomy of Philippine system-demand days with four distinguishing features:

1. comparison of all three major grids;
2. a common hourly dataset spanning 2013–2025;
3. separation of demand shape from demand magnitude; and
4. interpretation using calendar, temperature, grid, anomaly, and temporal-frequency information.

The novelty claim should remain cautious until a systematic literature search is complete. The current evidence supports the statement that closely related methods exist internationally and in narrower Philippine applications, while an equivalent published three-grid, system-level study has not yet been identified.

## Why clustering is important

Forecasting estimates future demand. Clustering identifies the distinct operating situations that forecasting models and planners must handle. Representative demand-day types can support generation and storage studies, renewable integration, demand response, anomaly review, and specialized forecasts. Rare or unclustered days may also expose disruptions, extreme events, or data-quality problems.

## Methodological implications from prior work

The literature supports several safeguards for this study:

- compare several algorithms rather than treating K-means as automatically optimal;
- test more than one normalization and distance choice;
- use internal validity metrics together with stability and interpretability;
- evaluate whether the clusters add information beyond weekday/weekend labels;
- retain magnitude statistics after shape normalization; and
- treat anomalous days as research objects rather than automatically discarding them.

Full citation records are available in [`references.bib`](references.bib).
