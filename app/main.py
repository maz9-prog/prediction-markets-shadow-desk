
from __future__ import annotations

import asyncio

import typer
from rich.console import Console
from rich.table import Table

console = Console()
cli_app = typer.Typer(
    name="shadowdesk",
    help="Prediction Markets Shadow Desk — research & paper-trading CLI",
    no_args_is_help=True,
)


def _init() -> None:
    from app.core.logging import setup_logging
    from app.storage.db import init_db

    setup_logging()
    init_db()


@cli_app.command()
def sync_markets(limit: int = typer.Option(100, help="Max markets per venue")):
    _init()
    from app.services.market_ingestion import sync_all_markets

    markets = asyncio.run(sync_all_markets(limit=limit))

    table = Table(title=f"Synced {len(markets)} Markets")
    table.add_column("Venue", style="cyan")
    table.add_column("Ticker", style="green")
    table.add_column("Title", max_width=50)
    table.add_column("Yes $", justify="right")
    table.add_column("Spread", justify="right")
    table.add_column("Volume", justify="right")

    for m in markets[:30]:
        table.add_row(
            m.venue.value,
            m.ticker[:25] if m.ticker else m.market_id[:12],
            m.title[:50],
            f"{m.yes_price:.3f}" if m.yes_price else "—",
            f"{m.spread:.4f}" if m.spread else "—",
            f"{m.volume:,.0f}" if m.volume else "—",
        )

    console.print(table)
    if len(markets) > 30:
        console.print(f"  ... and {len(markets) - 30} more")


@cli_app.command()
def run_live(
    cycles: int = typer.Option(0, help="Number of poll cycles (0=infinite)"),
    interval: int = typer.Option(30, help="Poll interval in seconds"),
):
    _init()
    from app.services.live_monitor import run_live_loop

    console.print("[bold green]Starting live monitoring...[/bold green]")
    console.print(f"  Interval: {interval}s | Cycles: {cycles or '∞'}")
    asyncio.run(run_live_loop(cycles=cycles))


@cli_app.command()
def generate_signals():
    _init()
    from app.services.signal_engine import generate_all_signals

    signals = generate_all_signals()

    table = Table(title=f"Generated {len(signals)} Signals")
    table.add_column("Family", style="cyan")
    table.add_column("Direction", style="yellow")
    table.add_column("Ticker", style="green")
    table.add_column("Confidence", justify="right")
    table.add_column("Edge", justify="right")
    table.add_column("Rationale", max_width=60)

    for s in signals[:20]:
        table.add_row(
            s.family.value,
            s.direction.value,
            s.ticker[:20] or s.market_id[:12],
            f"{s.confidence:.3f}",
            f"{s.expected_edge:.4f}" if s.expected_edge else "—",
            s.rationale[:60],
        )

    console.print(table)


@cli_app.command()
def paper_trade(
    max_trades: int = typer.Option(5, help="Max number of trades to execute"),
    size: float = typer.Option(1.0, help="Trade size"),
):
    _init()
    from app.core.enums import SignalDirection
    from app.services.execution_engine import execute_signal
    from app.services.journal_service import create_entry_from_trade
    from app.services.portfolio_engine import process_trade
    from app.storage import repositories

    signals = repositories.get_recent_signals(limit=max_trades * 2)
    actionable = [s for s in signals if s.direction != SignalDirection.NO_TRADE][:max_trades]

    console.print(f"[bold]Executing {len(actionable)} paper trades...[/bold]")

    for signal in actionable:
        trade = asyncio.run(execute_signal(signal, size=size))
        if trade:
            process_trade(trade)
            create_entry_from_trade(trade, signal)
            console.print(
                f"  ✓ {trade.side.value} {trade.ticker} @ {trade.price:.4f} "
                f"({trade.fill_model.value})"
            )


@cli_app.command()
def backtest(strategy: str = typer.Option("all", help="Strategy family or 'all'")):
    _init()
    from app.core.enums import SignalFamily
    from app.services.backtest_engine import run_backtest

    strat = None
    if strategy != "all":
        strat = SignalFamily(strategy)

    results = run_backtest(strategy=strat)

    table = Table(title="Backtest Results")
    table.add_column("Strategy", style="cyan")
    table.add_column("Trades", justify="right")
    table.add_column("Hit Rate", justify="right")
    table.add_column("Avg Edge", justify="right")
    table.add_column("Total PnL", justify="right")
    table.add_column("Max DD", justify="right")
    table.add_column("Brier", justify="right")

    for r in results:
        table.add_row(
            r.strategy,
            str(r.num_trades),
            f"{r.hit_rate:.1%}",
            f"{r.avg_edge:.4f}",
            f"{r.total_pnl:.4f}",
            f"{r.max_drawdown:.4f}",
            f"{r.brier_score:.4f}" if r.brier_score else "—",
        )

    console.print(table)


@cli_app.command()
def report():
    _init()
    from app.services.reporting_service import generate_daily_research_note, generate_full_report

    note = generate_daily_research_note()
    console.print(f"[green]Research note generated for {note.date}[/green]")

    path = generate_full_report()
    console.print(f"[green]Full report saved to {path}[/green]")


@cli_app.command()
def export_resume_bullets():
    _init()
    from app.reports.resume_bullets import get_resume_bullets, get_portfolio_description

    bullets = get_resume_bullets()
    console.print("\n[bold cyan]Resume Bullets:[/bold cyan]")
    for bullet in bullets:
        console.print(f"  • {bullet}")

    desc = get_portfolio_description()
    console.print(f"\n[bold cyan]Portfolio Description:[/bold cyan]")
    console.print(f"  {desc}")


@cli_app.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Host to bind"),
    port: int = typer.Option(8000, help="Port"),
):
    _init()
    import uvicorn
    from app.api.routes_health import router as health_router
    from app.api.routes_markets import router as markets_router
    from app.api.routes_positions import router as positions_router
    from app.api.routes_reports import router as reports_router
    from app.api.routes_signals import router as signals_router
    from fastapi import FastAPI

    app = FastAPI(
        title="Prediction Markets Shadow Desk",
        description="Research + paper-trading API for prediction markets",
        version="0.1.0",
    )
    app.include_router(health_router)
    app.include_router(markets_router, prefix="/api")
    app.include_router(signals_router, prefix="/api")
    app.include_router(positions_router, prefix="/api")
    app.include_router(reports_router, prefix="/api")

    console.print(f"[bold green]Starting server at http://{host}:{port}[/bold green]")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    cli_app()
