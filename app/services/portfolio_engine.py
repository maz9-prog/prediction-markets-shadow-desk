
from __future__ import annotations

from app.core.enums import OrderSide, PositionStatus, Venue
from app.core.logging import get_logger
from app.models.position import Position
from app.models.trade import Trade
from app.storage import repositories

logger = get_logger("services.portfolio")


def process_trade(trade: Trade) -> Position:
    open_positions = repositories.get_open_positions()
    existing = next(
        (p for p in open_positions if p.market_id == trade.market_id and p.venue == trade.venue),
        None,
    )

    if existing:
        if _same_direction(existing.side, trade.side):
            total_cost = existing.avg_entry_price * existing.size + trade.price * trade.size
            existing.size += trade.size
            existing.avg_entry_price = round(total_cost / existing.size, 6) if existing.size > 0 else 0
            existing.trade_ids.append(trade.trade_id)
        else:
            if trade.size >= existing.size:
                realized = _compute_realized_pnl(existing, trade.price, existing.size)
                existing.realized_pnl += realized
                existing.size = 0
                existing.status = PositionStatus.CLOSED
                from app.core.utils import utcnow
                existing.closed_at = utcnow()
            else:
                realized = _compute_realized_pnl(existing, trade.price, trade.size)
                existing.realized_pnl += realized
                existing.size -= trade.size
            existing.trade_ids.append(trade.trade_id)

        repositories.upsert_position(existing)
        logger.info("Updated position %s: size=%.1f, pnl=%.4f", existing.position_id, existing.size, existing.realized_pnl)
        return existing
    else:
        pos = Position(
            venue=trade.venue,
            market_id=trade.market_id,
            ticker=trade.ticker,
            title=trade.title,
            side=trade.side,
            size=trade.size,
            avg_entry_price=trade.price,
            trade_ids=[trade.trade_id],
        )
        repositories.upsert_position(pos)
        logger.info("New position %s: %s %s %.1f @ %.4f", pos.position_id, trade.side.value, trade.ticker, trade.size, trade.price)
        return pos


def mark_all_to_market() -> list[Position]:
    positions = repositories.get_open_positions()
    markets = {m.market_id: m for m in repositories.get_all_markets()}

    for pos in positions:
        market = markets.get(pos.market_id)
        if market:
            current = market.mid_price or market.yes_price
            if current is not None:
                pos.mark_to_market(current)
                repositories.upsert_position(pos)

    return positions


def get_portfolio_summary() -> dict:
    positions = repositories.get_all_positions()
    open_positions = [p for p in positions if p.status == PositionStatus.OPEN]
    closed_positions = [p for p in positions if p.status == PositionStatus.CLOSED]

    total_realized = sum(p.realized_pnl for p in positions)
    total_unrealized = sum(p.unrealized_pnl for p in open_positions)

    return {
        "open_positions": len(open_positions),
        "closed_positions": len(closed_positions),
        "total_realized_pnl": round(total_realized, 4),
        "total_unrealized_pnl": round(total_unrealized, 4),
        "total_pnl": round(total_realized + total_unrealized, 4),
        "positions": [p.model_dump() for p in positions],
    }


def _same_direction(pos_side: OrderSide, trade_side: OrderSide) -> bool:
    longs = {OrderSide.BUY_YES, OrderSide.SELL_NO}
    return (pos_side in longs) == (trade_side in longs)


def _compute_realized_pnl(position: Position, exit_price: float, size: float) -> float:
    if position.side in (OrderSide.BUY_YES, OrderSide.SELL_NO):
        return round((exit_price - position.avg_entry_price) * size, 6)
    else:
        return round((position.avg_entry_price - exit_price) * size, 6)
