
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.enums import Venue
from app.core.utils import generate_id, utcnow


class JournalEntry(BaseModel):

    entry_id: str = Field(default_factory=generate_id)
    timestamp: datetime = Field(default_factory=utcnow)
    venue: Venue
    market_id: str
    ticker: str = ""
    title: str = ""

    trade_thesis: str = ""
    signals_triggered: list[str] = Field(default_factory=list)

    entry_logic: str = ""
    entry_price: Optional[float] = None

    target_price: Optional[float] = None
    stop_price: Optional[float] = None
    invalidation: str = ""

    exit_logic: str = ""
    exit_price: Optional[float] = None
    exit_timestamp: Optional[datetime] = None

    reflection: str = ""
    outcome: Optional[str] = None
    pnl: Optional[float] = None

    trade_id: Optional[str] = None
    signal_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
