
from __future__ import annotations

from app.core.enums import FillModel, OrderSide, TradeStatus, Venue
from app.core.logging import get_logger
from app.core.utils import generate_id
from app.models.market import NormalizedMarket
from app.models.trade import Trade

logger = get_logger("execution.shadow_fill")


def simulate_fill(
    market: NormalizedMarket,
    side: OrderSide,
    size: float,
    fill_model: FillModel = FillModel.MID,
    slippage_bps: int = 50,
) -> Trade:
    bid = market.bid or market.yes_price or 0.5
    ask = market.ask or market.yes_price or 0.5
    mid = (bid + ask) / 2
    spread = ask - bid

    if fill_model == FillModel.TOUCH:
        if side in (OrderSide.BUY_YES, OrderSide.BUY_NO):
            fill_price = ask
        else:
            fill_price = bid
    elif fill_model == FillModel.HALF_SPREAD_PENALTY:
        if side in (OrderSide.BUY_YES, OrderSide.BUY_NO):
            fill_price = mid + spread * 0.25
        else:
            fill_price = mid - spread * 0.25
    else:
        fill_price = mid

    slippage = fill_price * (slippage_bps / 10_000)
    if side in (OrderSide.BUY_YES, OrderSide.BUY_NO):
        fill_price += slippage
    else:
        fill_price -= slippage

    fill_price = max(0.001, min(0.999, round(fill_price, 6)))

    trade = Trade(
        venue=market.venue,
        market_id=market.market_id,
        ticker=market.ticker,
        title=market.title,
        side=side,
        size=size,
        price=fill_price,
        fill_model=fill_model,
        slippage_applied=round(slippage, 6),
        status=TradeStatus.FILLED,
        notes=f"Shadow fill ({fill_model.value}): bid={bid:.4f} ask={ask:.4f} mid={mid:.4f}",
    )

    logger.info(
        "Shadow fill: %s %s %.1f @ %.4f (%s, slippage=%.4f)",
        side.value, market.ticker, size, fill_price, fill_model.value, slippage,
    )
    return trade
