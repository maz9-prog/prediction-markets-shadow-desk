
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from app.core.enums import (
    FillModel, OrderSide, PositionStatus, SignalDirection, SignalFamily,
    TradeStatus, Venue,
)
from app.models.journal import JournalEntry
from app.models.market import NormalizedMarket
from app.models.position import Position
from app.models.signal import Signal
from app.models.snapshot import MarketSnapshot
from app.models.trade import Trade
from app.storage.db import get_connection


def upsert_market(m: NormalizedMarket) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT OR REPLACE INTO markets
               (market_id, venue, ticker, title, category, close_time,
                yes_price, no_price, implied_probability, bid, ask, spread,
                top_of_book_depth, volume, last_updated)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                m.market_id, m.venue.value, m.ticker, m.title, m.category,
                m.close_time.isoformat() if m.close_time else None,
                m.yes_price, m.no_price, m.implied_probability,
                m.bid, m.ask, m.spread, m.top_of_book_depth,
                m.volume, m.last_updated.isoformat(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_markets(venue: str | None = None) -> list[NormalizedMarket]:
    conn = get_connection()
    try:
        if venue:
            rows = conn.execute(
                "SELECT * FROM markets WHERE venue = ? ORDER BY last_updated DESC", (venue,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM markets ORDER BY last_updated DESC").fetchall()
        return [_row_to_market(r) for r in rows]
    finally:
        conn.close()


def _row_to_market(row: sqlite3.Row) -> NormalizedMarket:
    return NormalizedMarket(
        venue=Venue(row["venue"]),
        market_id=row["market_id"],
        ticker=row["ticker"] or "",
        title=row["title"],
        category=row["category"] or "",
        close_time=datetime.fromisoformat(row["close_time"]) if row["close_time"] else None,
        yes_price=row["yes_price"],
        no_price=row["no_price"],
        implied_probability=row["implied_probability"],
        bid=row["bid"],
        ask=row["ask"],
        spread=row["spread"],
        top_of_book_depth=row["top_of_book_depth"],
        volume=row["volume"],
        last_updated=datetime.fromisoformat(row["last_updated"]),
    )


def insert_snapshot(s: MarketSnapshot) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO snapshots
               (snapshot_id, timestamp, venue, market_id, ticker,
                yes_price, no_price, bid, ask, spread,
                bid_depth, ask_depth, volume, mid_price)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                s.snapshot_id, s.timestamp.isoformat(), s.venue.value,
                s.market_id, s.ticker, s.yes_price, s.no_price,
                s.bid, s.ask, s.spread, s.bid_depth, s.ask_depth,
                s.volume, s.mid_price,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_snapshots(market_id: str, limit: int = 1000) -> list[MarketSnapshot]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM snapshots WHERE market_id = ? ORDER BY timestamp DESC LIMIT ?",
            (market_id, limit),
        ).fetchall()
        return [_row_to_snapshot(r) for r in rows]
    finally:
        conn.close()


def get_all_snapshots(limit: int = 5000) -> list[MarketSnapshot]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM snapshots ORDER BY timestamp ASC LIMIT ?", (limit,)
        ).fetchall()
        return [_row_to_snapshot(r) for r in rows]
    finally:
        conn.close()


def _row_to_snapshot(row: sqlite3.Row) -> MarketSnapshot:
    return MarketSnapshot(
        snapshot_id=row["snapshot_id"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        venue=Venue(row["venue"]),
        market_id=row["market_id"],
        ticker=row["ticker"] or "",
        yes_price=row["yes_price"],
        no_price=row["no_price"],
        bid=row["bid"],
        ask=row["ask"],
        spread=row["spread"],
        bid_depth=row["bid_depth"],
        ask_depth=row["ask_depth"],
        volume=row["volume"],
        mid_price=row["mid_price"],
    )


def insert_signal(s: Signal) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO signals
               (signal_id, timestamp, venue, market_id, ticker, title,
                family, direction, confidence, rationale, expected_edge, meta)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                s.signal_id, s.timestamp.isoformat(), s.venue.value,
                s.market_id, s.ticker, s.title, s.family.value,
                s.direction.value, s.confidence, s.rationale,
                s.expected_edge, json.dumps(s.meta),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_signals(limit: int = 50) -> list[Signal]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM signals ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_row_to_signal(r) for r in rows]
    finally:
        conn.close()


def _row_to_signal(row: sqlite3.Row) -> Signal:
    return Signal(
        signal_id=row["signal_id"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        venue=Venue(row["venue"]),
        market_id=row["market_id"],
        ticker=row["ticker"] or "",
        title=row["title"] or "",
        family=SignalFamily(row["family"]),
        direction=SignalDirection(row["direction"]),
        confidence=row["confidence"],
        rationale=row["rationale"] or "",
        expected_edge=row["expected_edge"],
        meta=json.loads(row["meta"]) if row["meta"] else {},
    )


def insert_trade(t: Trade) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO trades
               (trade_id, timestamp, venue, market_id, ticker, title,
                side, size, price, fill_model, slippage_applied,
                status, signal_id, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                t.trade_id, t.timestamp.isoformat(), t.venue.value,
                t.market_id, t.ticker, t.title, t.side.value,
                t.size, t.price, t.fill_model.value,
                t.slippage_applied, t.status.value,
                t.signal_id, t.notes,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_trades() -> list[Trade]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM trades ORDER BY timestamp DESC").fetchall()
        return [_row_to_trade(r) for r in rows]
    finally:
        conn.close()


def _row_to_trade(row: sqlite3.Row) -> Trade:
    return Trade(
        trade_id=row["trade_id"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        venue=Venue(row["venue"]),
        market_id=row["market_id"],
        ticker=row["ticker"] or "",
        title=row["title"] or "",
        side=OrderSide(row["side"]),
        size=row["size"],
        price=row["price"],
        fill_model=FillModel(row["fill_model"]),
        slippage_applied=row["slippage_applied"],
        status=TradeStatus(row["status"]),
        signal_id=row["signal_id"],
        notes=row["notes"] or "",
    )


def upsert_position(p: Position) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT OR REPLACE INTO positions
               (position_id, venue, market_id, ticker, title, side, size,
                avg_entry_price, current_price, realized_pnl, unrealized_pnl,
                status, opened_at, closed_at, trade_ids)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                p.position_id, p.venue.value, p.market_id, p.ticker, p.title,
                p.side.value, p.size, p.avg_entry_price, p.current_price,
                p.realized_pnl, p.unrealized_pnl, p.status.value,
                p.opened_at.isoformat(),
                p.closed_at.isoformat() if p.closed_at else None,
                json.dumps(p.trade_ids),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_open_positions() -> list[Position]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM positions WHERE status = 'open' ORDER BY opened_at DESC"
        ).fetchall()
        return [_row_to_position(r) for r in rows]
    finally:
        conn.close()


def get_all_positions() -> list[Position]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM positions ORDER BY opened_at DESC").fetchall()
        return [_row_to_position(r) for r in rows]
    finally:
        conn.close()


def _row_to_position(row: sqlite3.Row) -> Position:
    return Position(
        position_id=row["position_id"],
        venue=Venue(row["venue"]),
        market_id=row["market_id"],
        ticker=row["ticker"] or "",
        title=row["title"] or "",
        side=OrderSide(row["side"]),
        size=row["size"],
        avg_entry_price=row["avg_entry_price"],
        current_price=row["current_price"],
        realized_pnl=row["realized_pnl"],
        unrealized_pnl=row["unrealized_pnl"],
        status=PositionStatus(row["status"]),
        opened_at=datetime.fromisoformat(row["opened_at"]),
        closed_at=datetime.fromisoformat(row["closed_at"]) if row["closed_at"] else None,
        trade_ids=json.loads(row["trade_ids"]) if row["trade_ids"] else [],
    )


def insert_journal_entry(j: JournalEntry) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO journal_entries
               (entry_id, timestamp, venue, market_id, ticker, title,
                trade_thesis, signals_triggered, entry_logic, entry_price,
                target_price, stop_price, invalidation, exit_logic, exit_price,
                exit_timestamp, reflection, outcome, pnl, trade_id,
                signal_ids, tags)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                j.entry_id, j.timestamp.isoformat(), j.venue.value,
                j.market_id, j.ticker, j.title, j.trade_thesis,
                json.dumps(j.signals_triggered), j.entry_logic, j.entry_price,
                j.target_price, j.stop_price, j.invalidation,
                j.exit_logic, j.exit_price,
                j.exit_timestamp.isoformat() if j.exit_timestamp else None,
                j.reflection, j.outcome, j.pnl, j.trade_id,
                json.dumps(j.signal_ids), json.dumps(j.tags),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_journal_entries(limit: int = 50) -> list[JournalEntry]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM journal_entries ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
        return [_row_to_journal(r) for r in rows]
    finally:
        conn.close()


def _row_to_journal(row: sqlite3.Row) -> JournalEntry:
    return JournalEntry(
        entry_id=row["entry_id"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        venue=Venue(row["venue"]),
        market_id=row["market_id"],
        ticker=row["ticker"] or "",
        title=row["title"] or "",
        trade_thesis=row["trade_thesis"] or "",
        signals_triggered=json.loads(row["signals_triggered"]) if row["signals_triggered"] else [],
        entry_logic=row["entry_logic"] or "",
        entry_price=row["entry_price"],
        target_price=row["target_price"],
        stop_price=row["stop_price"],
        invalidation=row["invalidation"] or "",
        exit_logic=row["exit_logic"] or "",
        exit_price=row["exit_price"],
        exit_timestamp=(
            datetime.fromisoformat(row["exit_timestamp"]) if row["exit_timestamp"] else None
        ),
        reflection=row["reflection"] or "",
        outcome=row["outcome"],
        pnl=row["pnl"],
        trade_id=row["trade_id"],
        signal_ids=json.loads(row["signal_ids"]) if row["signal_ids"] else [],
        tags=json.loads(row["tags"]) if row["tags"] else [],
    )
