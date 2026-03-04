
from __future__ import annotations

from app.core.logging import get_logger
from app.models.market import NormalizedMarket
from app.models.signal import Signal
from app.models.snapshot import MarketSnapshot
from app.storage import repositories
from app.strategies.fair_value_deviation import fair_value_deviation_signal
from app.strategies.momentum import momentum_signal
from app.strategies.orderbook_imbalance import orderbook_imbalance_signal

logger = get_logger("services.signal_engine")


def generate_signals_for_market(
    market: NormalizedMarket,
    snapshots: list[MarketSnapshot] | None = None,
) -> list[Signal]:
    if snapshots is None:
        snapshots = repositories.get_snapshots(market.market_id, limit=200)

    signals: list[Signal] = []

    try:
        sig = orderbook_imbalance_signal(market)
        if sig:
            signals.append(sig)
    except Exception as e:
        logger.warning("OBI signal error for %s: %s", market.market_id, e)

    try:
        sig = momentum_signal(market, snapshots)
        if sig:
            signals.append(sig)
    except Exception as e:
        logger.warning("Momentum signal error for %s: %s", market.market_id, e)

    try:
        sig = fair_value_deviation_signal(market, snapshots)
        if sig:
            signals.append(sig)
    except Exception as e:
        logger.warning("FV signal error for %s: %s", market.market_id, e)

    return signals


def generate_all_signals() -> list[Signal]:
    markets = repositories.get_all_markets()
    all_signals: list[Signal] = []

    for market in markets:
        sigs = generate_signals_for_market(market)
        for sig in sigs:
            repositories.insert_signal(sig)
        all_signals.extend(sigs)

    logger.info(
        "Generated %d signals across %d markets",
        len(all_signals),
        len(markets),
    )
    return all_signals
