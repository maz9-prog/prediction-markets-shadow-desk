
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.core.logging import get_logger
from app.core.utils import utcnow
from app.models.report import ResearchNote
from app.services.analytics_service import (
    compute_performance_report,
    generate_spread_summary,
)
from app.services.journal_service import generate_journal_summary
from app.storage import repositories

logger = get_logger("services.reporting")


def generate_daily_research_note(
    output_dir: str = "data/exports",
) -> ResearchNote:
    today = utcnow().strftime("%Y-%m-%d")

    markets = repositories.get_all_markets()
    signals = repositories.get_recent_signals(limit=50)
    trades = repositories.get_all_trades()
    journal = repositories.get_journal_entries(limit=10)

    market_summary = (
        f"Tracking {len(markets)} markets across Polymarket and Kalshi. "
    )
    poly_count = sum(1 for m in markets if m.venue.value == "polymarket")
    kalshi_count = sum(1 for m in markets if m.venue.value == "kalshi")
    market_summary += f"Polymarket: {poly_count}, Kalshi: {kalshi_count}."

    spread = generate_spread_summary()
    if spread:
        market_summary += (
            f" Avg spread: {spread.get('avg_spread', 0):.4f}, "
            f"tightest: {spread.get('tightest_spread', 0):.4f}."
        )

    signals_summary = f"Generated {len(signals)} signals today. "
    by_family: dict[str, int] = {}
    for s in signals:
        by_family[s.family.value] = by_family.get(s.family.value, 0) + 1
    signals_summary += ", ".join(f"{k}: {v}" for k, v in by_family.items())

    trades_summary = f"Executed {len(trades)} paper trades. "

    perf = compute_performance_report()
    pnl_summary = (
        f"Total PnL: {perf.total_pnl:.4f}. "
        f"Win rate: {perf.win_rate:.1%}. "
        f"Best: {perf.best_trade_pnl:.4f}, Worst: {perf.worst_trade_pnl:.4f}."
    )

    journal_highlights = [
        f"[{j.ticker}] {j.trade_thesis[:100]}" for j in journal[:5] if j.trade_thesis
    ]

    note = ResearchNote(
        date=today,
        market_summary=market_summary,
        signals_summary=signals_summary,
        trades_summary=trades_summary,
        pnl_summary=pnl_summary,
        journal_highlights=journal_highlights,
    )

    output_path = Path(output_dir) / f"research_note_{today}.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    md_content = _format_research_note_md(note)
    output_path.write_text(md_content)
    logger.info("Research note saved to %s", output_path)

    return note


def _format_research_note_md(note: ResearchNote) -> str:
    lines = [
        f"# Daily Research Note — {note.date}",
        f"*Generated at {note.generated_at.strftime('%Y-%m-%d %H:%M UTC')}*\n",
        "## Market Overview",
        note.market_summary,
        "",
        "## Signal Activity",
        note.signals_summary,
        "",
        "## Trading Activity",
        note.trades_summary,
        "",
        "## PnL Summary",
        note.pnl_summary,
        "",
    ]

    if note.journal_highlights:
        lines.append("## Journal Highlights")
        for h in note.journal_highlights:
            lines.append(f"- {h}")
        lines.append("")

    if note.notable_observations:
        lines.append("## Notable Observations")
        for obs in note.notable_observations:
            lines.append(f"- {obs}")
        lines.append("")

    return "\n".join(lines)


def generate_full_report(output_dir: str = "data/exports") -> str:
    perf = compute_performance_report()
    spread = generate_spread_summary()
    journal_md = generate_journal_summary()
    note = generate_daily_research_note(output_dir)

    output_path = Path(output_dir) / "full_report.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Prediction Markets Shadow Desk — Full Report",
        f"*Generated {utcnow().strftime('%Y-%m-%d %H:%M UTC')}*\n",
        "## Performance Summary",
        f"- **Total Trades:** {perf.total_trades}",
        f"- **Total PnL:** {perf.total_pnl:.4f}",
        f"- **Win Rate:** {perf.win_rate:.1%}",
        f"- **Best Trade:** {perf.best_trade_pnl:.4f}",
        f"- **Worst Trade:** {perf.worst_trade_pnl:.4f}",
        "",
        "## Spread & Liquidity",
        f"- **Markets Tracked:** {spread.get('total_markets', 0)}",
        f"- **Avg Spread:** {spread.get('avg_spread', 0):.4f}",
        f"- **Median Spread:** {spread.get('median_spread', 0):.4f}",
        f"- **Total Volume:** {spread.get('total_volume', 0):,.0f}",
        "",
        "---",
        "",
        journal_md,
    ]

    output_path.write_text("\n".join(lines))
    logger.info("Full report saved to %s", output_path)
    return str(output_path)
