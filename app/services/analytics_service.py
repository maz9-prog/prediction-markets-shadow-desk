
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.core.logging import get_logger
from app.models.report import PerformanceReport
from app.storage import repositories

logger = get_logger("services.analytics")


def compute_performance_report() -> PerformanceReport:
    trades = repositories.get_all_trades()
    positions = repositories.get_all_positions()

    if not trades:
        return PerformanceReport()

    signal_stats: dict[str, dict] = defaultdict(lambda: {"trades": 0, "pnl": 0, "wins": 0})
    signals = repositories.get_recent_signals(limit=500)
    signal_map = {s.signal_id: s for s in signals}

    total_pnl = 0.0
    pnls = []
    for pos in positions:
        pnl = pos.realized_pnl + pos.unrealized_pnl
        pnls.append(pnl)
        total_pnl += pnl

    best = max(pnls) if pnls else 0
    worst = min(pnls) if pnls else 0
    wins = sum(1 for p in pnls if p > 0)
    win_rate = wins / len(pnls) if pnls else 0

    for trade in trades:
        if trade.signal_id and trade.signal_id in signal_map:
            sig = signal_map[trade.signal_id]
            family = sig.family.value
        else:
            family = "manual"
        signal_stats[family]["trades"] += 1

    return PerformanceReport(
        total_trades=len(trades),
        total_pnl=round(total_pnl, 4),
        best_trade_pnl=round(best, 4),
        worst_trade_pnl=round(worst, 4),
        win_rate=round(win_rate, 4),
        per_signal_breakdown=dict(signal_stats),
    )


def generate_pnl_chart(output_path: str = "data/exports/pnl_chart.png") -> str:
    trades = repositories.get_all_trades()
    if not trades:
        logger.warning("No trades for PnL chart")
        return ""

    trades.sort(key=lambda t: t.timestamp)

    timestamps = []
    cumulative = []
    running = 0.0

    positions = repositories.get_all_positions()
    for pos in sorted(positions, key=lambda p: p.opened_at):
        running += pos.realized_pnl
        timestamps.append(pos.opened_at)
        cumulative.append(running)

    if not timestamps:
        return ""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(timestamps, cumulative, linewidth=1.5, color="#2196F3")
    ax.fill_between(timestamps, cumulative, alpha=0.1, color="#2196F3")
    ax.set_title("Cumulative Paper PnL", fontsize=14, fontweight="bold")
    ax.set_xlabel("Time")
    ax.set_ylabel("PnL (units)")
    ax.grid(True, alpha=0.3)
    ax.axhline(y=0, color="gray", linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    logger.info("PnL chart saved to %s", output_path)
    return output_path


def generate_spread_summary() -> dict:
    markets = repositories.get_all_markets()
    if not markets:
        return {}

    spreads = [m.spread for m in markets if m.spread is not None]
    volumes = [m.volume for m in markets if m.volume is not None and m.volume > 0]

    return {
        "total_markets": len(markets),
        "markets_with_spread": len(spreads),
        "avg_spread": round(sum(spreads) / len(spreads), 6) if spreads else 0,
        "median_spread": round(sorted(spreads)[len(spreads) // 2], 6) if spreads else 0,
        "tightest_spread": round(min(spreads), 6) if spreads else 0,
        "widest_spread": round(max(spreads), 6) if spreads else 0,
        "total_volume": round(sum(volumes), 2) if volumes else 0,
        "avg_volume": round(sum(volumes) / len(volumes), 2) if volumes else 0,
    }
