
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from app.config import get_settings
from app.core.enums import Venue
from app.core.logging import get_logger
from app.core.utils import compute_spread
from app.models.market import NormalizedMarket
from app.venues.base import VenueAdapter

logger = get_logger("venues.kalshi")


class KalshiAdapter(VenueAdapter):

    def __init__(self) -> None:
        settings = get_settings()
        self.api_base = settings.kalshi_api_base
        self.demo_base = settings.kalshi_demo_api_base
        self.demo_email = settings.kalshi_demo_email
        self.demo_password = settings.kalshi_demo_password
        self._demo_token: str | None = None

    def venue_name(self) -> str:
        return "Kalshi"

    async def fetch_active_markets(self, limit: int = 100) -> list[NormalizedMarket]:
        markets: list[NormalizedMarket] = []
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.get(
                    f"{self.api_base}/markets",
                    params={"status": "open", "limit": limit},
                )
                resp.raise_for_status()
                data = resp.json()
                raw_markets = data.get("markets", [])
            except httpx.HTTPError as e:
                logger.error("Kalshi API error: %s", e)
                return markets

        for raw in raw_markets:
            try:
                nm = self._normalize(raw)
                if nm:
                    markets.append(nm)
            except Exception as e:
                logger.warning("Failed to normalize Kalshi market %s: %s", raw.get("ticker"), e)

        logger.info("Fetched %d active Kalshi markets", len(markets))
        return markets

    async def fetch_orderbook(self, market_id: str) -> dict:
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                resp = await client.get(
                    f"{self.api_base}/markets/{market_id}/orderbook",
                )
                if resp.status_code == 200:
                    return resp.json()
                logger.warning("Kalshi orderbook fetch returned %d", resp.status_code)
            except httpx.HTTPError as e:
                logger.error("Kalshi orderbook error: %s", e)
        return {}

    async def authenticate_demo(self) -> str | None:
        if not self.demo_email or not self.demo_password:
            logger.warning("Kalshi demo credentials not configured — paper trading disabled")
            return None

        async with httpx.AsyncClient(timeout=15) as client:
            try:
                resp = await client.post(
                    f"{self.demo_base}/login",
                    json={"email": self.demo_email, "password": self.demo_password},
                )
                resp.raise_for_status()
                data = resp.json()
                self._demo_token = data.get("token")
                logger.info("Authenticated with Kalshi demo environment")
                return self._demo_token
            except httpx.HTTPError as e:
                logger.error("Kalshi demo auth failed: %s", e)
                return None

    async def place_demo_order(
        self,
        ticker: str,
        side: str,
        count: int = 1,
        yes_price: int = 50,
    ) -> dict | None:
        if not self._demo_token:
            await self.authenticate_demo()
        if not self._demo_token:
            logger.error("Cannot place demo order — not authenticated")
            return None

        async with httpx.AsyncClient(timeout=15) as client:
            try:
                resp = await client.post(
                    f"{self.demo_base}/portfolio/orders",
                    headers={"Authorization": f"Bearer {self._demo_token}"},
                    json={
                        "ticker": ticker,
                        "action": "buy",
                        "side": side,
                        "count": count,
                        "type": "limit",
                        "yes_price": yes_price,
                    },
                )
                resp.raise_for_status()
                order_data = resp.json()
                logger.info("Demo order placed: %s %s %s @ %d¢", side, count, ticker, yes_price)
                return order_data
            except httpx.HTTPError as e:
                logger.error("Kalshi demo order failed: %s", e)
                return None

    async def cancel_demo_order(self, order_id: str) -> bool:
        if not self._demo_token:
            logger.error("Cannot cancel — not authenticated")
            return False

        async with httpx.AsyncClient(timeout=15) as client:
            try:
                resp = await client.delete(
                    f"{self.demo_base}/portfolio/orders/{order_id}",
                    headers={"Authorization": f"Bearer {self._demo_token}"},
                )
                return resp.status_code in (200, 204)
            except httpx.HTTPError as e:
                logger.error("Kalshi cancel error: %s", e)
                return False

    def _normalize(self, raw: dict) -> NormalizedMarket | None:
        ticker = raw.get("ticker", "")

        yes_price_cents = raw.get("yes_price")
        no_price_cents = raw.get("no_price")

        yes_price = yes_price_cents / 100 if yes_price_cents is not None else None
        no_price = no_price_cents / 100 if no_price_cents is not None else None

        yes_bid = raw.get("yes_bid")
        yes_ask = raw.get("yes_ask")
        bid = yes_bid / 100 if yes_bid is not None else yes_price
        ask = yes_ask / 100 if yes_ask is not None else yes_price

        close_time = None
        close_str = raw.get("close_time") or raw.get("expiration_time")
        if close_str:
            try:
                close_time = datetime.fromisoformat(close_str.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                pass

        spread = compute_spread(bid, ask)
        volume = raw.get("volume")

        return NormalizedMarket(
            venue=Venue.KALSHI,
            market_id=ticker,
            ticker=ticker,
            title=raw.get("title", raw.get("subtitle", "Unknown")),
            category=raw.get("category", ""),
            close_time=close_time,
            yes_price=yes_price,
            no_price=no_price,
            implied_probability=yes_price,
            bid=bid,
            ask=ask,
            spread=spread,
            top_of_book_depth=None,
            volume=float(volume) if volume is not None else None,
        )
