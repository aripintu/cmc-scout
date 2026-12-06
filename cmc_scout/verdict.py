"""Deterministic verdict logic: is this move real, or just noise?

Pure functions over a parsed Quote — no LLM call, no network.
The same input always produces the same verdict, which makes the
logic fully unit-testable and the tool's answers reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .parse import Quote

# -- Thresholds -----------------------------------------------------------
FLAT_BAND_PCT = 0.5            # |% change 24h| below this counts as "flat"
QUIET_MOVE_PCT = 1.0           # below this (with weak volume) => QUIET
THIN_VOLUME_RATIO = 0.01       # volume_24h / market_cap below this is thin
SMALL_CAP_USD = 10_000_000     # market cap below this = manipulation-prone
EXTREME_7D_PCT = 30.0          # |% change 7d| above this = extreme volatility
REVERSAL_1H_PCT = 3.0          # |% change 1h| against the 24h trend
CHURN_RATIO = 0.50             # 24h volume above this share of mcap is churn


@dataclass
class Verdict:
    symbol: str
    label: str                 # REAL_MOVE | MIXED | LIKELY_NOISE | QUIET
    direction: str             # up | down | flat
    volume_strength: str       # very_strong | strong | moderate | weak
    volume_ratio: float        # volume_24h / market_cap
    score: int                 # 0..5 evidence score behind the label
    signals: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    summary: str = ""


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)


def volume_strength(ratio: float) -> str:
    if ratio >= 0.20:
        return "very_strong"
    if ratio >= 0.10:
        return "strong"
    if ratio >= 0.03:
        return "moderate"
    return "weak"


def build_verdict(q: Quote) -> Verdict:
    pct24 = q.percent_change_24h
    direction = "up" if pct24 > FLAT_BAND_PCT else "down" if pct24 < -FLAT_BAND_PCT else "flat"
    ratio = (q.volume_24h / q.market_cap) if q.market_cap else 0.0
    strength = volume_strength(ratio)

    signals: list[str] = []
    warnings: list[str] = []
    score = 0

    # -- Move size ---------------------------------------------------------
    if abs(pct24) >= 5:
        score += 2
        signals.append(f"Large 24h move: {pct24:+.2f}%")
    elif abs(pct24) >= 2:
        score += 1
        signals.append(f"Meaningful 24h move: {pct24:+.2f}%")
    else:
        signals.append(f"Small 24h move: {pct24:+.2f}%")

    # -- Volume backing ------------------------------------------------------
    if strength in ("strong", "very_strong"):
        score += 2
        signals.append(
            f"Volume backs the move: 24h volume is {ratio:.1%} of market cap ({strength})"
        )
    elif strength == "moderate":
        score += 1
        signals.append(f"Volume is moderate: {ratio:.1%} of market cap")
    else:
        signals.append(f"Volume is weak: only {ratio:.2%} of market cap traded in 24h")

    # -- Momentum agreement across windows -----------------------------------
    signs = {_sign(q.percent_change_1h), _sign(pct24), _sign(q.percent_change_7d)}
    if direction != "flat" and signs == {_sign(pct24)}:
        score += 1
        signals.append("Momentum agrees across 1h / 24h / 7d windows")
    elif direction != "flat" and _sign(q.percent_change_1h) == -_sign(pct24):
        signals.append("1h momentum disagrees with the 24h direction")

    # -- Warnings --------------------------------------------------------------
    thin_volume_move = False
    if abs(pct24) >= 5 and ratio < THIN_VOLUME_RATIO:
        thin_volume_move = True
        warnings.append(
            f"Price moved {pct24:+.2f}% on very thin volume "
            f"({ratio:.2%} of market cap) — the move is fragile and easy to push around"
        )
    if abs(q.percent_change_1h) >= REVERSAL_1H_PCT and _sign(q.percent_change_1h) == -_sign(pct24) and direction != "flat":
        warnings.append("Short-term (1h) reversal against the 24h trend — momentum may be fading")
    if abs(q.percent_change_7d) >= EXTREME_7D_PCT:
        warnings.append(f"Extreme 7d move ({q.percent_change_7d:+.2f}%) — elevated volatility")
    if 0 < q.market_cap < SMALL_CAP_USD:
        warnings.append(
            f"Small market cap (${q.market_cap:,.0f}) — higher manipulation risk, treat moves with suspicion"
        )
    if ratio >= CHURN_RATIO:
        warnings.append(
            f"24h volume is {ratio:.0%} of market cap — unusual churn; check for wash trading"
        )

    # -- Label -------------------------------------------------------------------
    if abs(pct24) < QUIET_MOVE_PCT and strength == "weak":
        label = "QUIET"
    elif thin_volume_move:
        label = "LIKELY_NOISE"
    elif score >= 4:
        label = "REAL_MOVE"
    elif score >= 2:
        label = "MIXED"
    else:
        label = "LIKELY_NOISE"

    label_text = {
        "REAL_MOVE": "the move looks real — size, volume and momentum line up",
        "MIXED": "the move has some backing but the evidence is incomplete",
        "LIKELY_NOISE": "the move looks like noise — weak or fragile evidence behind it",
        "QUIET": "nothing meaningful is happening — small move on weak volume",
    }[label]
    summary = (
        f"{q.symbol} is {direction} {pct24:+.2f}% in 24h on {strength} volume "
        f"({ratio:.1%} of market cap): {label_text}."
    )

    return Verdict(
        symbol=q.symbol,
        label=label,
        direction=direction,
        volume_strength=strength,
        volume_ratio=ratio,
        score=score,
        signals=signals,
        warnings=warnings,
        summary=summary,
    )
