"""Direction and fallback rules of the score and the support trigger. Run: .venv/bin/python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import ta_engine  # noqa: E402
from detailed_scorer import score_ticker  # noqa: E402
from event_filter import detect_support_proximity  # noqa: E402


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



class FailedIndicators(unittest.TestCase):
    """A failed indicator falls back to zeros; that must not earn points."""

    def labels(self, patch_name):
        with mock.patch.object(ta_engine, patch_name, side_effect=ValueError("boom")):
            return " | ".join(score_ticker("X", bars(100.0))[1])

    def test_failed_bollinger_gives_no_bb_points(self):
        self.assertIn("BB midline", " | ".join(score_ticker("X", bars(100.5))[1]))
        self.assertNotIn("BB midline", self.labels("calculate_bollinger"))

    def test_failed_support_resistance_gives_no_support_points(self):
        self.assertNotIn("Near support", self.labels("calculate_support_resistance"))


class SupportProximityTrigger(unittest.TestCase):
    def test_at_or_just_above_support_triggers(self):
        self.assertTrue(detect_support_proximity(bars(99.0)))
        self.assertTrue(detect_support_proximity(bars(100.5)))

    def test_below_support_does_not_trigger(self):
        self.assertFalse(detect_support_proximity(bars(98.0)))

    def test_far_above_support_does_not_trigger(self):
        self.assertFalse(detect_support_proximity(bars(103.0)))


if __name__ == "__main__":
    unittest.main()
