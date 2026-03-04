
from __future__ import annotations


def get_resume_bullets() -> list[str]:
    return [
        (
            "Built a multi-venue prediction market analytics desk ingesting live data from "
            "Polymarket (Gamma API + CLOB) and Kalshi (public + demo sandbox), normalizing "
            "200+ binary event markets into a unified schema with real-time bid/ask, spread, "
            "and implied probability tracking."
        ),
        (
            "Designed and implemented 3 quantitative signal families — order-book imbalance, "
            "short-horizon momentum (1m/5m/30m), and fair-value deviation — generating "
            "actionable trade signals with calibrated confidence scores and expected edge "
            "estimates across both venues."
        ),
        (
            "Developed a paper execution engine with configurable fill models (mid/touch/"
            "half-spread penalty), venue-specific routing (shadow fills for Polymarket, "
            "Kalshi demo sandbox orders), position tracking, and mark-to-market PnL "
            "accounting with slippage assumptions."
        ),
        (
            "Created a historical backtesting pipeline replaying 5,000+ market snapshots "
            "with strict no-lookahead-bias constraints, computing hit rate, average edge, "
            "maximum drawdown, and Brier score calibration metrics against a naive hold baseline."
        ),
    ]


def get_alternate_project_names() -> list[str]:
    return [
        "Event Horizon — Prediction Market Microstructure Research Desk",
        "Forecast Alpha — Multi-Venue Prediction Market Signal & Execution Platform",
    ]


def get_portfolio_description() -> str:
    return (
        "Prediction Markets Shadow Desk is a research-grade analytics and paper-trading "
        "platform that ingests live market data from Polymarket and Kalshi, generates "
        "quantitative trading signals using order-book imbalance, momentum, and fair-value "
        "deviation models, and executes paper trades through venue-specific shadow and sandbox "
        "execution engines. The system includes a historical backtesting pipeline with Brier "
        "score calibration, structured trade journaling, and automated daily research notes — "
        "built to demonstrate deep practical engagement with prediction market microstructure "
        "and disciplined model-building."
    )


def get_cover_letter_paragraph() -> str:
    return (
        "To prepare for a career in prediction markets trading, I built a complete "
        "research and paper-trading desk that ingests live data from Polymarket and Kalshi, "
        "normalizes it into a unified market schema, and runs quantitative signal strategies "
        "including order-book imbalance detection, short-horizon momentum, and fair-value "
        "deviation scoring. The system executes paper trades through configurable shadow fill "
        "models and Kalshi's demo sandbox, tracks positions with realistic slippage assumptions, "
        "and backtests strategies against historical snapshots with Brier score calibration. "
        "This project reflects genuine obsession with prediction market microstructure, "
        "familiarity with both decentralized (Polymarket/CLOB) and regulated (Kalshi) protocol "
        "designs, and the disciplined, falsifiable approach to forecasting that separates "
        "serious quantitative work from surface-level exploration."
    )


def print_all() -> None:
    print("=" * 70)
    print("RESUME BULLETS")
    print("=" * 70)
    for i, bullet in enumerate(get_resume_bullets(), 1):
        print(f"\n{i}. {bullet}")

    print(f"\n{'=' * 70}")
    print("ALTERNATE PROJECT NAMES")
    print("=" * 70)
    for name in get_alternate_project_names():
        print(f"  • {name}")

    print(f"\n{'=' * 70}")
    print("PORTFOLIO DESCRIPTION")
    print("=" * 70)
    print(get_portfolio_description())

    print(f"\n{'=' * 70}")
    print("COVER LETTER PARAGRAPH")
    print("=" * 70)
    print(get_cover_letter_paragraph())


if __name__ == "__main__":
    print_all()
