
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.logging import setup_logging
from app.storage.db import init_db
from app.services.live_monitor import run_live_loop

if __name__ == "__main__":
    setup_logging()
    init_db()
    cycles = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    asyncio.run(run_live_loop(cycles=cycles))
