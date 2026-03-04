
from __future__ import annotations

import statistics
from datetime import timedelta

from app.core.enums import SignalDirection, SignalFamily
from app.core.logging import get_logger
from app.core.utils import utcnow
from app.models.market import NormalizedMarket
from app.models.signal import Signal
from app.models.snapshot import MarketSnapshot

logger = get_logger("strategies.fair_value")

LOOKBACK = timedelta(hours=2)

MIN_SNAPSHOTS = 5

DEVIATION_THRESHOLD = 0.03


def fair_value_deviation_signal(
    market: NormalizedMarket,
    snapshots: list[MarketSnapshot],
) -> Signal | None:
    if not snapshots or len(snapshots) < MIN_SNAPSHOTS:
        return None

    current_price = market.yes_price or market.mid_price
    if current_price is None:
        return None

    now = utcnow()
    cutoff = now - LOOKBACK

    recent_prices = []
    for s in snapshots:
        if s.timestamp >= cutoff:
            price = s.mid_price or s.yes_price
            if price is not None:
                recent_prices.append(price)

    if len(recent_prices) < MIN_SNAPSHOTS:
        recent_prices = [
            s.mid_price or s.yes_price
            for s in snapshots
            if (s.mid_price or s.yes_price) is not None
        ]

    if len(recent_prices) < MIN_SNAPSHOTS:
        return None

    rolling_median = statistics.median(recent_prices)
    moving_avg = statistics.mean(recent_prices)

    if len(recent_prices) >= 3:
        changes = [recent_prices[i] - recent_prices[i - 1] for i in range(1, len(recent_prices))]
        realized_vol = statistics.stdev(changes) if len(changes) > 1 else 0
    else:
        realized_vol = 0

    fair_value = 0.6 * rolling_median + 0.4 * moving_avg

    deviation = current_price - fair_value

    adjusted_threshold = max(DEVIATION_THRESHOLD, realized_vol * 1.5)

    if abs(deviation) < adjusted_threshold:
        return None

    if deviation > 0:
        direction = SignalDirection.LONG_NO
        rationale = (
            f"Market trading above fair value: current {current_price:.4f} vs "
            f"FV {fair_value:.4f} (deviation: {deviation:+.4f}). "
            f"Rolling median: {rolling_median:.4f}, MA: {moving_avg:.4f}, "
            f"realized vol: {realized_vol:.4f}. "
            f"Threshold: {adjusted_threshold:.4f}. Expect mean reversion."
        )
    else:
        direction = SignalDirection.LONG_YES
        rationale = (
            f"Market trading below fair value: current {current_price:.4f} vs "
            f"FV {fair_value:.4f} (deviation: {deviation:+.4f}). "
            f"Rolling median: {rolling_median:.4f}, MA: {moving_avg:.4f}, "
            f"realized vol: {realized_vol:.4f}. "
            f"Threshold: {adjusted_threshold:.4f}. Expect mean reversion."
        )

    confidence = min(0.85, abs(deviation) / adjusted_threshold * 0.4)

    return Signal(
        venue=market.venue,
        market_id=market.market_id,
        ticker=market.ticker,
        title=market.title,
        family=SignalFamily.FAIR_VALUE_DEVIATION,
        direction=direction,
        confidence=round(confidence, 4),
        rationale=rationale,
        expected_edge=round(abs(deviation) * 0.5, 6),
        meta={
            "fair_value": round(fair_value, 6),
            "rolling_median": round(rolling_median, 6),
            "moving_avg": round(moving_avg, 6),
            "realized_vol": round(realized_vol, 6),
            "deviation": round(deviation, 6),
            "adjusted_threshold": round(adjusted_threshold, 6),
            "num_snapshots_used": len(recent_prices),
            "current_price": current_price,
        },
    )
