"""Direction rules of the score. Run: .venv/bin/python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from detailed_scorer import score_ticker  # noqa: E402


def bars(last_close: float, last_volume: float = 1000) -> pd.DataFrame:
    """80 flat bars between 99 and 101 (support 99, resistance 101), then one last bar."""
    close = [100.0] * 80 + [last_close]
    return pd.DataFrame({
        "Open": close,
        "High": [101.0] * 80 + [max(last_close, 100.0)],
        "Low": [99.0] * 80 + [min(last_close, 100.0)],
        "Close": close,
        "Volume": [1000.0] * 80 + [last_volume],
    }, index=pd.bdate_range("2025-01-01", periods=81))


class DirectionRules(unittest.TestCase):
    def labels(self, *args, timeframe="daily"):
        return " | ".join(score_ticker("X", bars(*args), timeframe=timeframe)[1])

    def test_break_below_support_gets_no_support_or_breakout_points(self):
        for tf in ("daily", "4h"):
            for volume in (1000, 5000):
                text = self.labels(95.0, volume, timeframe=tf)
                self.assertNotIn("Near support", text)
                self.assertNotIn("reakout", text)

    def test_break_above_resistance_still_gets_breakout_points(self):
        self.assertIn("Volume-confirmed breakout", self.labels(103.0, 5000))
        self.assertIn("Breakout (low volume", self.labels(103.0, 1000))

    def test_support_points_at_and_just_above_support(self):
        self.assertIn("Near support", self.labels(99.0))
        self.assertIn("Near support", self.labels(100.0))

    def test_no_support_points_far_above_support(self):
        self.assertNotIn("Near support", self.labels(110.0))


if __name__ == "__main__":
    unittest.main()
