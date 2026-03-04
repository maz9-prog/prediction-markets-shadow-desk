
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.enums import OrderSide, PositionStatus, Venue
from app.core.utils import generate_id, utcnow


class Position(BaseModel):

    position_id: str = Field(default_factory=generate_id)
    venue: Venue
    market_id: str
    ticker: str = ""
    title: str = ""
    side: OrderSide
    size: float = 0.0
    avg_entry_price: float = 0.0
    current_price: Optional[float] = None
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    status: PositionStatus = PositionStatus.OPEN
    opened_at: datetime = Field(default_factory=utcnow)
    closed_at: Optional[datetime] = None
    trade_ids: list[str] = Field(default_factory=list)

    def mark_to_market(self, current_price: float) -> None:
        self.current_price = current_price
        if self.side in (OrderSide.BUY_YES, OrderSide.SELL_NO):
            self.unrealized_pnl = round((current_price - self.avg_entry_price) * self.size, 6)
        else:
            self.unrealized_pnl = round((self.avg_entry_price - current_price) * self.size, 6)
