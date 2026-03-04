
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

st.set_page_config(
    page_title="Shadow Desk",
    page_icon="📊",
    layout="wide",
)


def main():
    from app.core.logging import setup_logging
    from app.storage.db import init_db

    setup_logging()
    init_db()

    from app.storage import repositories
    from app.services.analytics_service import compute_performance_report, generate_spread_summary

    st.title("📊 Prediction Markets Shadow Desk")
    st.caption("Research + Paper Trading Dashboard")

    st.sidebar.header("Controls")
    if st.sidebar.button("🔄 Sync Markets"):
        import asyncio
        from app.services.market_ingestion import sync_all_markets
        with st.spinner("Syncing..."):
            markets = asyncio.run(sync_all_markets())
        st.sidebar.success(f"Synced {len(markets)} markets")

    if st.sidebar.button("⚡ Generate Signals"):
        from app.services.signal_engine import generate_all_signals
        with st.spinner("Generating..."):
            signals = generate_all_signals()
        st.sidebar.success(f"Generated {len(signals)} signals")

    tab1, tab2, tab3, tab4 = st.tabs(["Markets", "Signals", "Positions", "Journal"])

    with tab1:
        st.header("Active Markets")
        markets = repositories.get_all_markets()
        if markets:
            import pandas as pd
            df = pd.DataFrame([{
                "Venue": m.venue.value,
                "Ticker": m.ticker[:30] or m.market_id[:15],
                "Title": m.title[:60],
                "Yes $": m.yes_price,
                "Spread": m.spread,
                "Volume": m.volume,
            } for m in markets[:50]])
            st.dataframe(df, use_container_width=True)

            spreads = [m.spread for m in markets if m.spread is not None and m.spread > 0]
            if spreads:
                st.subheader("Spread Distribution")
                st.bar_chart(spreads[:50])
        else:
            st.info("No markets loaded. Click 'Sync Markets' to fetch data.")

    with tab2:
        st.header("Recent Signals")
        signals = repositories.get_recent_signals(limit=30)
        if signals:
            import pandas as pd
            df = pd.DataFrame([{
                "Time": s.timestamp.strftime("%H:%M:%S"),
                "Family": s.family.value,
                "Direction": s.direction.value,
                "Ticker": s.ticker[:25],
                "Confidence": f"{s.confidence:.3f}",
                "Edge": f"{s.expected_edge:.4f}" if s.expected_edge else "—",
            } for s in signals])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No signals generated yet.")

    with tab3:
        st.header("Portfolio")
        perf = compute_performance_report()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Trades", perf.total_trades)
        col2.metric("Total PnL", f"{perf.total_pnl:.4f}")
        col3.metric("Win Rate", f"{perf.win_rate:.1%}")
        col4.metric("Best Trade", f"{perf.best_trade_pnl:.4f}")

        positions = repositories.get_all_positions()
        if positions:
            import pandas as pd
            df = pd.DataFrame([{
                "Venue": p.venue.value,
                "Ticker": p.ticker[:25],
                "Side": p.side.value,
                "Size": p.size,
                "Entry": f"{p.avg_entry_price:.4f}",
                "Realized": f"{p.realized_pnl:.4f}",
                "Status": p.status.value,
            } for p in positions])
            st.dataframe(df, use_container_width=True)

    with tab4:
        st.header("Trade Journal")
        entries = repositories.get_journal_entries(limit=20)
        if entries:
            for e in entries:
                with st.expander(
                    f"{e.timestamp.strftime('%Y-%m-%d %H:%M')} — {e.title[:50]}"
                ):
                    st.markdown(f"**Venue:** {e.venue.value}")
                    st.markdown(f"**Thesis:** {e.trade_thesis}")
                    if e.entry_price:
                        st.markdown(f"**Entry:** {e.entry_price:.4f}")
                    if e.target_price:
                        st.markdown(f"**Target:** {e.target_price:.4f} | **Stop:** {e.stop_price}")
                    if e.reflection:
                        st.markdown(f"**Reflection:** {e.reflection}")
        else:
            st.info("No journal entries yet.")


if __name__ == "__main__":
    main()
