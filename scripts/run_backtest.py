
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.logging import setup_logging
from app.storage.db import init_db
from app.services.backtest_engine import run_backtest

if __name__ == "__main__":
    setup_logging()
    init_db()
    results = run_backtest()
    for r in results:
        print(f"\n{r.strategy}: {r.num_trades} trades, PnL={r.total_pnl:.4f}, "
              f"hit_rate={r.hit_rate:.1%}, brier={r.brier_score or 'N/A'}")
