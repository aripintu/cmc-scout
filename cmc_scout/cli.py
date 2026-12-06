"""CMC Scout CLI.

Usage:
  cmc-scout check <SYMBOL>     verdict + the numbers behind it
  cmc-scout trending           trending assets, gainers and losers

The API key comes from the CMC_API_KEY environment variable only.
"""

from __future__ import annotations

import argparse
import sys

from .client import CMCAPIError, CMCClient, CMCConfigError, EP_QUOTES
from .parse import parse_listings, parse_quote, parse_trending, top_gainers, top_losers
from .verdict import build_verdict


def cmd_check(args: argparse.Namespace) -> int:
    client = CMCClient()
    quote = parse_quote(client.quotes_latest(args.symbol), args.symbol)
    v = build_verdict(quote)

    print(f"CMC Scout — {quote.name} ({quote.symbol})")
    print(f"  Price        : ${quote.price:,.4f}")
    print(f"  Change 1h/24h/7d : {quote.percent_change_1h:+.2f}% / "
          f"{quote.percent_change_24h:+.2f}% / {quote.percent_change_7d:+.2f}%")
    print(f"  Market cap   : ${quote.market_cap:,.0f}")
    print(f"  Volume 24h   : ${quote.volume_24h:,.0f} ({v.volume_ratio:.1%} of market cap)")
    print()
    print(f"  VERDICT: {v.label}  (evidence score {v.score}/5)")
    print(f"  {v.summary}")
    if v.signals:
        print("  Signals:")
        for s in v.signals:
            print(f"    + {s}")
    if v.warnings:
        print("  Warnings:")
        for w in v.warnings:
            print(f"    ! {w}")
    print(f"  Source: CoinMarketCap {EP_QUOTES}")
    return 0


def cmd_trending(args: argparse.Namespace) -> int:
    client = CMCClient()
    trending = parse_trending(client.trending_latest(limit=args.limit))
    listings = parse_listings(client.listings_latest(limit=100))

    print("Trending now:")
    for e in trending:
        print(f"  {e.symbol:<8} ${e.price:>12,.4f}  {e.percent_change_24h:+.2f}% (24h)")
    print("Top gainers (top 100 by market cap):")
    for e in top_gainers(listings):
        print(f"  {e.symbol:<8} {e.percent_change_24h:+.2f}% (24h)")
    print("Top losers (top 100 by market cap):")
    for e in top_losers(listings):
        print(f"  {e.symbol:<8} {e.percent_change_24h:+.2f}% (24h)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cmc-scout", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="verdict for one symbol, e.g. cmc-scout check SOL")
    p_check.add_argument("symbol", help="asset symbol, e.g. BTC, ETH, SOL")
    p_check.set_defaults(func=cmd_check)

    p_trend = sub.add_parser("trending", help="trending assets + gainers/losers")
    p_trend.add_argument("--limit", type=int, default=10)
    p_trend.set_defaults(func=cmd_trending)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CMCConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except CMCAPIError as exc:
        print(f"API error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
