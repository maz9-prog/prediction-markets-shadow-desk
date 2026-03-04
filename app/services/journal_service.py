
from __future__ import annotations

from app.core.enums import SignalDirection
from app.core.logging import get_logger
from app.models.journal import JournalEntry
from app.models.signal import Signal
from app.models.trade import Trade
from app.storage import repositories

logger = get_logger("services.journal")


def create_entry_from_trade(
    trade: Trade,
    signal: Signal | None = None,
    thesis: str = "",
    target: float | None = None,
    stop: float | None = None,
    invalidation: str = "",
) -> JournalEntry:
    entry_logic = f"Executed {trade.side.value} {trade.size} contracts @ {trade.price:.4f}"
    if trade.fill_model:
        entry_logic += f" (fill model: {trade.fill_model.value})"

    signals_triggered = []
    signal_ids = []
    trade_thesis = thesis

    if signal:
        signals_triggered.append(
            f"{signal.family.value}: {signal.direction.value} "
            f"(confidence={signal.confidence:.2f})"
        )
        signal_ids.append(signal.signal_id)
        if not trade_thesis:
            trade_thesis = signal.rationale

    entry = JournalEntry(
        venue=trade.venue,
        market_id=trade.market_id,
        ticker=trade.ticker,
        title=trade.title,
        trade_thesis=trade_thesis,
        signals_triggered=signals_triggered,
        entry_logic=entry_logic,
        entry_price=trade.price,
        target_price=target,
        stop_price=stop,
        invalidation=invalidation or "Signal invalidated if price moves >5% against thesis",
        trade_id=trade.trade_id,
        signal_ids=signal_ids,
        tags=[trade.venue.value, signal.family.value if signal else "manual"],
    )

    repositories.insert_journal_entry(entry)
    logger.info("Journal entry %s created for trade %s", entry.entry_id, trade.trade_id)
    return entry


def update_entry_exit(
    entry_id: str,
    exit_price: float,
    exit_logic: str = "",
    reflection: str = "",
    outcome: str = "",
    pnl: float | None = None,
) -> JournalEntry | None:
    entries = repositories.get_journal_entries(limit=500)
    entry = next((e for e in entries if e.entry_id == entry_id), None)
    if not entry:
        logger.warning("Journal entry %s not found", entry_id)
        return None

    from app.core.utils import utcnow

    entry.exit_price = exit_price
    entry.exit_logic = exit_logic
    entry.exit_timestamp = utcnow()
    entry.reflection = reflection
    entry.outcome = outcome
    if pnl is not None:
        entry.pnl = pnl
    elif entry.entry_price is not None:
        entry.pnl = round(exit_price - entry.entry_price, 6)

    from app.storage.db import get_connection
    conn = get_connection()
    try:
        conn.execute("DELETE FROM journal_entries WHERE entry_id = ?", (entry_id,))
        conn.commit()
    finally:
        conn.close()
    repositories.insert_journal_entry(entry)

    logger.info("Journal entry %s updated with exit @ %.4f", entry_id, exit_price)
    return entry


def generate_journal_summary() -> str:
    entries = repositories.get_journal_entries(limit=20)
    if not entries:
        return "No journal entries recorded yet."

    lines = ["# Trade Journal — Recent Entries\n"]
    for entry in entries:
        lines.append(f"## {entry.timestamp.strftime('%Y-%m-%d %H:%M')} — {entry.title}")
        lines.append(f"**Venue:** {entry.venue.value} | **Ticker:** {entry.ticker}")
        if entry.trade_thesis:
            lines.append(f"**Thesis:** {entry.trade_thesis}")
        if entry.entry_price is not None:
            lines.append(f"**Entry:** {entry.entry_price:.4f}")
        if entry.target_price is not None:
            lines.append(f"**Target:** {entry.target_price:.4f} | **Stop:** {entry.stop_price or 'N/A'}")
        if entry.exit_price is not None:
            lines.append(f"**Exit:** {entry.exit_price:.4f} | **PnL:** {entry.pnl or 'N/A'}")
        if entry.reflection:
            lines.append(f"**Reflection:** {entry.reflection}")
        lines.append("")

    return "\n".join(lines)
