
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.core.utils import utcnow


class BacktestResult(BaseModel):

    strategy: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    num_trades: int = 0
    hit_rate: float = 0.0
    avg_edge: float = 0.0
    total_pnl: float = 0.0
    max_drawdown: float = 0.0
    brier_score: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    baseline_pnl: float = 0.0


class PerformanceReport(BaseModel):

    generated_at: datetime = Field(default_factory=utcnow)
    total_trades: int = 0
    total_pnl: float = 0.0
    best_trade_pnl: float = 0.0
    worst_trade_pnl: float = 0.0
    win_rate: float = 0.0
    avg_hold_time_minutes: float = 0.0
    per_signal_breakdown: dict[str, dict] = Field(default_factory=dict)
    calibration_summary: dict[str, float] = Field(default_factory=dict)


class ResearchNote(BaseModel):

    date: str
    generated_at: datetime = Field(default_factory=utcnow)
    market_summary: str = ""
    signals_summary: str = ""
    trades_summary: str = ""
    pnl_summary: str = ""
    notable_observations: list[str] = Field(default_factory=list)
    journal_highlights: list[str] = Field(default_factory=list)
