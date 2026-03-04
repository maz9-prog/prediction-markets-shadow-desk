
from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):

    kalshi_api_base: str = "https://api.elections.kalshi.com/trade-api/v2"
    kalshi_demo_api_base: str = "https://demo-api.kalshi.co/trade-api/v2"
    kalshi_demo_email: str = ""
    kalshi_demo_password: str = ""

    polymarket_gamma_api: str = "https://gamma-api.polymarket.com"
    polymarket_clob_api: str = "https://clob.polymarket.com"

    poll_interval_seconds: int = 30
    snapshot_retention_hours: int = 72
    log_level: str = "INFO"
    db_path: str = "data/shadowdesk.db"
    paper_starting_balance: float = 10_000.00

    default_fill_model: str = "mid"
    slippage_bps: int = 50

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
