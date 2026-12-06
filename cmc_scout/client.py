"""Minimal CoinMarketCap API client (standard library only).

The API key is read ONLY from the CMC_API_KEY environment variable.
It is never hardcoded, never logged, and never written to disk.

Endpoints used (see README.md for the explicit list):
  - /v2/cryptocurrency/quotes/latest
  - /v1/cryptocurrency/trending/latest
  - /v1/cryptocurrency/listings/latest
  - /v1/global-metrics/quotes/latest   (optional market context)
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://pro-api.coinmarketcap.com"

EP_QUOTES = "/v2/cryptocurrency/quotes/latest"
EP_TRENDING = "/v1/cryptocurrency/trending/latest"
EP_LISTINGS = "/v1/cryptocurrency/listings/latest"
EP_GLOBAL = "/v1/global-metrics/quotes/latest"


class CMCConfigError(RuntimeError):
    """Raised when the client is not configured (e.g. no API key)."""


class CMCAPIError(RuntimeError):
    """Raised when the CMC API returns an error status."""


def get_api_key() -> str:
    key = os.environ.get("CMC_API_KEY", "").strip()
    if not key:
        raise CMCConfigError(
            "CMC_API_KEY environment variable is not set. "
            "Get a key at https://pro.coinmarketcap.com and export it: "
            "export CMC_API_KEY=<your key>"
        )
    return key


def _urllib_fetch(url: str, headers: dict) -> dict:
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


class CMCClient:
    """Thin wrapper around the CMC Pro API.

    `fetch` is injectable so tests can run against recorded fixtures
    without a live key or network access.
    """

    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL, fetch=None):
        self._api_key = api_key if api_key is not None else get_api_key()
        self._base_url = base_url.rstrip("/")
        self._fetch = fetch or _urllib_fetch

    def get(self, path: str, params: dict | None = None) -> dict:
        query = urllib.parse.urlencode(params or {})
        url = f"{self._base_url}{path}" + (f"?{query}" if query else "")
        headers = {
            "Accepts": "application/json",
            "X-CMC_PRO_API_KEY": self._api_key,
        }
        try:
            payload = self._fetch(url, headers)
        except urllib.error.HTTPError as exc:
            try:
                body = json.loads(exc.read().decode("utf-8"))
                message = (body.get("status") or {}).get("error_message") or exc.reason
            except Exception:
                message = exc.reason
            raise CMCAPIError(f"CMC API HTTP {exc.code}: {message}") from exc
        except urllib.error.URLError as exc:
            raise CMCAPIError(f"CMC API network error: {exc.reason}") from exc
        status = payload.get("status") or {}
        if status.get("error_code") not in (0, None):
            raise CMCAPIError(
                f"CMC API error {status.get('error_code')}: {status.get('error_message')}"
            )
        return payload

    # -- Endpoint helpers -------------------------------------------------

    def quotes_latest(self, symbol: str) -> dict:
        """Raw payload from /v2/cryptocurrency/quotes/latest for one symbol."""
        return self.get(EP_QUOTES, {"symbol": symbol.upper(), "convert": "USD"})

    def trending_latest(self, limit: int = 10) -> dict:
        """Raw payload from /v1/cryptocurrency/trending/latest."""
        return self.get(EP_TRENDING, {"limit": limit, "convert": "USD"})

    def listings_latest(self, limit: int = 100) -> dict:
        """Raw payload from /v1/cryptocurrency/listings/latest (top by market cap)."""
        return self.get(
            EP_LISTINGS,
            {"start": 1, "limit": limit, "convert": "USD", "sort": "market_cap"},
        )

    def global_metrics(self) -> dict:
        """Raw payload from /v1/global-metrics/quotes/latest."""
        return self.get(EP_GLOBAL, {"convert": "USD"})
