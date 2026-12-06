# Test fixtures — SAMPLE DATA, NOT LIVE API RESPONSES

Every JSON file in this directory is a hand-written sample shaped like a
real CoinMarketCap API payload. The numbers are illustrative only; they
are **not** recorded live responses and must not be quoted as real market
data. They exist so the parsing and verdict tests can run offline,
without an API key.

- `quote_btc.json` — large-cap, modest move, weak-to-moderate volume → MIXED
- `quote_sol.json` — large move backed by strong volume, aligned momentum → REAL_MOVE
- `quote_noise.json` — fictional small-cap pumping on thin volume → LIKELY_NOISE + warnings
- `trending.json` — trending/latest shape, 3 entries
- `listings.json` — listings/latest shape, 5 entries with mixed 24h changes
