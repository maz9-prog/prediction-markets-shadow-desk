
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.logging import setup_logging
from app.core.enums import FillModel, OrderSide, SignalDirection, SignalFamily, Venue
from app.models.journal import JournalEntry
from app.models.market import NormalizedMarket
from app.models.signal import Signal
from app.models.snapshot import MarketSnapshot
from app.models.trade import Trade
from app.storage.db import init_db
from app.storage import repositories
from app.core.utils import utcnow
from datetime import timedelta

logger = setup_logging()


def seed_demo_data() -> None:
    init_db()

    demo_markets = [
        NormalizedMarket(
            venue=Venue.POLYMARKET,
            market_id="demo-poly-001",
            ticker="fed-rate-hold-march",
            title="Will the Fed hold rates at March 2026 FOMC?",
            category="Economics",
            yes_price=0.72,
            no_price=0.28,
            bid=0.71,
            ask=0.73,
            spread=0.02,
            volume=1_250_000,
            implied_probability=0.72,
        ),
        NormalizedMarket(
            venue=Venue.POLYMARKET,
            market_id="demo-poly-002",
            ticker="btc-100k-q1",
            title="Will BTC exceed $100k by end of Q1 2026?",
            category="Crypto",
            yes_price=0.45,
            no_price=0.55,
            bid=0.44,
            ask=0.46,
            spread=0.02,
            volume=3_500_000,
            implied_probability=0.45,
        ),
        NormalizedMarket(
            venue=Venue.KALSHI,
            market_id="KXHIGHNY-26MAR04",
            ticker="KXHIGHNY-26MAR04-T52",
            title="NYC high temperature above 52°F on March 4?",
            category="Weather",
            yes_price=0.65,
            no_price=0.35,
            bid=0.63,
            ask=0.67,
            spread=0.04,
            volume=15_000,
            implied_probability=0.65,
        ),
    ]

    for m in demo_markets:
        repositories.upsert_market(m)

    now = utcnow()
    for m in demo_markets:
        base_price = m.yes_price or 0.5
        for i in range(24):
            ts = now - timedelta(minutes=5 * (24 - i))
            drift = (i - 12) * 0.002
            noise = ((i * 7) % 11 - 5) * 0.003
            price = max(0.05, min(0.95, base_price + drift + noise))

            snap = MarketSnapshot(
                timestamp=ts,
                venue=m.venue,
                market_id=m.market_id,
                ticker=m.ticker,
                yes_price=round(price, 4),
                no_price=round(1 - price, 4),
                bid=round(price - 0.01, 4),
                ask=round(price + 0.01, 4),
                spread=0.02,
                mid_price=round(price, 4),
            )
            repositories.insert_snapshot(snap)

    entry = JournalEntry(
        venue=Venue.POLYMARKET,
        market_id="demo-poly-001",
        ticker="fed-rate-hold-march",
        title="Will the Fed hold rates at March 2026 FOMC?",
        trade_thesis=(
            "Fed Funds futures imply 72% probability of a hold, but recent CPI print "
            "came in below expectations. Market may be underpricing the hold scenario. "
            "The FOMC statement from January emphasized data-dependency, and with "
            "disinflation accelerating, a hold is the path of least resistance."
        ),
        signals_triggered=["fair_value_deviation: long_yes (confidence=0.68)"],
        entry_logic="Buy YES at 0.71 (bid touch) based on fair-value model showing FV at 0.75",
        entry_price=0.71,
        target_price=0.78,
        stop_price=0.65,
        invalidation="Invalidated if hot CPI or NFP print before FOMC",
        exit_logic="",
        reflection=(
            "Pre-trade: Thesis is grounded in macro data. Risk is an upside inflation "
            "surprise. Position sized conservatively at 1x given binary nature."
        ),
        tags=["polymarket", "macro", "fed", "rates"],
    )
    repositories.insert_journal_entry(entry)

    print(f"✓ Seeded {len(demo_markets)} demo markets")
    print(f"✓ Seeded {24 * len(demo_markets)} snapshots")
    print(f"✓ Seeded 1 journal entry")
    print("\n⚠ NOTE: All demo data is clearly marked as fixture/demo data.")


if __name__ == "__main__":
    seed_demo_data()
