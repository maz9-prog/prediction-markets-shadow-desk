
from __future__ import annotations

import json
from datetime import datetime, timezone

import httpx

from app.config import get_settings
from app.core.enums import Venue
from app.core.logging import get_logger
from app.core.utils import compute_spread
from app.models.market import NormalizedMarket
from app.venues.base import VenueAdapter

logger = get_logger("venues.polymarket")


class PolymarketAdapter(VenueAdapter):

    def __init__(self) -> None:
        settings = get_settings()
        self.gamma_base = settings.polymarket_gamma_api
        self.clob_base = settings.polymarket_clob_api

    def venue_name(self) -> str:
        return "Polymarket"

    async def fetch_active_markets(self, limit: int = 100) -> list[NormalizedMarket]:
        markets: list[NormalizedMarket] = []
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.get(
                    f"{self.gamma_base}/markets",
                    params={
                        "active": "true",
                        "closed": "false",
                        "limit": limit,
                    },
                )
                resp.raise_for_status()
                raw_markets = resp.json()
            except httpx.HTTPError as e:
                logger.error("Polymarket Gamma API error: %s", e)
                return markets

        for raw in raw_markets:
            try:
                nm = self._normalize(raw)
                if nm:
                    markets.append(nm)
            except Exception as e:
                logger.warning("Failed to normalize Polymarket market %s: %s", raw.get("id"), e)

        logger.info("Fetched %d active Polymarket markets", len(markets))
        return markets

    async def fetch_orderbook(self, market_id: str) -> dict:
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                resp = await client.get(
                    f"{self.clob_base}/book",
                    params={"token_id": market_id},
                )
                if resp.status_code == 200:
                    return resp.json()
                logger.warning("CLOB book fetch returned %d", resp.status_code)
            except httpx.HTTPError as e:
                logger.error("Polymarket CLOB error: %s", e)
        return {}

    def _normalize(self, raw: dict) -> NormalizedMarket | None:
        outcome_prices_str = raw.get("outcomePrices", "[]")
        try:
            outcome_prices = json.loads(outcome_prices_str) if isinstance(outcome_prices_str, str) else outcome_prices_str
        except (json.JSONDecodeError, TypeError):
            outcome_prices = []

        yes_price = float(outcome_prices[0]) if len(outcome_prices) > 0 else None
        no_price = float(outcome_prices[1]) if len(outcome_prices) > 1 else None

        best_bid = raw.get("bestBid")
        best_ask = raw.get("bestAsk")
        bid = float(best_bid) if best_bid is not None else None
        ask = float(best_ask) if best_ask is not None else None

        if yes_price == 0 and no_price == 0 and (bid is None or bid == 0):
            return None

        close_time = None
        if raw.get("endDate"):
            try:
                close_time = datetime.fromisoformat(raw["endDate"].replace("Z", "+00:00"))
            except (ValueError, TypeError):
                pass

        spread_val = raw.get("spread")
        if spread_val is not None:
            spread = float(spread_val)
        else:
            spread = compute_spread(bid, ask)

        implied_prob = yes_price if yes_price is not None else None

        return NormalizedMarket(
            venue=Venue.POLYMARKET,
            market_id=str(raw.get("id", "")),
            ticker=raw.get("slug", ""),
            title=raw.get("question", "Unknown"),
            category=raw.get("category", ""),
            close_time=close_time,
            yes_price=yes_price,
            no_price=no_price,
            implied_probability=implied_prob,
            bid=bid,
            ask=ask,
            spread=spread,
            top_of_book_depth=None,
            volume=float(raw.get("volumeNum", 0) or 0),
        )
