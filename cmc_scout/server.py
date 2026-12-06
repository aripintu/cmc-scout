"""CMC Scout MCP server (stdio transport).

Exposes three tools to any MCP client / LLM:
  - cmc_quote(symbol)    raw quote facts for one asset
  - cmc_trending(limit)  trending assets + top gainers/losers
  - cmc_verdict(symbol)  deterministic "real move or noise?" verdict

Run:  CMC_API_KEY=<key> python -m cmc_scout.server
"""

from __future__ import annotations

from dataclasses import asdict

from mcp.server.fastmcp import FastMCP

from . import client as cmc_client
from .parse import parse_listings, parse_quote, parse_trending, top_gainers, top_losers
from .verdict import build_verdict

mcp = FastMCP("cmc-scout")

_client: cmc_client.CMCClient | None = None


def _get_client() -> cmc_client.CMCClient:
    """Lazy client so importing this module never requires a key."""
    global _client
    if _client is None:
        _client = cmc_client.CMCClient()
    return _client


@mcp.tool()
def cmc_quote(symbol: str) -> dict:
    """Get the latest quote for one crypto asset from CoinMarketCap.

    Returns price, market cap, 24h volume and 1h/24h/7d percent changes.
    Source endpoint: /v2/cryptocurrency/quotes/latest
    """
    payload = _get_client().quotes_latest(symbol)
    quote = parse_quote(payload, symbol)
    result = asdict(quote)
    result["source_endpoint"] = cmc_client.EP_QUOTES
    return result


@mcp.tool()
def cmc_trending(limit: int = 10) -> dict:
    """Get trending assets plus top gainers and losers from CoinMarketCap.

    Source endpoints: /v1/cryptocurrency/trending/latest and
    /v1/cryptocurrency/listings/latest
    """
    client = _get_client()
    trending = parse_trending(client.trending_latest(limit=limit))
    listings = parse_listings(client.listings_latest(limit=100))
    return {
        "trending": [asdict(e) for e in trending],
        "top_gainers": [asdict(e) for e in top_gainers(listings)],
        "top_losers": [asdict(e) for e in top_losers(listings)],
        "source_endpoints": [cmc_client.EP_TRENDING, cmc_client.EP_LISTINGS],
    }


@mcp.tool()
def cmc_verdict(symbol: str) -> dict:
    """Judge whether an asset's latest move is real or just noise.

    Deterministic analysis of the CoinMarketCap quote: move direction,
    volume strength relative to market cap, momentum agreement across
    1h/24h/7d, and risk warnings (thin volume, small cap, churn).
    Source endpoint: /v2/cryptocurrency/quotes/latest
    """
    payload = _get_client().quotes_latest(symbol)
    quote = parse_quote(payload, symbol)
    verdict = build_verdict(quote)
    result = asdict(verdict)
    result["quote"] = asdict(quote)
    result["source_endpoint"] = cmc_client.EP_QUOTES
    return result


def main() -> None:
    mcp.run()  # stdio transport by default


if __name__ == "__main__":
    main()
