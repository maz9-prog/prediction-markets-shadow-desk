
from __future__ import annotations

import pytest

from app.core.enums import FillModel, OrderSide, TradeStatus, Venue
from app.execution.shadow_fill_model import simulate_fill
from app.models.market import NormalizedMarket


def _make_market(**kwargs) -> NormalizedMarket:
    defaults = dict(
        venue=Venue.POLYMARKET,
        market_id="exec-test-001",
        title="Execution Test",
        yes_price=0.60,
        no_price=0.40,
        bid=0.58,
        ask=0.62,
        spread=0.04,
    )
    defaults.update(kwargs)
    return NormalizedMarket(**defaults)


class TestShadowFill:
    def test_mid_fill(self):
        market = _make_market()
        trade = simulate_fill(market, OrderSide.BUY_YES, size=10, fill_model=FillModel.MID, slippage_bps=0)
        assert trade.price == pytest.approx(0.60, abs=0.001)
        assert trade.status == TradeStatus.FILLED

    def test_touch_fill_buy(self):
        market = _make_market()
        trade = simulate_fill(market, OrderSide.BUY_YES, size=5, fill_model=FillModel.TOUCH, slippage_bps=0)
        assert trade.price == pytest.approx(0.62, abs=0.001)

    def test_touch_fill_sell(self):
        market = _make_market()
        trade = simulate_fill(market, OrderSide.SELL_YES, size=5, fill_model=FillModel.TOUCH, slippage_bps=0)
        assert trade.price == pytest.approx(0.58, abs=0.001)

    def test_half_spread_penalty(self):
        market = _make_market()
        trade = simulate_fill(market, OrderSide.BUY_YES, size=5, fill_model=FillModel.HALF_SPREAD_PENALTY, slippage_bps=0)
        assert 0.60 < trade.price < 0.62

    def test_slippage_increases_buy_price(self):
        market = _make_market()
        no_slip = simulate_fill(market, OrderSide.BUY_YES, size=5, fill_model=FillModel.MID, slippage_bps=0)
        with_slip = simulate_fill(market, OrderSide.BUY_YES, size=5, fill_model=FillModel.MID, slippage_bps=100)
        assert with_slip.price > no_slip.price

    def test_slippage_decreases_sell_price(self):
        market = _make_market()
        no_slip = simulate_fill(market, OrderSide.SELL_YES, size=5, fill_model=FillModel.MID, slippage_bps=0)
        with_slip = simulate_fill(market, OrderSide.SELL_YES, size=5, fill_model=FillModel.MID, slippage_bps=100)
        assert with_slip.price < no_slip.price

    def test_fill_price_bounded(self):
        market = _make_market(bid=0.01, ask=0.02)
        trade = simulate_fill(market, OrderSide.SELL_YES, size=1, fill_model=FillModel.MID, slippage_bps=500)
        assert trade.price >= 0.001

    def test_trade_records_metadata(self):
        market = _make_market()
        trade = simulate_fill(market, OrderSide.BUY_YES, size=3, fill_model=FillModel.MID, slippage_bps=50)
        assert trade.fill_model == FillModel.MID
        assert trade.slippage_applied >= 0
        assert trade.venue == Venue.POLYMARKET
        assert trade.size == 3
