
from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.market import NormalizedMarket


class VenueAdapter(ABC):

    @abstractmethod
    async def fetch_active_markets(self, limit: int = 100) -> list[NormalizedMarket]:
        ...

    @abstractmethod
    async def fetch_orderbook(self, market_id: str) -> dict:
        ...

    @abstractmethod
    def venue_name(self) -> str:
        ...
