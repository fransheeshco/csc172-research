from __future__ import annotations

import argparse
from pathlib import Path

import holidays
import numpy as np
import pandas as pd

from common import (
    DAILY_PROFILES,
    HOUR_COLUMNS,
    MERGED_DATA,
    NORMALIZED_COLUMNS,
    ensure_output_dirs,
    load_hourly,
    season_from_month,
    write_json,
)


def build_daily_profiles(hourly: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    frame = hourly.copy()
    frame["Date"] = frame["Timestamp"].dt.normalize()
    frame["Hour"] = frame["Timestamp"].dt.hour
    frame["flagged_value"] = frame["Grid"].eq("Mindanao") & frame["Demand_MW"].eq(9807)
    frame["valid_for_shape"] = (
        frame["Demand_MW"].notna()
        & frame["Demand_MW"].gt(0)
        & ~frame["flagged_value"]
    )

    duplicate_days = frame.loc[
        frame.duplicated(["Grid", "Timestamp"], keep=False), ["Grid", "Date"]
    ].drop_duplicates()
    duplicate_keys = set(map(tuple, duplicate_days.to_numpy()))

    valid = frame.loc[frame["valid_for_shape"]].copy()
    demand_wide = valid.pivot_table(
        index=["Grid", "Date"], columns="Hour", values="Demand_MW", aggfunc="first"
    ).reindex(columns=range(24))
    demand_wide.columns = HOUR_COLUMNS

    complete = demand_wide.notna().all(axis=1)
    if duplicate_keys:
        duplicate_index = pd.MultiIndex.from_tuples(duplicate_keys, names=["Grid", "Date"])
        complete &= ~demand_wide.index.isin(duplicate_index)
    demand_wide = demand_wide.loc[complete].copy()

    values = demand_wide.to_numpy(dtype=float)
    daily_mean = values.mean(axis=1)
    normalized = values / daily_mean[:, None] - 1.0
    normalized_frame = pd.DataFrame(
        normalized, index=demand_wide.index, columns=NORMALIZED_COLUMNS
    )

    differences = np.diff(values, axis=1)
    features = pd.DataFrame(index=demand_wide.index)
    features["daily_mean_mw"] = daily_mean
    features["daily_min_mw"] = values.min(axis=1)
    features["daily_peak_mw"] = values.max(axis=1)
    features["daily_energy_mwh"] = values.sum(axis=1)
    features["daily_std_mw"] = values.std(axis=1, ddof=0)
    features["load_factor"] = daily_mean / values.max(axis=1)
    features["peak_hour"] = values.argmax(axis=1)
    features["minimum_hour"] = values.argmin(axis=1)
    features["max_ramp_up_mw"] = differences.max(axis=1)
    features["max_ramp_down_mw"] = differences.min(axis=1)
    features["mean_temperature_c"] = (
        frame.groupby(["Grid", "Date"], observed=True)["Temperature_C"].mean()
    )
    features["max_temperature_c"] = (
        frame.groupby(["Grid", "Date"], observed=True)["Temperature_C"].max()
    )

    profiles = pd.concat([demand_wide, normalized_frame, features], axis=1).reset_index()
    profiles["Year"] = profiles["Date"].dt.year
    profiles["Month"] = profiles["Date"].dt.month
    profiles["DayOfWeek"] = profiles["Date"].dt.day_name()
    profiles["IsWeekend"] = profiles["Date"].dt.dayofweek.ge(5)
    profiles["Season"] = profiles["Month"].map(season_from_month)

    years = sorted(profiles["Year"].unique().tolist())
    ph_holidays = holidays.PH(years=years)
    profiles["IsHoliday"] = profiles["Date"].dt.date.map(lambda value: value in ph_holidays)
    profiles["HolidayName"] = profiles["Date"].dt.date.map(
        lambda value: ph_holidays.get(value, "")
    )

    profiles = profiles.sort_values(["Grid", "Date"]).reset_index(drop=True)
    profiles.insert(0, "ProfileID", np.arange(len(profiles), dtype=int))

    total_grid_days = frame[["Grid", "Date"]].drop_duplicates().shape[0]
    report: dict[str, object] = {
        "hourly_rows": int(len(frame)),
        "total_grid_days": int(total_grid_days),
        "complete_profiles": int(len(profiles)),
        "excluded_grid_days": int(total_grid_days - len(profiles)),
        "normalization": "hourly demand divided by daily mean, minus one",
        "profile_columns": NORMALIZED_COLUMNS,
    }
    return profiles, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build complete 24-hour demand profiles.")
    parser.add_argument("--input", type=Path, default=MERGED_DATA)
    parser.add_argument("--output", type=Path, default=DAILY_PROFILES)
    args = parser.parse_args()

    ensure_output_dirs()
    profiles, report = build_daily_profiles(load_hourly(args.input))
    profiles.to_csv(args.output, index=False)
    write_json(report, args.output.with_suffix(".metadata.json"))
    print(f"Wrote {len(profiles):,} complete daily profiles to {args.output}")


if __name__ == "__main__":
    main()
