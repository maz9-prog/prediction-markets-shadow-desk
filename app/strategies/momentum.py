
from __future__ import annotations

from datetime import timedelta

from app.core.enums import SignalDirection, SignalFamily
from app.core.logging import get_logger
from app.core.utils import utcnow
from app.models.market import NormalizedMarket
from app.models.signal import Signal
from app.models.snapshot import MarketSnapshot

logger = get_logger("strategies.momentum")

HORIZONS = [
    ("1m", timedelta(minutes=1)),
    ("5m", timedelta(minutes=5)),
    ("30m", timedelta(minutes=30)),
]

MOMENTUM_THRESHOLD = 0.02
EXHAUSTION_REVERSAL_THRESHOLD = 0.08


def momentum_signal(
    market: NormalizedMarket,
    snapshots: list[MarketSnapshot],
) -> Signal | None:
    if not snapshots or len(snapshots) < 3:
        return None

    current_price = market.yes_price or market.mid_price
    if current_price is None:
        return None

    now = utcnow()
    moves: dict[str, float] = {}

    for label, delta in HORIZONS:
        cutoff = now - delta
        past_snap = None
        for s in sorted(snapshots, key=lambda x: x.timestamp, reverse=True):
            if s.timestamp <= cutoff:
                past_snap = s
                break

        if past_snap and past_snap.mid_price is not None:
            moves[label] = current_price - past_snap.mid_price
        elif past_snap and past_snap.yes_price is not None:
            moves[label] = current_price - past_snap.yes_price

    if not moves:
        return None

    strongest_label = max(moves, key=lambda k: abs(moves[k]))
    strongest_move = moves[strongest_label]

    if abs(strongest_move) < MOMENTUM_THRESHOLD:
        return None

    is_exhaustion = abs(strongest_move) > EXHAUSTION_REVERSAL_THRESHOLD

    if is_exhaustion:
        direction = SignalDirection.LONG_NO if strongest_move > 0 else SignalDirection.LONG_YES
        rationale = (
            f"Momentum exhaustion: {strongest_label} move of {strongest_move:+.4f} "
            f"exceeds exhaustion threshold ({EXHAUSTION_REVERSAL_THRESHOLD}). "
            f"Price may revert. Current: {current_price:.4f}."
        )
        confidence = min(0.7, abs(strongest_move) / EXHAUSTION_REVERSAL_THRESHOLD * 0.4)
    else:
        direction = SignalDirection.LONG_YES if strongest_move > 0 else SignalDirection.LONG_NO
        rationale = (
            f"Momentum continuation: {strongest_label} move of {strongest_move:+.4f} "
            f"above threshold ({MOMENTUM_THRESHOLD}). "
            f"Price: {current_price:.4f}. Moves: "
            + ", ".join(f"{k}={v:+.4f}" for k, v in moves.items())
        )
        confidence = min(0.8, abs(strongest_move) / MOMENTUM_THRESHOLD * 0.3)

    return Signal(
        venue=market.venue,
        market_id=market.market_id,
        ticker=market.ticker,
        title=market.title,
        family=SignalFamily.MOMENTUM,
        direction=direction,
        confidence=round(confidence, 4),
        rationale=rationale,
        expected_edge=round(abs(strongest_move) * 0.3, 6),
        meta={
            "moves": {k: round(v, 6) for k, v in moves.items()},
            "strongest_horizon": strongest_label,
            "strongest_move": round(strongest_move, 6),
            "is_exhaustion": is_exhaustion,
            "current_price": current_price,
        },
    )
