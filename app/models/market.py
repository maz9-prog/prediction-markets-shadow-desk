
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.enums import Venue
from app.core.utils import utcnow


class NormalizedMarket(BaseModel):

    venue: Venue
    market_id: str = Field(..., description="Venue-specific market identifier")
    ticker: str = Field(default="", description="Short ticker where available")
    title: str = Field(..., description="Human-readable question / title")
    category: str = ""
    close_time: Optional[datetime] = None
    yes_price: Optional[float] = Field(None, ge=0, le=1)
    no_price: Optional[float] = Field(None, ge=0, le=1)
    implied_probability: Optional[float] = Field(None, ge=0, le=1)
    bid: Optional[float] = Field(None, ge=0, le=1)
    ask: Optional[float] = Field(None, ge=0, le=1)
    spread: Optional[float] = None
    top_of_book_depth: Optional[float] = Field(None, description="Sum of top-level depth")
    volume: Optional[float] = None
    last_updated: datetime = Field(default_factory=utcnow)

    @property
    def mid_price(self) -> Optional[float]:
        if self.bid is not None and self.ask is not None:
            return round((self.bid + self.ask) / 2, 6)
        return self.yes_price
