
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.enums import Venue
from app.core.utils import generate_id, utcnow


class MarketSnapshot(BaseModel):

    snapshot_id: str = Field(default_factory=generate_id)
    timestamp: datetime = Field(default_factory=utcnow)
    venue: Venue
    market_id: str
    ticker: str = ""
    yes_price: Optional[float] = None
    no_price: Optional[float] = None
    bid: Optional[float] = None
    ask: Optional[float] = None
    spread: Optional[float] = None
    bid_depth: Optional[float] = None
    ask_depth: Optional[float] = None
    volume: Optional[float] = None
    mid_price: Optional[float] = None
