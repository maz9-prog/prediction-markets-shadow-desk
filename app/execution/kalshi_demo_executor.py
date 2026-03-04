
from __future__ import annotations

from app.core.enums import FillModel, OrderSide, TradeStatus, Venue
from app.core.logging import get_logger
from app.models.market import NormalizedMarket
from app.models.trade import Trade
from app.venues.kalshi import KalshiAdapter

logger = get_logger("execution.kalshi_demo")


class KalshiDemoExecutor:

    def __init__(self) -> None:
        self.adapter = KalshiAdapter()
        self._authenticated = False

    async def ensure_authenticated(self) -> bool:
        if self._authenticated:
            return True
        token = await self.adapter.authenticate_demo()
        self._authenticated = token is not None
        return self._authenticated

    async def submit_order(
        self,
        market: NormalizedMarket,
        side: OrderSide,
        size: int = 1,
        price_cents: int | None = None,
    ) -> Trade:
        if price_cents is None:
            mid = market.mid_price or market.yes_price or 0.5
            price_cents = max(1, min(99, int(mid * 100)))

        kalshi_side = "yes" if side in (OrderSide.BUY_YES, OrderSide.SELL_YES) else "no"

        is_auth = await self.ensure_authenticated()
        if is_auth:
            result = await self.adapter.place_demo_order(
                ticker=market.ticker,
                side=kalshi_side,
                count=size,
                yes_price=price_cents,
            )
            if result:
                logger.info("Kalshi demo order placed: %s", result)
                return Trade(
                    venue=Venue.KALSHI,
                    market_id=market.market_id,
                    ticker=market.ticker,
                    title=market.title,
                    side=side,
                    size=float(size),
                    price=price_cents / 100,
                    fill_model=FillModel.TOUCH,
                    status=TradeStatus.PENDING,
                    notes=f"Kalshi demo order. Response: {result}",
                )

        logger.warning("Kalshi demo not available — using shadow fill for %s", market.ticker)
        return Trade(
            venue=Venue.KALSHI,
            market_id=market.market_id,
            ticker=market.ticker,
            title=market.title,
            side=side,
            size=float(size),
            price=price_cents / 100,
            fill_model=FillModel.MID,
            status=TradeStatus.FILLED,
            notes="Shadow fill (demo unavailable)",
        )

    async def cancel_order(self, order_id: str) -> bool:
        return await self.adapter.cancel_demo_order(order_id)
