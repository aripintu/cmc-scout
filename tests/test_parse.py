"""Parsing tests — run entirely against sample fixtures, no network, no key."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cmc_scout.parse import parse_listings, parse_quote, parse_trending, top_gainers, top_losers

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


class TestParseQuote(unittest.TestCase):
    def test_btc_fields(self):
        q = parse_quote(load("quote_btc.json"), "BTC")
        self.assertEqual(q.symbol, "BTC")
        self.assertEqual(q.name, "Bitcoin")
        self.assertAlmostEqual(q.price, 97412.55)
        self.assertAlmostEqual(q.percent_change_24h, 2.84)
        self.assertAlmostEqual(q.market_cap, 1932400000000)
        self.assertAlmostEqual(q.volume_24h, 48215000000)

    def test_symbol_lookup_is_case_insensitive(self):
        q = parse_quote(load("quote_sol.json"), "sol")
        self.assertEqual(q.symbol, "SOL")

    def test_missing_symbol_raises(self):
        with self.assertRaises(ValueError):
            parse_quote(load("quote_btc.json"), "DOGE")


class TestParseLists(unittest.TestCase):
    def test_trending_order_and_fields(self):
        entries = parse_trending(load("trending.json"))
        self.assertEqual([e.symbol for e in entries], ["SOL", "BTC", "ETH"])
        self.assertAlmostEqual(entries[0].percent_change_24h, 9.62)

    def test_gainers_and_losers(self):
        entries = parse_listings(load("listings.json"))
        gainers = top_gainers(entries, n=2)
        losers = top_losers(entries, n=2)
        self.assertEqual([e.symbol for e in gainers], ["SOL", "ADA"])
        self.assertEqual([e.symbol for e in losers], ["XRP", "ETH"])


if __name__ == "__main__":
    unittest.main()
