
from __future__ import annotations

import sqlite3
from pathlib import Path

from app.config import get_settings
from app.core.logging import get_logger

logger = get_logger("storage.db")


def get_db_path() -> Path:
    p = Path(get_settings().db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def get_connection() -> sqlite3.Connection:
    db_path = get_db_path()
    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(_SCHEMA)
        conn.commit()
        logger.info("Database initialized at %s", get_db_path())
    finally:
        conn.close()


_SCHEMA = """
CREATE TABLE IF NOT EXISTS markets (
    market_id TEXT PRIMARY KEY,
    venue TEXT NOT NULL,
    ticker TEXT DEFAULT '',
    title TEXT NOT NULL,
    category TEXT DEFAULT '',
    close_time TEXT,
    yes_price REAL,
    no_price REAL,
    implied_probability REAL,
    bid REAL,
    ask REAL,
    spread REAL,
    top_of_book_depth REAL,
    volume REAL,
    last_updated TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    ticker TEXT DEFAULT '',
    yes_price REAL,
    no_price REAL,
    bid REAL,
    ask REAL,
    spread REAL,
    bid_depth REAL,
    ask_depth REAL,
    volume REAL,
    mid_price REAL
);

CREATE INDEX IF NOT EXISTS idx_snapshots_market_time
    ON snapshots(market_id, timestamp);

CREATE TABLE IF NOT EXISTS signals (
    signal_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    ticker TEXT DEFAULT '',
    title TEXT DEFAULT '',
    family TEXT NOT NULL,
    direction TEXT NOT NULL,
    confidence REAL NOT NULL,
    rationale TEXT DEFAULT '',
    expected_edge REAL,
    meta TEXT DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_signals_time ON signals(timestamp);

CREATE TABLE IF NOT EXISTS trades (
    trade_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    ticker TEXT DEFAULT '',
    title TEXT DEFAULT '',
    side TEXT NOT NULL,
    size REAL NOT NULL,
    price REAL NOT NULL,
    fill_model TEXT DEFAULT 'mid',
    slippage_applied REAL DEFAULT 0,
    status TEXT DEFAULT 'filled',
    signal_id TEXT,
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS positions (
    position_id TEXT PRIMARY KEY,
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    ticker TEXT DEFAULT '',
    title TEXT DEFAULT '',
    side TEXT NOT NULL,
    size REAL DEFAULT 0,
    avg_entry_price REAL DEFAULT 0,
    current_price REAL,
    realized_pnl REAL DEFAULT 0,
    unrealized_pnl REAL DEFAULT 0,
    status TEXT DEFAULT 'open',
    opened_at TEXT NOT NULL,
    closed_at TEXT,
    trade_ids TEXT DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS journal_entries (
    entry_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    venue TEXT NOT NULL,
    market_id TEXT NOT NULL,
    ticker TEXT DEFAULT '',
    title TEXT DEFAULT '',
    trade_thesis TEXT DEFAULT '',
    signals_triggered TEXT DEFAULT '[]',
    entry_logic TEXT DEFAULT '',
    entry_price REAL,
    target_price REAL,
    stop_price REAL,
    invalidation TEXT DEFAULT '',
    exit_logic TEXT DEFAULT '',
    exit_price REAL,
    exit_timestamp TEXT,
    reflection TEXT DEFAULT '',
    outcome TEXT,
    pnl REAL,
    trade_id TEXT,
    signal_ids TEXT DEFAULT '[]',
    tags TEXT DEFAULT '[]'
);
"""
