# CMC Scout

**Is this token move real, or just noise?**

CMC Scout is a small agent tool built on the CoinMarketCap API. Give it a
token symbol and it pulls the live quote and produces a structured,
deterministic verdict: which way the price is moving, how strongly volume
backs the move relative to market cap, whether momentum agrees across
1h / 24h / 7d, and risk warnings (thin volume, small market cap, abnormal
churn). No LLM call happens inside the verdict — the same market data
always yields the same verdict, and the logic is fully covered by unit
tests.

It ships in two forms:

- **MCP server** — exposes the three tools below to any MCP-compatible
  LLM client (Claude Desktop, Cursor, …), so an agent can answer
  "is this move real?" with live numbers instead of vibes.
- **CLI** — `cmc-scout check SOL` prints the verdict and the numbers
  behind it, with the source endpoint on every line.

Built for the **Build with CMC: API Hackathon (Round 2)** on DoraHacks,
track **AI Agents & Automation**.

## Demo

▶️ [Watch the 2-minute demo](demo/cmc-scout-demo.mp4) — live CLI verdict
for SOL, the MCP server listing its three tools, and a live
`cmc_verdict` call over stdio.

## MCP tools

| Tool | What it does |
| --- | --- |
| `cmc_quote(symbol)` | Latest price, market cap, 24h volume, 1h/24h/7d % changes for one asset |
| `cmc_trending(limit)` | Trending assets + top gainers/losers among the top 100 by market cap |
| `cmc_verdict(symbol)` | The "real move or noise?" verdict: label, evidence score (0–5), signals, warnings |

Verdict labels: `REAL_MOVE`, `MIXED`, `LIKELY_NOISE`, `QUIET`. A big
move on thin volume is hard-capped to `LIKELY_NOISE` — a pump with no
volume behind it is exactly what this tool is built to catch.

## CoinMarketCap endpoints used (explicit list)

- `GET /v2/cryptocurrency/quotes/latest` — price, market cap, volume,
  % changes (used by `cmc_quote` and `cmc_verdict`)
