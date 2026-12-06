from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from common import MERGED_DATA, TABLES_DIR, ensure_output_dirs, load_hourly, write_json


EXPECTED_GRIDS = {"Luzon", "Visayas", "Mindanao"}


def audit_hourly(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    work = frame.copy()
    work["Date"] = work["Timestamp"].dt.normalize()
    work["Hour"] = work["Timestamp"].dt.hour
    work["Year"] = work["Timestamp"].dt.year

    duplicate_mask = work.duplicated(["Grid", "Timestamp"], keep=False)
    missing_demand = work["Demand_MW"].isna()
    missing_temperature = work["Temperature_C"].isna()
    nonpositive_demand = work["Demand_MW"].le(0) & work["Demand_MW"].notna()
    invalid_hour_number = ~work["NGCP_Hour_Number"].between(1, 24, inclusive="both")
    hour_mismatch = work["NGCP_Hour_Number"].ne(work["Hour"] + 1)
    flagged_mindanao_9807 = work["Grid"].eq("Mindanao") & work["Demand_MW"].eq(9807)
    group_median = work.groupby(["Grid", "Year"], observed=True)["Demand_MW"].transform(
        "median"
    )
    absolute_deviation = (work["Demand_MW"] - group_median).abs()
    group_mad = absolute_deviation.groupby(
        [work["Grid"], work["Year"]], observed=True
    ).transform("median")
    robust_modified_z = 0.6745 * absolute_deviation / group_mad.replace(0, np.nan)
    robust_outlier = robust_modified_z.gt(8)

    work["duplicate_grid_timestamp"] = duplicate_mask
    work["missing_demand"] = missing_demand
    work["missing_temperature"] = missing_temperature
    work["nonpositive_demand"] = nonpositive_demand
    work["invalid_hour_number"] = invalid_hour_number
    work["hour_number_mismatch"] = hour_mismatch
    work["flagged_mindanao_9807"] = flagged_mindanao_9807
    work["robust_outlier_grid_year"] = robust_outlier
    work["robust_modified_z"] = robust_modified_z

    flag_columns = [
        "duplicate_grid_timestamp",
        "missing_demand",
        "missing_temperature",
        "nonpositive_demand",
        "invalid_hour_number",
        "hour_number_mismatch",
        "flagged_mindanao_9807",
        "robust_outlier_grid_year",
    ]
    work["any_flag"] = work[flag_columns].any(axis=1)

    daily_counts = (
        work.groupby(["Grid", "Date"], observed=True)
        .agg(
            row_count=("Timestamp", "size"),
            unique_hours=("Hour", "nunique"),
            flagged_rows=("any_flag", "sum"),
        )
        .reset_index()
    )
    daily_counts["complete_24_hours"] = (
        daily_counts["row_count"].eq(24) & daily_counts["unique_hours"].eq(24)
    )

    expected_ranges: dict[str, dict[str, object]] = {}
    missing_timestamps: list[pd.DataFrame] = []
    for grid, group in work.groupby("Grid", observed=True):
        start = group["Timestamp"].min()
        end = group["Timestamp"].max()
        expected = pd.date_range(start, end, freq="h")
        observed = pd.DatetimeIndex(group["Timestamp"].dropna().unique())
        missing = expected.difference(observed)
        expected_ranges[str(grid)] = {
            "start": start,
            "end": end,
            "expected_hours": len(expected),
            "observed_rows": len(group),
            "missing_timestamps": len(missing),
        }
        if len(missing):
            missing_timestamps.append(pd.DataFrame({"Grid": grid, "Timestamp": missing}))

    missing_frame = (
        pd.concat(missing_timestamps, ignore_index=True)
        if missing_timestamps
        else pd.DataFrame(columns=["Grid", "Timestamp"])
    )

    grid_stats = (
        work.groupby("Grid", observed=True)
        .agg(
            rows=("Timestamp", "size"),
            start=("Timestamp", "min"),
            end=("Timestamp", "max"),
            demand_min_mw=("Demand_MW", "min"),
            demand_max_mw=("Demand_MW", "max"),
            demand_mean_mw=("Demand_MW", "mean"),
            temperature_min_c=("Temperature_C", "min"),
            temperature_max_c=("Temperature_C", "max"),
            flagged_rows=("any_flag", "sum"),
        )
        .reset_index()
    )

    report: dict[str, object] = {
        "source": str(MERGED_DATA),
        "rows": int(len(work)),
        "grids_found": sorted(work["Grid"].dropna().unique().tolist()),
        "expected_grids_present": set(work["Grid"].dropna()) == EXPECTED_GRIDS,
        "flag_counts": {column: int(work[column].sum()) for column in flag_columns},
        "complete_days": int(daily_counts["complete_24_hours"].sum()),
        "incomplete_days": int((~daily_counts["complete_24_hours"]).sum()),
        "days_with_flagged_rows": int(daily_counts["flagged_rows"].gt(0).sum()),
        "grid_ranges": expected_ranges,
    }

    return work, {
        "report": report,
        "daily_counts": daily_counts,
        "missing_timestamps": missing_frame,
        "grid_stats": grid_stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit the merged hourly demand dataset.")
    parser.add_argument("--input", type=Path, default=MERGED_DATA)
    args = parser.parse_args()

    ensure_output_dirs()
    hourly = load_hourly(args.input)
    audited, outputs = audit_hourly(hourly)

    flagged = audited.loc[audited["any_flag"]].copy()
    flagged.to_csv(TABLES_DIR / "audit_flagged_rows.csv", index=False)
    outputs["daily_counts"].to_csv(TABLES_DIR / "audit_daily_completeness.csv", index=False)
    outputs["missing_timestamps"].to_csv(
        TABLES_DIR / "audit_missing_timestamps.csv", index=False
    )
    outputs["grid_stats"].to_csv(TABLES_DIR / "audit_grid_summary.csv", index=False)
    write_json(outputs["report"], TABLES_DIR / "audit_report.json")

    print(f"Audited {len(audited):,} hourly rows.")
    print(f"Flagged {len(flagged):,} rows.")
    print(f"Report: {TABLES_DIR / 'audit_report.json'}")


if __name__ == "__main__":
    main()
