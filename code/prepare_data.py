from __future__ import annotations

from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data/raw"
PROCESSED_DIR = ROOT / "data/processed"
NGCP_FILE = RAW_DIR / "ngcp_hourly_demand_per_grid.xlsx"

GRID_CONFIG = {
    "Luzon": {
        "sheet": "LUZON HOURLY LOAD 2013-2025",
        "weather_file": RAW_DIR / "open_meteo_manila_2013_2025.json",
        "weather_location": "Metro Manila proxy",
        "latitude": 14.5995,
        "longitude": 120.9842,
    },
    "Visayas": {
        "sheet": "VISAYAS HOURLY LOAD 2013-2025",
        "weather_file": RAW_DIR / "open_meteo_cebu_2013_2025.json",
        "weather_location": "Cebu City proxy",
        "latitude": 10.3157,
        "longitude": 123.8854,
    },
    "Mindanao": {
        "sheet": "MINDANAO HOURLY LOAD 2013-2025",
        "weather_file": RAW_DIR / "open_meteo_davao_2013_2025.json",
        "weather_location": "Davao City proxy",
        "latitude": 7.1907,
        "longitude": 125.4553,
    },
}


def file_hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_ngcp() -> pd.DataFrame:
    workbook = load_workbook(NGCP_FILE, read_only=True, data_only=True)
    frames: list[pd.DataFrame] = []

    for grid, config in GRID_CONFIG.items():
        worksheet = workbook[config["sheet"]]
        records: list[dict[str, object]] = []
        for row in worksheet.iter_rows(values_only=True):
            date_value = row[0]
            if not isinstance(date_value, datetime):
                continue
            for hour_number, demand in enumerate(row[1:25], start=1):
                records.append(
                    {
                        "Timestamp": date_value + timedelta(hours=hour_number - 1),
                        "Grid": grid,
                        "Demand_MW": demand,
                        "NGCP_Hour_Number": hour_number,
                    }
                )
        frame = pd.DataFrame.from_records(records)
        frame["Demand_MW"] = pd.to_numeric(frame["Demand_MW"], errors="coerce")
        frames.append(frame)

    demand = pd.concat(frames, ignore_index=True)
    return demand.sort_values(["Grid", "Timestamp"]).reset_index(drop=True)


def read_weather() -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for grid, config in GRID_CONFIG.items():
        payload = json.loads(config["weather_file"].read_text(encoding="utf-8"))
        frame = pd.DataFrame(
            {
                "Timestamp": pd.to_datetime(payload["hourly"]["time"]),
                "Temperature_C": payload["hourly"]["temperature_2m"],
            }
        )
        frame["Grid"] = grid
        frame["Weather_Location"] = config["weather_location"]
        frame["Latitude"] = config["latitude"]
        frame["Longitude"] = config["longitude"]
        frames.append(frame)

    weather = pd.concat(frames, ignore_index=True)
    weather["Temperature_C"] = pd.to_numeric(weather["Temperature_C"], errors="coerce")
    return weather.sort_values(["Grid", "Timestamp"]).reset_index(drop=True)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    demand = read_ngcp()
    weather = read_weather()
    merged = demand.merge(
        weather,
        on=["Timestamp", "Grid"],
        how="left",
        validate="one_to_one",
    )

    demand_path = PROCESSED_DIR / "ngcp_hourly_demand_2013_2025.csv"
    weather_path = PROCESSED_DIR / "open_meteo_hourly_temperature_2013_2025.csv"
    merged_path = PROCESSED_DIR / "philippines_demand_temperature_2013_2025.csv"
    demand.to_csv(demand_path, index=False)
    weather.to_csv(weather_path, index=False)
    merged.to_csv(merged_path, index=False)

    manifest = {
        "created_date": "2026-12-01",
        "ngcp_source": "https://ngcp.ph/Attachment-Uploads/operations/Hourly%20Demand%20per%20Grid.xlsx",
        "ngcp_sha256": file_hash(NGCP_FILE),
        "open_meteo_source": "https://archive-api.open-meteo.com/v1/archive",
        "coverage": {
            "start": merged["Timestamp"].min().isoformat(),
            "end": merged["Timestamp"].max().isoformat(),
        },
        "rows": {
            "demand": int(len(demand)),
            "weather": int(len(weather)),
            "merged": int(len(merged)),
        },
        "grids": GRID_CONFIG,
        "hour_mapping": "NGCP hour number 1-24 mapped to local timestamps 00:00-23:00 on the stated date.",
        "important_assumption": "Each grid uses one representative city as a weather proxy; temperatures are not grid-wide averages.",
        "files": {
            "demand": demand_path.name,
            "weather": weather_path.name,
            "merged": merged_path.name,
        },
    }
    for config in manifest["grids"].values():
        config["weather_file"] = Path(config["weather_file"]).name
    (ROOT / "data/source_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    print(f"Demand: {demand.shape}")
    print(f"Weather: {weather.shape}")
    print(f"Merged: {merged.shape}")
    print(merged.groupby("Grid")[["Demand_MW", "Temperature_C"]].count())


if __name__ == "__main__":
    main()
