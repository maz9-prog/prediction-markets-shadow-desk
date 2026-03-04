
from __future__ import annotations
from enum import Enum


class Venue(str, Enum):
    POLYMARKET = "polymarket"
    KALSHI = "kalshi"


class SignalDirection(str, Enum):
    LONG_YES = "long_yes"
    LONG_NO = "long_no"
    FADE = "fade"
    NO_TRADE = "no_trade"


class OrderSide(str, Enum):
    BUY_YES = "buy_yes"
    BUY_NO = "buy_no"
    SELL_YES = "sell_yes"
    SELL_NO = "sell_no"


class FillModel(str, Enum):
    MID = "mid"
    TOUCH = "touch"
    HALF_SPREAD_PENALTY = "half_spread_penalty"


class TradeStatus(str, Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PositionStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"


class SignalFamily(str, Enum):
    ORDERBOOK_IMBALANCE = "orderbook_imbalance"
    MOMENTUM = "momentum"
    FAIR_VALUE_DEVIATION = "fair_value_deviation"
