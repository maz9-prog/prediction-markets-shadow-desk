
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_id() -> str:
    return uuid.uuid4().hex[:12]


def compute_spread(bid: float | None, ask: float | None) -> float | None:
    if bid is None or ask is None:
        return None
    return round(ask - bid, 6)


def compute_mid(bid: float | None, ask: float | None) -> float | None:
    if bid is None or ask is None:
        return None
    return round((bid + ask) / 2, 6)


def implied_prob_from_price(price: float) -> float:
    return max(0.0, min(1.0, price))


def brier_score(forecast: float, outcome: float) -> float:
    return (forecast - outcome) ** 2


def stable_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]
