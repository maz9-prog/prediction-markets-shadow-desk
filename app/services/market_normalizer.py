
from __future__ import annotations

from app.core.enums import Venue
from app.core.utils import compute_mid, compute_spread
from app.models.market import NormalizedMarket


def ensure_derived_fields(market: NormalizedMarket) -> NormalizedMarket:
    if market.spread is None and market.bid is not None and market.ask is not None:
        market.spread = compute_spread(market.bid, market.ask)
    if market.implied_probability is None and market.yes_price is not None:
        market.implied_probability = market.yes_price
    return market


def filter_tradeable(markets: list[NormalizedMarket]) -> list[NormalizedMarket]:
    return [m for m in markets if m.bid is not None and m.ask is not None and m.bid > 0]


def filter_by_venue(markets: list[NormalizedMarket], venue: Venue) -> list[NormalizedMarket]:
    return [m for m in markets if m.venue == venue]


def sort_by_spread(markets: list[NormalizedMarket]) -> list[NormalizedMarket]:
    return sorted(markets, key=lambda m: m.spread if m.spread is not None else float("inf"))


def sort_by_volume(markets: list[NormalizedMarket]) -> list[NormalizedMarket]:
    return sorted(markets, key=lambda m: m.volume or 0, reverse=True)
