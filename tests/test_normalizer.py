
from __future__ import annotations

import pytest
from datetime import datetime, timezone

from app.core.enums import Venue
from app.models.market import NormalizedMarket
from app.services.market_normalizer import (
    ensure_derived_fields,
    filter_tradeable,
    sort_by_spread,
)


def _make_market(**kwargs) -> NormalizedMarket:
    defaults = dict(
        venue=Venue.POLYMARKET,
        market_id="test-001",
        title="Test Market",
    )
    defaults.update(kwargs)
    return NormalizedMarket(**defaults)


class TestNormalization:
    def test_derive_spread(self):
        m = _make_market(bid=0.40, ask=0.45, spread=None)
        m = ensure_derived_fields(m)
        assert m.spread == pytest.approx(0.05, abs=1e-6)

    def test_derive_implied_probability(self):
        m = _make_market(yes_price=0.65, implied_probability=None)
        m = ensure_derived_fields(m)
        assert m.implied_probability == 0.65

    def test_filter_tradeable_excludes_no_bid(self):
        markets = [
            _make_market(bid=0.5, ask=0.55),
            _make_market(bid=None, ask=0.55),
            _make_market(bid=0.0, ask=0.55),
        ]
        tradeable = filter_tradeable(markets)
        assert len(tradeable) == 1

    def test_sort_by_spread(self):
        markets = [
            _make_market(market_id="wide", spread=0.10),
            _make_market(market_id="tight", spread=0.01),
            _make_market(market_id="mid", spread=0.05),
        ]
        sorted_m = sort_by_spread(markets)
        assert sorted_m[0].market_id == "tight"
        assert sorted_m[-1].market_id == "wide"


class TestNormalizedMarketModel:
    def test_mid_price_calculation(self):
        m = _make_market(bid=0.40, ask=0.50)
        assert m.mid_price == pytest.approx(0.45, abs=1e-6)

    def test_mid_price_fallback_to_yes(self):
        m = _make_market(bid=None, ask=None, yes_price=0.60)
        assert m.mid_price == 0.60

    def test_price_bounds_validation(self):
        m = _make_market(yes_price=0.5, no_price=0.5)
        assert 0 <= m.yes_price <= 1
        assert 0 <= m.no_price <= 1

    def test_polymarket_normalization(self):
        m = NormalizedMarket(
            venue=Venue.POLYMARKET,
            market_id="12345",
            ticker="will-something-happen",
            title="Will something happen?",
            category="US-current-affairs",
            yes_price=0.72,
            no_price=0.28,
            bid=0.71,
            ask=0.73,
            spread=0.02,
            volume=100_000,
        )
        assert m.venue == Venue.POLYMARKET
        assert m.mid_price == pytest.approx(0.72, abs=1e-6)

    def test_kalshi_normalization(self):
        m = NormalizedMarket(
            venue=Venue.KALSHI,
            market_id="KXTEST-001",
            ticker="KXTEST-001",
            title="Test Kalshi Market",
            yes_price=0.65,
            no_price=0.35,
            bid=0.63,
            ask=0.67,
            spread=0.04,
        )
        assert m.venue == Venue.KALSHI
        assert m.spread == 0.04
