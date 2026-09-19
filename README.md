# Halal Momentum Backtest

A monthly-rebalanced momentum strategy over the Shariah-compliant subset of the S&P 500, with a backtest engine, a point-in-time allocator, a SQLite trade log, a FastAPI service, and a React dashboard.

## What it does

1. **Builds a halal universe** — pulls the S&P 500 from Wikipedia, drops sector/industry exclusions (financials, alcohol, tobacco, gambling, defense), then keeps only names with `total_debt / total_assets < 33%` (AAOIFI Shariah debt screen).
2. **Runs a 12-1 momentum backtest** — at each month-end, ranks by the trailing 12-month return (skipping the most recent month), holds top 20 equal-weighted, rebalances monthly. Compared against an equal-weighted halal buy-and-hold and SPY.
3. **Computes today's allocation** — given a dollar amount, weights the top picks proportionally to their momentum score (capped at 15% per name with iterative redistribution).
4. **Logs everything to SQLite** — every run, signal ranking, intended order, fill, and cost. The foundation for later "would top 10 have done better net of fees?" analysis.
5. **Exposes the data via FastAPI** and renders a **React dashboard** on top.

## Tech stack

| Layer | Stack |
|---|---|
| Strategy / backtest | Python · pandas · numpy · yfinance |
| Logging | SQLite (stdlib `sqlite3`) |
| API | FastAPI + uvicorn |
| Frontend | Vite + React + JavaScript + Tailwind v4 + Recharts + TanStack Query |

## Project layout

```
.
├── main.py              # Universe, prices, backtest, equity curve.
├── trading.py           # Point-in-time allocator → share orders. Logs every run.
├── db.py                # SQLite schema + log_* helpers.
├── backend/
│   └── api.py           # FastAPI endpoints reading trades.db + invoking main.py.
├── frontend/            # Vite + React dashboard.
├── cache/               # (gitignored) Cached debt ratios + prices.
├── trades.db            # (gitignored) Trade log database.
├── HISTORY.md           # Project journal — how it evolved, prompt by prompt.
└── README.md
```

## Prerequisites

- **Python 3.12+** (this project was built on 3.14)
- **Node.js 20+**
- Internet access (`yfinance` hits Yahoo Finance; `pandas.read_html` hits Wikipedia for the S&P 500 list)

## Setup

```bash
# Python deps
py -3 -m pip install yfinance pandas numpy matplotlib lxml pyarrow requests fastapi uvicorn

# Frontend deps
cd frontend
npm install
cd ..
```

## Running it

### 1. Run the backtest standalone (CLI)

```bash
py -3 main.py
```

Output: `equity_curve.png`, `equity_curve.csv`, `backtest_log.csv`. First run takes ~5-10 minutes (debt screen hits Yahoo Finance ~250 times); cached after.

### 2. Get an allocation for a dollar amount

```bash
py -3 trading.py 1000
py -3 trading.py 10000 --top 15
py -3 trading.py 1000 --mode dry-run     # default; logs only
```

Logs the run to `trades.db` and writes `allocation.csv`.

### 3. Run the dashboard (two terminals)

```bash
# Terminal 1 — API
py -3 -m uvicorn backend.api:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm run dev
```

Visit **http://localhost:3000**. Auto-generated API docs at **http://localhost:8000/docs**.

The dashboard has five pages: Performance (equity curve + KPIs), Positions (holdings + allocation donut), Costs (fee breakdown), Signals (momentum history + latest picks), Raw data (table browser).

## Notes

- **This is not investment advice.** It's a personal research project. Past performance ≠ future returns. The Shariah screen is a simplified implementation of the AAOIFI standard, not a substitute for proper compliance review.
- **Survivorship bias is present** — the halal universe is built from today's S&P 500 list and today's balance sheets, so companies that fell out of compliance or were delisted during the backtest period are excluded.
- **Backtest results are gross of costs.** The strategy rebalances the whole portfolio every month, which is high turnover, but the reported CAGR and Return/Vol deduct no commission, spread or slippage. Realised returns would be lower, by an amount that depends on the broker and the size of the account. The SQLite trade log already records per-order costs, so a net-of-cost comparison is a natural next step rather than a rewrite.
- **`Return/Vol` is not a Sharpe ratio.** It is annualised return divided by annualised volatility with no risk-free rate subtracted. Over the backtest period the risk-free rate was well above zero, so a true Sharpe ratio would be meaningfully lower.
- **No broker integration is wired in.** The `--mode live` flag in `trading.py` records intent but does not submit orders. See `HISTORY.md` entry #9 for the planned IBKR integration.

## Project history

See [`HISTORY.md`](HISTORY.md) for a chronological log of how the project evolved — prompts, decisions, and what was built at each step.
