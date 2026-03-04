
from __future__ import annotations

from app.config import get_settings
from app.core.enums import FillModel, OrderSide, Venue
from app.core.logging import get_logger
from app.execution.kalshi_demo_executor import KalshiDemoExecutor
from app.execution.shadow_fill_model import simulate_fill
from app.models.market import NormalizedMarket
from app.models.signal import Signal
from app.models.trade import Trade
from app.storage import repositories

logger = get_logger("services.execution")


async def execute_signal(signal: Signal, size: float = 1.0) -> Trade | None:
    markets = repositories.get_all_markets(venue=signal.venue.value)
    market = next((m for m in markets if m.market_id == signal.market_id), None)

    if not market:
        logger.warning("Market %s not found for signal %s", signal.market_id, signal.signal_id)
        return None

    from app.core.enums import SignalDirection

    if signal.direction == SignalDirection.LONG_YES:
        side = OrderSide.BUY_YES
    elif signal.direction == SignalDirection.LONG_NO:
        side = OrderSide.BUY_NO
    elif signal.direction == SignalDirection.FADE:
        side = OrderSide.SELL_YES
    else:
        logger.info("Signal %s is no_trade — skipping", signal.signal_id)
        return None

    settings = get_settings()
    fill_model = FillModel(settings.default_fill_model)

    if signal.venue == Venue.POLYMARKET:
        trade = simulate_fill(
            market=market,
            side=side,
            size=size,
            fill_model=fill_model,
            slippage_bps=settings.slippage_bps,
        )
    elif signal.venue == Venue.KALSHI:
        executor = KalshiDemoExecutor()
        trade = await executor.submit_order(market=market, side=side, size=int(size))
    else:
        logger.error("Unknown venue: %s", signal.venue)
        return None

    trade.signal_id = signal.signal_id
    repositories.insert_trade(trade)
    logger.info("Trade executed: %s", trade.trade_id)
    return trade
