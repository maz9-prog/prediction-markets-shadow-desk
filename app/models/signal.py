
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.enums import SignalDirection, SignalFamily, Venue
from app.core.utils import generate_id, utcnow


class Signal(BaseModel):

    signal_id: str = Field(default_factory=generate_id)
    timestamp: datetime = Field(default_factory=utcnow)
    venue: Venue
    market_id: str
    ticker: str = ""
    title: str = ""
    family: SignalFamily
    direction: SignalDirection
    confidence: float = Field(..., ge=0, le=1, description="0-1 confidence score")
    rationale: str = ""
    expected_edge: Optional[float] = Field(None, description="Expected edge in price units")
    meta: dict = Field(default_factory=dict, description="Strategy-specific metadata")
