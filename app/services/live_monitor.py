
from __future__ import annotations

import asyncio

from app.config import get_settings
from app.core.logging import get_logger
from app.core.utils import compute_mid
from app.models.snapshot import MarketSnapshot
from app.services.market_ingestion import sync_all_markets
from app.storage import repositories

logger = get_logger("services.live_monitor")


async def take_snapshot_all() -> list[MarketSnapshot]:
    markets = repositories.get_all_markets()
    snapshots = []
    for m in markets:
        snap = MarketSnapshot(
            venue=m.venue,
            market_id=m.market_id,
            ticker=m.ticker,
            yes_price=m.yes_price,
            no_price=m.no_price,
            bid=m.bid,
            ask=m.ask,
            spread=m.spread,
            bid_depth=None,
            ask_depth=None,
            volume=m.volume,
            mid_price=compute_mid(m.bid, m.ask),
        )
        repositories.insert_snapshot(snap)
        snapshots.append(snap)
    logger.info("Stored %d market snapshots", len(snapshots))
    return snapshots


async def run_live_loop(cycles: int = 0) -> None:
    settings = get_settings()
    interval = settings.poll_interval_seconds
    iteration = 0
    logger.info("Starting live monitoring loop (interval=%ds, cycles=%s)", interval, cycles or "∞")

    while True:
        iteration += 1
        try:
            await sync_all_markets()
            await take_snapshot_all()
            logger.info("Live loop iteration %d complete", iteration)
        except Exception as e:
            logger.error("Live loop error: %s", e)

        if cycles and iteration >= cycles:
            logger.info("Reached %d cycles — stopping", cycles)
            break

        await asyncio.sleep(interval)
