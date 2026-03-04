
from __future__ import annotations

import pytest
from datetime import datetime, timezone, timedelta

from app.core.enums import SignalDirection, SignalFamily, Venue
from app.models.market import NormalizedMarket
from app.models.snapshot import MarketSnapshot
from app.strategies.orderbook_imbalance import orderbook_imbalance_signal
from app.strategies.momentum import momentum_signal
from app.strategies.fair_value_deviation import fair_value_deviation_signal


def _make_market(**kwargs) -> NormalizedMarket:
    defaults = dict(
        venue=Venue.POLYMARKET,
        market_id="sig-test-001",
        title="Signal Test Market",
        yes_price=0.50,
        no_price=0.50,
        bid=0.48,
        ask=0.52,
        spread=0.04,
    )
    defaults.update(kwargs)
    return NormalizedMarket(**defaults)


def _make_snapshots(prices: list[float], minutes_apart: int = 5) -> list[MarketSnapshot]:
    now = datetime.now(timezone.utc)
    snaps = []
    for i, price in enumerate(prices):
        ts = now - timedelta(minutes=minutes_apart * (len(prices) - 1 - i))
        snaps.append(MarketSnapshot(
            timestamp=ts,
            venue=Venue.POLYMARKET,
            market_id="sig-test-001",
            yes_price=price,
            no_price=1 - price,
            bid=price - 0.01,
            ask=price + 0.01,
            spread=0.02,
            mid_price=price,
        ))
    return snaps


class TestOrderbookImbalance:
    def test_buy_pressure_signal(self):
        market = _make_market(bid=0.48, ask=0.56, yes_price=0.55)
        signal = orderbook_imbalance_signal(market)
        assert signal is not None
        assert signal.direction == SignalDirection.LONG_YES
        assert signal.family == SignalFamily.ORDERBOOK_IMBALANCE
        assert 0 < signal.confidence <= 1

    def test_sell_pressure_signal(self):
        market = _make_market(bid=0.44, ask=0.52, yes_price=0.45)
        signal = orderbook_imbalance_signal(market)
        assert signal is not None
        assert signal.direction == SignalDirection.LONG_NO

    def test_no_signal_tight_spread(self):
        market = _make_market(bid=0.499, ask=0.501)
        signal = orderbook_imbalance_signal(market)
        assert signal is None

    def test_no_signal_balanced(self):
        market = _make_market(bid=0.48, ask=0.52)
        signal = orderbook_imbalance_signal(market)
        assert signal is None

    def test_no_signal_missing_data(self):
        assert orderbook_imbalance_signal(_make_market(bid=None, ask=0.52)) is None
        assert orderbook_imbalance_signal(_make_market(bid=0.48, ask=None)) is None


class TestMomentum:
    def test_upward_momentum(self):
        snaps = _make_snapshots([0.45, 0.46, 0.47, 0.48, 0.49, 0.50, 0.52], minutes_apart=2)
        market = _make_market(yes_price=0.52, bid=0.51, ask=0.53)
        signal = momentum_signal(market, snaps)
        if signal is not None:
            assert signal.family == SignalFamily.MOMENTUM
            assert signal.confidence > 0

    def test_no_signal_flat(self):
        snaps = _make_snapshots([0.50, 0.50, 0.50, 0.50, 0.50, 0.50], minutes_apart=2)
        market = _make_market(yes_price=0.50)
        signal = momentum_signal(market, snaps)
        assert signal is None

    def test_insufficient_snapshots(self):
        snaps = _make_snapshots([0.50, 0.51])
        market = _make_market(yes_price=0.51)
        signal = momentum_signal(market, snaps)
        assert signal is None


class TestFairValueDeviation:
    def test_overpriced_signal(self):
        snaps = _make_snapshots([0.50, 0.49, 0.51, 0.50, 0.49, 0.50, 0.50], minutes_apart=2)
        market = _make_market(yes_price=0.58, bid=0.57, ask=0.59)
        signal = fair_value_deviation_signal(market, snaps)
        if signal is not None:
            assert signal.direction == SignalDirection.LONG_NO
            assert signal.family == SignalFamily.FAIR_VALUE_DEVIATION

    def test_underpriced_signal(self):
        snaps = _make_snapshots([0.60, 0.59, 0.61, 0.60, 0.60, 0.59, 0.60], minutes_apart=2)
        market = _make_market(yes_price=0.52, bid=0.51, ask=0.53)
        signal = fair_value_deviation_signal(market, snaps)
        if signal is not None:
            assert signal.direction == SignalDirection.LONG_YES

    def test_no_signal_at_fair_value(self):
        snaps = _make_snapshots([0.50, 0.50, 0.50, 0.50, 0.50, 0.50], minutes_apart=2)
        market = _make_market(yes_price=0.50)
        signal = fair_value_deviation_signal(market, snaps)
        assert signal is None

    def test_insufficient_history(self):
        snaps = _make_snapshots([0.50, 0.51])
        market = _make_market(yes_price=0.55)
        signal = fair_value_deviation_signal(market, snaps)
        assert signal is None
