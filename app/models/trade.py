
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.enums import FillModel, OrderSide, TradeStatus, Venue
from app.core.utils import generate_id, utcnow


class Trade(BaseModel):

    trade_id: str = Field(default_factory=generate_id)
    timestamp: datetime = Field(default_factory=utcnow)
    venue: Venue
    market_id: str
    ticker: str = ""
    title: str = ""
    side: OrderSide
    size: float = Field(..., gt=0)
    price: float = Field(..., ge=0, le=1)
    fill_model: FillModel = FillModel.MID
    slippage_applied: float = 0.0
    status: TradeStatus = TradeStatus.FILLED
    signal_id: Optional[str] = None
    notes: str = ""