- `GET /v1/cryptocurrency/trending/latest` — trending assets (used by
  `cmc_trending`; see the note below — this endpoint is currently
  returning 403 on the key's plan)
- `GET /v1/cryptocurrency/listings/latest` — top-100 listings, used for
  gainers/losers (`cmc_trending`, CLI `trending`)
- `GET /v1/global-metrics/quotes/latest` — overall market context
  (total market cap, BTC dominance)

## Live evidence (real API calls, 6 Dec 2026 ~08:14 WIB)

Raw responses are in [`evidence/`](evidence/) — request and response,
unedited.

```text
$ cmc-scout check SOL
CMC Scout — Solana (SOL)
  Price        : $57.6090
  Change 1h/24h/7d : +1.58% / +2.09% / -17.94%
  Market cap   : $34,165,423,936
  Volume 24h   : $7,187,574,891 (21.0% of market cap)

  VERDICT: MIXED  (evidence score 3/5)
  SOL is up +2.09% in 24h on very_strong volume (21.0% of market cap):
  the move has some backing but the evidence is incomplete.
  Signals:
    + Meaningful 24h move: +2.09%
    + Volume backs the move: 24h volume is 21.0% of market cap (very_strong)
  Source: CoinMarketCap /v2/cryptocurrency/quotes/latest
```

```text
$ cmc-scout check BTC
CMC Scout — Bitcoin (BTC)
  Price        : $43,167.4422
  Change 1h/24h/7d : +0.03% / -2.91% / -27.04%
  Market cap   : $868,525,699,088
  Volume 24h   : $77,995,911,502 (9.0% of market cap)

  VERDICT: MIXED  (evidence score 2/5)
  BTC is down -2.91% in 24h on moderate volume (9.0% of market cap):
  the move has some backing but the evidence is incomplete.
  Source: CoinMarketCap /v2/cryptocurrency/quotes/latest
```

Top gainers in the top 100 by market cap, same morning
(`evidence/listings-gainers-live.json`):

| Symbol | 24h change | Price |
| --- | --- | --- |
| STRK | +89.00% | $0.0650 |
| ALGO | +29.09% | $0.1279 |
| HBAR | +21.11% | $0.0524 |
| ASTER | +13.94% | $0.3893 |
| PIEVERSE | +13.60% | $3.0975 |

Market context that morning: total market cap $1,608B (−1.90% in 24h),
BTC dominance 54.0% (`evidence/2026-12-06/global-metrics-live.json`).

MCP stdio handshake, verified live
(`evidence/2026-12-06/mcp-handshake.jsonl`): `initialize` → server
answers, `tools/list` → exactly three tools
(`cmc_quote`, `cmc_trending`, `cmc_verdict`), `tools/call cmc_verdict
SOL` → live verdict `MIXED`, score 3/5, price $57.8952, data timestamp
`2026-12-06T01:18:02Z`.

## What the API made possible — and where it got in the way

**Made possible:** quotes, listings and global metrics all worked
immediately on the key created for this hackathon, with generous
responses — one quotes call returns price, market cap, volume and three
time windows, which is exactly the evidence a verdict needs. The API
needed no approval queue and no card, so the whole tool was built and
verified against live data in a day.

**Got in the way:** `/v1/cryptocurrency/trending/latest` returns
**HTTP 403** on this key. Retested 6 Dec ~08:20 WIB, about 16 hours
after registering for the hackathon — still 403, with the exact API
message "Your API Key subscription plan doesn't support this
endpoint.", while quotes,
listings and global metrics on the same key succeed, so it is a
per-endpoint plan restriction, not a broken key: the free Basic plan
does not include the trending endpoint, and the event Startup-tier
upgrade had not attached to the pre-existing key yet. Consequence in
this codebase: `cmc_trending` and CLI `trending` currently fail on the
trending half of the call (the gainers/losers half, from listings,
works). If the upgrade attaches, no code change is needed — the tool
starts working as written. The raw 403 is saved in
`evidence/trending-error.txt`.

## Setup

Requirements: Python 3.10+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The API key is read **only** from the environment — never hardcoded,
never committed, never logged:

```bash
export CMC_API_KEY=<your key from https://pro.coinmarketcap.com>
```

## Run

CLI:

```bash
.venv/bin/python -m cmc_scout.cli check SOL
.venv/bin/python -m cmc_scout.cli trending
# or, after `pip install -e .`:
cmc-scout check SOL
```

MCP server (stdio transport, for MCP clients such as Claude Desktop / Cursor):

```bash
CMC_API_KEY=<key> .venv/bin/python -m cmc_scout.server
```

## Tests

Tests run fully offline against clearly-labelled sample fixtures in
`tests/fixtures/` (see `tests/fixtures/FIXTURES.md`) — no API key needed:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

15 tests, all passing: quote parsing (fields, case-insensitive symbol
lookup, missing symbol), listings parsing (gainers/losers ordering,
trending order), the verdict logic (volume-strength bands, thin-volume
cap, churn warning, quiet market, zero market cap safety), and client
error mapping (HTTP 403 and network failures surface as clean
`CMCAPIError`s instead of tracebacks).

## Project layout

```
cmc_scout/
  client.py   CMC API client (stdlib HTTP, key from env only)
  parse.py    payload -> dataclasses (pure, testable)
  verdict.py  deterministic verdict logic (pure, testable)
  server.py   MCP server exposing cmc_quote / cmc_trending / cmc_verdict
  cli.py      cmc-scout command line interface
tests/
  fixtures/   sample payloads (NOT live data)
  test_parse.py
  test_verdict.py
evidence/     real API responses from 5–6 Dec 2026 (live verification)
demo/         2-minute demo video (cmc-scout-demo.mp4)
```

## License

MIT — see [LICENSE](LICENSE).
