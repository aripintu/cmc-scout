"""Verdict-logic tests — deterministic expectations from sample fixtures."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cmc_scout.parse import Quote, parse_quote
from cmc_scout.verdict import build_verdict, volume_strength

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load_quote(name: str, symbol: str) -> Quote:
    return parse_quote(json.loads((FIXTURES / name).read_text()), symbol)


def make_quote(**overrides) -> Quote:
    base = dict(
        symbol="TST", name="Test Token", price=100.0, market_cap=1_000_000_000,
        volume_24h=50_000_000, percent_change_1h=0.1, percent_change_24h=0.2,
        percent_change_7d=0.3,
    )
    base.update(overrides)
    return Quote(**base)


class TestVolumeStrength(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(volume_strength(0.25), "very_strong")
        self.assertEqual(volume_strength(0.12), "strong")
        self.assertEqual(volume_strength(0.05), "moderate")
        self.assertEqual(volume_strength(0.005), "weak")


class TestVerdictsFromFixtures(unittest.TestCase):
    def test_sol_is_real_move(self):
        v = build_verdict(load_quote("quote_sol.json", "SOL"))
        self.assertEqual(v.label, "REAL_MOVE")
        self.assertEqual(v.direction, "up")
        self.assertEqual(v.volume_strength, "strong")
        self.assertEqual(v.score, 5)
        self.assertEqual(v.warnings, [])

    def test_btc_is_mixed(self):
        v = build_verdict(load_quote("quote_btc.json", "BTC"))
        self.assertEqual(v.label, "MIXED")
        self.assertEqual(v.direction, "up")

    def test_noise_token_is_likely_noise_with_warnings(self):
        v = build_verdict(load_quote("quote_noise.json", "XYZ"))
        self.assertEqual(v.label, "LIKELY_NOISE")
        self.assertTrue(any("thin volume" in w for w in v.warnings))
        self.assertTrue(any("Small market cap" in w for w in v.warnings))


class TestVerdictsSynthetic(unittest.TestCase):
    def test_quiet_market(self):
        v = build_verdict(make_quote(volume_24h=2_000_000))  # ratio 0.002 = weak
        self.assertEqual(v.label, "QUIET")
        self.assertEqual(v.direction, "flat")

    def test_down_move_with_backing_is_real(self):
        v = build_verdict(make_quote(
            percent_change_1h=-1.2, percent_change_24h=-7.5,
            percent_change_7d=-12.0, volume_24h=150_000_000,  # ratio 0.15 = strong
        ))
        self.assertEqual(v.label, "REAL_MOVE")
        self.assertEqual(v.direction, "down")

    def test_churn_warning(self):
        v = build_verdict(make_quote(volume_24h=600_000_000))  # ratio 0.60
        self.assertTrue(any("wash trading" in w for w in v.warnings))

    def test_zero_market_cap_does_not_crash(self):
        v = build_verdict(make_quote(market_cap=0.0, volume_24h=0.0))
        self.assertEqual(v.volume_ratio, 0.0)


if __name__ == "__main__":
    unittest.main()
