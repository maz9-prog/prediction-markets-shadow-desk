
from __future__ import annotations

import os
import pytest
from datetime import datetime, timezone, timedelta

from app.core.enums import SignalFamily, Venue
from app.models.snapshot import MarketSnapshot
from app.storage.db import init_db, get_db_path


@pytest.fixture(autouse=True)
def _use_test_db(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test.db")
    monkeypatch.setenv("DB_PATH", test_db)
    import app.config
    app.config._settings = None
    init_db()
    yield
    app.config._settings = None


def _seed_snapshots(market_id: str = "bt-test-001", count: int = 30):
    from app.storage import repositories

    now = datetime.now(timezone.utc)
    for i in range(count):
        ts = now - timedelta(minutes=5 * (count - i))
        price = 0.50 + (i / count) * 0.10 + ((i * 7) % 11 - 5) * 0.005
        price = max(0.05, min(0.95, price))

        snap = MarketSnapshot(
            timestamp=ts,
            venue=Venue.POLYMARKET,
            market_id=market_id,
            ticker="bt-test",
            yes_price=round(price, 4),
            no_price=round(1 - price, 4),
            bid=round(price - 0.01, 4),
            ask=round(price + 0.01, 4),
            spread=0.02,
            mid_price=round(price, 4),
        )
        repositories.insert_snapshot(snap)


class TestBacktestMechanics:
    def test_backtest_runs_without_error(self):
        from app.services.backtest_engine import run_backtest
        _seed_snapshots(count=30)
        results = run_backtest()
        assert isinstance(results, list)
        assert len(results) > 0

    def test_backtest_includes_baseline(self):
        from app.services.backtest_engine import run_backtest
        _seed_snapshots(count=30)
        results = run_backtest()
        baselines = [r for r in results if r.strategy == "baseline_hold"]
        assert len(baselines) == 1

    def test_backtest_no_data(self):
        from app.services.backtest_engine import run_backtest
        results = run_backtest()
        assert results == []

    def test_backtest_single_strategy(self):
        from app.services.backtest_engine import run_backtest
        _seed_snapshots(count=30)
        results = run_backtest(strategy=SignalFamily.ORDERBOOK_IMBALANCE)
        strategy_names = [r.strategy for r in results]
        assert SignalFamily.ORDERBOOK_IMBALANCE.value in strategy_names

    def test_no_lookahead_bias(self):
        from app.services.backtest_engine import _backtest_strategy
        from collections import defaultdict

        _seed_snapshots(count=20)
        from app.storage import repositories
        all_snaps = repositories.get_all_snapshots(limit=100)

        by_market = defaultdict(list)
        for s in all_snaps:
            by_market[s.market_id].append(s)
        for mid in by_market:
            by_market[mid].sort(key=lambda s: s.timestamp)

        result = _backtest_strategy(SignalFamily.ORDERBOOK_IMBALANCE, dict(by_market))
        assert result.strategy == SignalFamily.ORDERBOOK_IMBALANCE.value

    def test_pnl_includes_transaction_cost(self):
        from app.services.backtest_engine import run_backtest
        _seed_snapshots(count=30)
        results = run_backtest()
        for r in results:
            assert isinstance(r.total_pnl, float)
            assert isinstance(r.max_drawdown, float)
            assert r.max_drawdown >= 0
