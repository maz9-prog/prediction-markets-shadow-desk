
from __future__ import annotations

import asyncio
from typing import Callable, Coroutine

from app.core.logging import get_logger

logger = get_logger("core.scheduler")


async def run_periodic(
    func: Callable[[], Coroutine],
    interval_seconds: int,
    name: str = "task",
) -> None:
    logger.info("Scheduled periodic task '%s' every %ds", name, interval_seconds)
    while True:
        try:
            await func()
        except Exception as e:
            logger.error("Scheduled task '%s' failed: %s", name, e)
        await asyncio.sleep(interval_seconds)
