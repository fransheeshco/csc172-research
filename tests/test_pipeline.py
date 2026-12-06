from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from audit_data import audit_hourly  # noqa: E402
from build_profiles import build_daily_profiles  # noqa: E402
from cluster_profiles import nearest_centroid_labels  # noqa: E402


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        timestamps = pd.date_range("2025-01-01", periods=48, freq="h")
        self.hourly = pd.DataFrame(
            {
                "Timestamp": timestamps,
                "Grid": "Luzon",
                "Demand_MW": 1000 + 100 * np.sin(2 * np.pi * timestamps.hour / 24),
                "NGCP_Hour_Number": timestamps.hour + 1,
                "Temperature_C": 27 + np.cos(2 * np.pi * timestamps.hour / 24),
            }
        )

    def test_audit_accepts_complete_hourly_data(self) -> None:
        audited, outputs = audit_hourly(self.hourly)
        self.assertEqual(int(audited["any_flag"].sum()), 0)
        self.assertEqual(outputs["report"]["complete_days"], 2)

    def test_profile_builder_creates_normalized_days(self) -> None:
        profiles, report = build_daily_profiles(self.hourly)
        self.assertEqual(len(profiles), 2)
        shape_columns = [f"shape_h{hour:02d}" for hour in range(24)]
        np.testing.assert_allclose(profiles[shape_columns].mean(axis=1), 0, atol=1e-12)
        self.assertEqual(report["excluded_grid_days"], 0)

    def test_flagged_mindanao_value_excludes_its_day(self) -> None:
        frame = self.hourly.copy()
        frame["Grid"] = "Mindanao"
        frame.loc[0, "Demand_MW"] = 9807
        profiles, report = build_daily_profiles(frame)
        self.assertEqual(len(profiles), 1)
        self.assertEqual(report["excluded_grid_days"], 1)

    def test_nearest_centroid_assignment(self) -> None:
        values = np.array([[0.0, 0.0], [9.0, 10.0]])
        centroids = np.array([[0.0, 1.0], [10.0, 10.0]])
        np.testing.assert_array_equal(
            nearest_centroid_labels(values, centroids), np.array([0, 1])
        )


if __name__ == "__main__":
    unittest.main()
