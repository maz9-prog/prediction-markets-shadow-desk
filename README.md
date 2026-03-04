# Prediction Markets Shadow Desk

Personal project I built to get hands-on with prediction market microstructure before interviewing for trading roles. It pulls live data from Polymarket and Kalshi, runs some basic quant signals, and lets me paper trade without risking any money.

**Venues:** Polymarket (read-only) · Kalshi (demo sandbox)  
**Stack:** Python 3.11, FastAPI, httpx, SQLite, pandas, Streamlit  

---

## what it does

I wanted something that felt like a real (small) trading desk, not just another dashboard. So it:

- ingests live markets from both Polymarket and Kalshi
- normalizes everything into one schema (these venues have very different data formats)
- runs 3 signal strategies I wrote against the data
- paper-executes trades with realistic fill assumptions
- backtests against historical snapshots (no peeking at future data)
- keeps a trade journal so I can actually reflect on what worked
- spits out daily research notes

Basically the workflow I'd want on a real desk, just without the real money.

---

## architecture

```
CLI / FastAPI / Streamlit
         ↓
   Service Layer
   (ingestion, signals, execution, portfolio, backtest, etc.)
         ↓
   Venue Adapters
   Polymarket (Gamma API + CLOB)  |  Kalshi (public + demo)
         ↓
   SQLite (WAL mode)
```

---

## getting started

```bash
git clone <repo-url> && cd prediction-markets-shadow-desk
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python scripts/bootstrap_demo.py
```

That last command seeds some demo data so you can play around immediately without waiting for API calls.

Then pick what you want to do:

```bash
python -m app.main sync-markets        # pull live markets
python -m app.main generate-signals    # run signal strategies
python -m app.main paper-trade         # execute paper trades
python -m app.main backtest            # test strategies on history
python -m app.main report              # generate research note
python -m app.main serve               # start the API
streamlit run app/dashboard/streamlit_app.py
```

---

## the signals

I implemented three signal families. They're deliberately simple; the point is to show I can think about these problems, not to pretend I've found alpha.

**Order-Book Imbalance** looks at where the last trade price sits relative to the bid-ask midpoint. If it's consistently trading near the ask, that's buy-side pressure. Near the bid, sell-side. Basic but it works surprisingly well on thin prediction markets.

**Momentum** tracks price moves across 1min, 5min, and 30min windows. Also checks for exhaustion, since big fast moves in binary markets tend to revert as you approach 0 or 1.

**Fair Value Deviation** builds a simple fair value estimate from rolling median + moving average, then flags markets that are trading meaningfully above or below. Threshold adjusts with realized vol so it doesn't fire constantly in choppy markets.

Each signal spits out a direction, confidence score, rationale, and expected edge.

---

## execution model

Polymarket doesn't have a public trading API, so I simulate fills using the observed bid/ask. Three fill models:

- **Mid**: fill at midpoint, kind of optimistic
- **Touch**: fill at the ask (buys) or bid (sells)
- **Half-spread penalty**: most realistic, adds a quarter-spread cost

Kalshi has a demo sandbox with mock funds, so I route orders there when credentials are set up. Falls back to shadow fills otherwise.

Every trade gets slippage in bps. Default is 50 but you can crank it up to stress test.

---

## backtesting

The backtest engine replays stored snapshots chronologically. At each timestep it only sees past data (`snapshots[:i]`, never current or future). This is the part I'm most careful about because lookahead bias basically invalidates everything.

It reports hit rate, avg edge, max drawdown, and Brier score (because calibration matters more than raw accuracy for probabilistic forecasts). Also runs a naive hold baseline so I can't fool myself.

---

## data sources

- **Polymarket**: [Gamma API](https://gamma-api.polymarket.com/markets) for discovery, [CLOB](https://clob.polymarket.com) for orderbook. All public, no auth.
- **Kalshi**: [public API](https://api.elections.kalshi.com/trade-api/v2) for market data, [demo API](https://demo-api.kalshi.co/trade-api/v2) for paper orders (needs credentials).

No real money involved anywhere.

---

## tests

```bash
python -m pytest tests/ -v
```

35 tests across normalizer, signals, shadow execution, and backtesting.

---

## limitations / things I'd improve

The signals are simple on purpose. They show the thinking, not production alpha. A real version would want:

- external data feeds (polls, econ data) for event-specific models
- cross-venue arb detection
- websocket streaming instead of polling
- market-maker inventory modeling
- proper risk limits
- Brier decomposition and calibration plots

Also, historical data is limited to what the system captures while running. No backfill from venues.

---

## project structure

```
app/
  main.py
  config.py
  api/
  core/
  models/
  venues/
  services/
  strategies/
  execution/
  storage/
  reports/
  dashboard/
scripts/
tests/
data/
```
