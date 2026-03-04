
from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from app.core.enums import FillModel, OrderSide, SignalDirection, SignalFamily, Venue
from app.core.logging import get_logger
from app.core.utils import brier_score
from app.execution.shadow_fill_model import simulate_fill
from app.models.market import NormalizedMarket
from app.models.report import BacktestResult
from app.models.snapshot import MarketSnapshot
from app.storage import repositories
from app.strategies.fair_value_deviation import fair_value_deviation_signal
from app.strategies.momentum import momentum_signal
from app.strategies.orderbook_imbalance import orderbook_imbalance_signal

logger = get_logger("services.backtest")


def run_backtest(
    strategy: SignalFamily | None = None,
    max_snapshots: int = 5000,
) -> list[BacktestResult]:
    all_snapshots = repositories.get_all_snapshots(limit=max_snapshots)
    if not all_snapshots:
        logger.warning("No snapshots available for backtesting")
        return []

    by_market: dict[str, list[MarketSnapshot]] = defaultdict(list)
    for snap in all_snapshots:
        by_market[snap.market_id].append(snap)

    for market_id in by_market:
        by_market[market_id].sort(key=lambda s: s.timestamp)

    strategies_to_test = (
        [strategy] if strategy else
        [SignalFamily.ORDERBOOK_IMBALANCE, SignalFamily.MOMENTUM, SignalFamily.FAIR_VALUE_DEVIATION]
    )

    results = []
    for strat in strategies_to_test:
        result = _backtest_strategy(strat, by_market)
        results.append(result)

    baseline = _compute_baseline(by_market)
    results.append(baseline)

    return results


def _backtest_strategy(
    strategy: SignalFamily,
    by_market: dict[str, list[MarketSnapshot]],
) -> BacktestResult:
    trades_pnl: list[float] = []
    cumulative_pnl: list[float] = []
    running_pnl = 0.0
    brier_scores: list[float] = []
    start_date: datetime | None = None
    end_date: datetime | None = None

    for market_id, snapshots in by_market.items():
        if len(snapshots) < 5:
            continue

        for i in range(5, len(snapshots)):
            past_snapshots = snapshots[:i]
            current_snap = snapshots[i]

            if start_date is None:
                start_date = current_snap.timestamp
            end_date = current_snap.timestamp

            market = NormalizedMarket(
                venue=current_snap.venue,
                market_id=current_snap.market_id,
                ticker=current_snap.ticker,
                title="",
                yes_price=current_snap.yes_price,
                no_price=current_snap.no_price,
                bid=current_snap.bid,
                ask=current_snap.ask,
                spread=current_snap.spread,
            )

            signal = None
            try:
                if strategy == SignalFamily.ORDERBOOK_IMBALANCE:
                    signal = orderbook_imbalance_signal(market)
                elif strategy == SignalFamily.MOMENTUM:
                    signal = momentum_signal(market, past_snapshots)
                elif strategy == SignalFamily.FAIR_VALUE_DEVIATION:
                    signal = fair_value_deviation_signal(market, past_snapshots)
            except Exception:
                continue

            if not signal or signal.direction == SignalDirection.NO_TRADE:
                continue

            if i + 1 < len(snapshots):
                next_snap = snapshots[i + 1]
                entry_price = current_snap.mid_price or current_snap.yes_price or 0.5
                exit_price = next_snap.mid_price or next_snap.yes_price or 0.5

                if signal.direction == SignalDirection.LONG_YES:
                    pnl = exit_price - entry_price
                elif signal.direction == SignalDirection.LONG_NO:
                    pnl = entry_price - exit_price
                else:
                    pnl = entry_price - exit_price

                pnl -= 0.005

                trades_pnl.append(pnl)
                running_pnl += pnl
                cumulative_pnl.append(running_pnl)

                outcome = 1.0 if exit_price > entry_price else 0.0
                forecast = signal.confidence if signal.direction == SignalDirection.LONG_YES else (1 - signal.confidence)
                brier_scores.append(brier_score(forecast, outcome))

    num_trades = len(trades_pnl)
    if num_trades == 0:
        return BacktestResult(strategy=strategy.value)

    hits = sum(1 for p in trades_pnl if p > 0)
    hit_rate = hits / num_trades

    peak = 0.0
    max_dd = 0.0
    for pnl_cum in cumulative_pnl:
        peak = max(peak, pnl_cum)
        dd = peak - pnl_cum
        max_dd = max(max_dd, dd)

    return BacktestResult(
        strategy=strategy.value,
        start_date=start_date,
        end_date=end_date,
        num_trades=num_trades,
        hit_rate=round(hit_rate, 4),
        avg_edge=round(sum(trades_pnl) / num_trades, 6),
        total_pnl=round(sum(trades_pnl), 4),
        max_drawdown=round(max_dd, 4),
        brier_score=round(sum(brier_scores) / len(brier_scores), 4) if brier_scores else None,
    )


def _compute_baseline(by_market: dict[str, list[MarketSnapshot]]) -> BacktestResult:
    total_pnl = 0.0
    num_markets = 0

    for market_id, snapshots in by_market.items():
        if len(snapshots) < 2:
            continue
        first = snapshots[0].mid_price or snapshots[0].yes_price
        last = snapshots[-1].mid_price or snapshots[-1].yes_price
        if first is not None and last is not None:
            total_pnl += last - first
            num_markets += 1

    return BacktestResult(
        strategy="baseline_hold",
        num_trades=num_markets,
        total_pnl=round(total_pnl, 4),
        hit_rate=0.0,
        avg_edge=round(total_pnl / max(num_markets, 1), 6),
    )
