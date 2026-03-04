
from __future__ import annotations

from app.core.logging import get_logger
from app.models.market import NormalizedMarket
from app.storage import repositories
from app.venues.kalshi import KalshiAdapter
from app.venues.polymarket import PolymarketAdapter

logger = get_logger("services.ingestion")


async def sync_all_markets(limit: int = 100) -> list[NormalizedMarket]:
    all_markets: list[NormalizedMarket] = []

    poly_adapter = PolymarketAdapter()
    poly_markets = await poly_adapter.fetch_active_markets(limit=limit)
    all_markets.extend(poly_markets)

    kalshi_adapter = KalshiAdapter()
    kalshi_markets = await kalshi_adapter.fetch_active_markets(limit=limit)
    all_markets.extend(kalshi_markets)

    for m in all_markets:
        repositories.upsert_market(m)

    logger.info(
        "Synced %d markets (Polymarket: %d, Kalshi: %d)",
        len(all_markets),
        len(poly_markets),
        len(kalshi_markets),
    )
    return all_markets
