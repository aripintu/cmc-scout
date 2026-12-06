"""Parsing of CoinMarketCap API payloads into plain dataclasses.

Kept separate from the client so parsing can be unit-tested against
recorded fixtures with no network and no API key.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Quote:
    symbol: str
    name: str
    price: float
    market_cap: float
    volume_24h: float
    percent_change_1h: float
    percent_change_24h: float
    percent_change_7d: float
    circulating_supply: float | None = None
    last_updated: str | None = None


@dataclass
class MarketEntry:
    symbol: str
    name: str
    price: float
    percent_change_24h: float
    market_cap: float
    volume_24h: float


def _usd_quote(entry: dict) -> dict:
    return (entry.get("quote") or {}).get("USD") or {}


def parse_quote(payload: dict, symbol: str) -> Quote:
    """Extract a Quote for `symbol` from a quotes/latest payload.

    The v2 endpoint keys `data` by symbol; the value is normally an
    object, but can be a list when several assets share a symbol —
    in that case the first (highest market cap) entry wins.
    """
    data = payload.get("data") or {}
    entry = data.get(symbol.upper())
    if isinstance(entry, list):
        entry = entry[0] if entry else None
    if not entry:
        raise ValueError(f"symbol {symbol!r} not present in quotes payload")
    q = _usd_quote(entry)
    return Quote(
        symbol=entry.get("symbol", symbol.upper()),
        name=entry.get("name", ""),
        price=float(q.get("price") or 0.0),
        market_cap=float(q.get("market_cap") or 0.0),
        volume_24h=float(q.get("volume_24h") or 0.0),
        percent_change_1h=float(q.get("percent_change_1h") or 0.0),
        percent_change_24h=float(q.get("percent_change_24h") or 0.0),
        percent_change_7d=float(q.get("percent_change_7d") or 0.0),
        circulating_supply=entry.get("circulating_supply"),
        last_updated=q.get("last_updated") or entry.get("last_updated"),
    )


def _entries(payload: dict) -> list[MarketEntry]:
    out = []
    for entry in payload.get("data") or []:
        q = _usd_quote(entry)
        out.append(
            MarketEntry(
                symbol=entry.get("symbol", ""),
                name=entry.get("name", ""),
                price=float(q.get("price") or 0.0),
                percent_change_24h=float(q.get("percent_change_24h") or 0.0),
                market_cap=float(q.get("market_cap") or 0.0),
                volume_24h=float(q.get("volume_24h") or 0.0),
            )
        )
    return out


def parse_trending(payload: dict) -> list[MarketEntry]:
    """Trending assets from a trending/latest payload (order preserved)."""
    return _entries(payload)


def parse_listings(payload: dict) -> list[MarketEntry]:
    """Top-by-market-cap assets from a listings/latest payload."""
    return _entries(payload)


def top_gainers(entries: list[MarketEntry], n: int = 5) -> list[MarketEntry]:
    return sorted(entries, key=lambda e: e.percent_change_24h, reverse=True)[:n]


def top_losers(entries: list[MarketEntry], n: int = 5) -> list[MarketEntry]:
    return sorted(entries, key=lambda e: e.percent_change_24h)[:n]
