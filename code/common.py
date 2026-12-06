from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
RESULTS_DIR = ROOT / "results"
TABLES_DIR = RESULTS_DIR / "tables"
FIGURES_DIR = RESULTS_DIR / "figures"

MERGED_DATA = PROCESSED_DIR / "philippines_demand_temperature_2013_2025.csv"
DAILY_PROFILES = PROCESSED_DIR / "daily_demand_profiles.csv"

HOUR_COLUMNS = [f"demand_h{hour:02d}" for hour in range(24)]
NORMALIZED_COLUMNS = [f"shape_h{hour:02d}" for hour in range(24)]


def ensure_output_dirs() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def load_hourly(path: Path = MERGED_DATA) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=["Timestamp"])
    required = {
        "Timestamp",
        "Grid",
        "Demand_MW",
        "NGCP_Hour_Number",
        "Temperature_C",
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required hourly columns: {sorted(missing)}")
    frame["Demand_MW"] = pd.to_numeric(frame["Demand_MW"], errors="coerce")
    frame["Temperature_C"] = pd.to_numeric(frame["Temperature_C"], errors="coerce")
    frame["NGCP_Hour_Number"] = pd.to_numeric(
        frame["NGCP_Hour_Number"], errors="coerce"
    ).astype("Int64")
    return frame.sort_values(["Grid", "Timestamp"]).reset_index(drop=True)


def load_profiles(path: Path = DAILY_PROFILES) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=["Date"])
    missing = set(NORMALIZED_COLUMNS).difference(frame.columns)
    if missing:
        raise ValueError(f"Missing normalized profile columns: {sorted(missing)}")
    return frame


def shape_matrix(frame: pd.DataFrame) -> np.ndarray:
    return frame[NORMALIZED_COLUMNS].to_numpy(dtype=float)


def write_json(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def season_from_month(month: int) -> str:
    # PAGASA's broad seasonal division: dry from December to May, wet from June to November.
    return "dry" if month in {12, 1, 2, 3, 4, 5} else "wet"
