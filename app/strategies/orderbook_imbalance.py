
from __future__ import annotations

from app.core.enums import SignalDirection, SignalFamily, Venue
from app.core.logging import get_logger
from app.models.market import NormalizedMarket
from app.models.signal import Signal

logger = get_logger("strategies.obi")


def orderbook_imbalance_signal(market: NormalizedMarket) -> Signal | None:
    if market.bid is None or market.ask is None:
        return None
    if market.bid <= 0 or market.ask <= 0:
        return None
    if market.bid >= market.ask:
        return None

    spread = market.ask - market.bid
    if spread < 0.005:
        return None

    mid = (market.bid + market.ask) / 2
    if mid <= 0:
        return None

    last_price = market.yes_price
    if last_price is None:
        return None

    deviation = last_price - mid
    half_spread = spread / 2

    if half_spread == 0:
        return None

    imbalance = deviation / half_spread

    direction = SignalDirection.NO_TRADE
    confidence = 0.0
    rationale = ""

    if imbalance > 0.3:
        direction = SignalDirection.LONG_YES
        confidence = min(0.9, abs(imbalance) * 0.5)
        rationale = (
            f"Buy-side pressure: last price {last_price:.4f} trades above mid {mid:.4f} "
            f"(imbalance={imbalance:.3f}). Bid={market.bid:.4f}, Ask={market.ask:.4f}. "
            f"Price lifted toward ask suggests demand-side support."
        )
    elif imbalance < -0.3:
        direction = SignalDirection.LONG_NO
        confidence = min(0.9, abs(imbalance) * 0.5)
        rationale = (
            f"Sell-side pressure: last price {last_price:.4f} trades below mid {mid:.4f} "
            f"(imbalance={imbalance:.3f}). Bid={market.bid:.4f}, Ask={market.ask:.4f}. "
            f"Price pressed toward bid suggests supply-side pressure."
        )
    else:
        return None

    expected_edge = abs(deviation) * 0.5

    return Signal(
        venue=market.venue,
        market_id=market.market_id,
        ticker=market.ticker,
        title=market.title,
        family=SignalFamily.ORDERBOOK_IMBALANCE,
        direction=direction,
        confidence=round(confidence, 4),
        rationale=rationale,
        expected_edge=round(expected_edge, 6),
        meta={
            "imbalance": round(imbalance, 4),
            "spread": round(spread, 6),
            "bid": market.bid,
            "ask": market.ask,
            "mid": round(mid, 6),
            "last_price": last_price,
        },
    )
