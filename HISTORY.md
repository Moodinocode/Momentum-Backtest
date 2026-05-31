# Project History

How this project grew from a single-file experiment into a backtest engine, an allocator, a trade-logging database, an API, and a dashboard. This is the story of the codebase, not a transcript — each section is a chapter, roughly in the order it happened.

---

## It started as one question

The whole thing began with a simple idea: take the top halal companies in the market, compare how they did over the past year, and surface the best performers each month.

The first hard problem was the word "halal." There's no clean, free list of "the top 500 halal companies," so the project had to pick a proxy. Three routes were on the table — screening the S&P 500 directly, accepting a user-supplied ticker list, or borrowing the holdings of Islamic ETFs like SPUS/HLAL/SPSK. The pragmatic choice was to **start from the S&P 500 and apply a Shariah screen** on top of it.

The second question was what "best performing monthly" should actually mean — a leaderboard, a proper backtest, or both. The project committed to a **real momentum backtest**: rank names by trailing momentum, hold the top handful, rebalance every month, and benchmark the result against SPY.

That first version of `main.py` already did a lot: it built the universe with sector and debt screens, pulled three years of prices, computed 12-1 momentum, held the top 20 equal-weighted, rebalanced monthly, and drew an equity curve against SPY — plus CSV and PNG outputs and a cached debt-ratio file.

---

## The first real-world friction

Getting it to run surfaced the usual environment papercuts — Windows, Python 3.14, the `py -3` launcher, and a dependency list of `yfinance, pandas, numpy, matplotlib, lxml, pyarrow`.

The first genuine bug was a `HTTP 403 Forbidden` from Wikipedia. The cause: pandas' `read_html` uses urllib's default User-Agent, and Wikipedia blocks it. The fix was to fetch the page with `requests` under a browser-like User-Agent and hand the HTML string to `read_html`.

This is also where a **working convention** got set that still holds: explain the cause of an error in prose *before* patching it. Every bug since has been diagnosed first, fixed second.

---

## Understanding what the curve actually meant

With the first successful run came a useful clarification about what the chart was really showing. SPY is the SPDR S&P 500 ETF — the "what if you did nothing clever" baseline. But the `Halal Momentum vs SPY` comparison quietly bundled **two separate effects**: the halal screen *and* the momentum strategy. Beating SPY didn't tell you which one was responsible.

The fix-in-waiting was noted here — adding a third line, a halal buy-and-hold, would isolate the screen from the strategy — and parked for later. (It eventually got built; see the dashboard chapter.)

---

## From "what would I buy" to "how much of each"

A backtest tells you the strategy works in the past. The next question was practical: given a real dollar amount today, how do you split it across the picks?

This became `trading.py`. Rather than duplicate the backtest logic, `main.py` was refactored to expose reusable building blocks — `build_halal_universe()` and `latest_signal(top_n)` — so the allocator could call into them.

The interesting decision was what "proportional" should mean. Equal weighting was rejected in favor of **weighting proportional to momentum score** (negatives floored at zero), with a **15% cap per position** and iterative redistribution of the overflow. Rank-based and inverse-volatility weighting were considered and set aside. The result was a small CLI — `py -3 trading.py <amount> [--top N]` — that prints an allocation table and writes `allocation.csv`.

Around this point the project also picked up **version control**. Saving progress stopped meaning "copy the files somewhere" and started meaning "make a commit." Checkpoints have been git commits ever since.

---

## A detour that earned its keep

One throwaway experiment is worth remembering even though its code is gone. The question: if you'd dollar-cost-averaged $100 a month through all of 2025 — $1,200 total — what would it be worth now?

A scratch `test.py` answered it honestly: for each month-end in 2025 it computed the 12-1 signal using **only data available at that date** (no lookahead), applied the same proportional weights, bought fractional shares with each tranche, and never sold. Marked to market at the 2026-05-27 close, the $1,200 had grown to **$1,836 (+53%)**.

The lesson buried in the numbers outlived the script. PLTR was the signal *every single month*, yet the $180 poured into it barely moved — its momentum had already played out before each new tranche arrived. The real money came from catching *new* trends: CIEN (~+630%) and FIX (~+720%). And the 15% position cap — the thing that stopped PLTR from dominating — was quietly what protected the result. The script was deleted afterward; the insight stayed.

---

## Aiming at a real broker (then stepping back)

With a working strategy and allocator, the natural next ambition was to actually place these trades. The exploration was thorough even though it produced no code.

"Connecting to a broker" was unpacked into its real steps: authenticate, read the account, diff desired holdings against current ones, submit orders, wait for fills, and persist state. The broker survey was filtered hard by the actual constraints — a Lebanon-resident, halal-compliant, automatable, small-amount use case — which ruled out CFD brokers (riba, no real ownership), US-only platforms, and anything without a programmatic API. A crypto route via tokenized stocks (Phantom Wallet) was considered and rejected: too few tickers, thin liquidity, synthetic rather than real ownership, and issuer counterparty risk.

The decision landed on **Interactive Brokers** — cash account, no margin, interest-on-credit disabled, fractional shares on — with the ~$0.35 minimum-per-order fee flagged as the main practical drag (~7% on a $100, ~20-order monthly rebalance).

Ultimately live trading was **parked**. The architecture is documented, a future `broker.py` has a clear path against `ib_async`, and the database (next chapter) already has `fills` and `costs` tables waiting for the day it gets wired in.

---

## Instrumenting before the money flows

Rather than wait for the broker, the project built the **logging layer first** — on purpose. Instrumenting before real money moves means the schema can be validated in dry-run mode and "what would I have bought" data starts accumulating immediately.

`db.py` is a SQLite layer (single `trades.db` file, stdlib `sqlite3`, queryable straight into a DataFrame). CSV was too flat, DuckDB and Postgres were overkill. The schema is six tables — `runs`, `signals`, `orders`, `fills`, `costs`, and `account_snapshots`. Two design choices matter: `costs` breaks fees out by `cost_type` so commission, SEC fee, and FX can each be summed independently; and `signals` stores the **full ranking**, not just the picks, so you can later ask "what if top_n had been 10, 30, or 50?" without rerunning the pipeline.

To feed it, `main.py` gained `latest_full_signal()` (with `latest_signal` becoming a thin wrapper), and `trading.py` started writing a `runs` row, the full `signals` table, and one `orders` row per intended buy on every invocation. A `--mode {dry-run,paper,live}` flag arrived too — defaulting to dry-run, recording paper/live intent without acting on it.

---

## A face for the data

With data piling up in SQLite, the project grew a **dashboard**. The stack: Vite + React + JavaScript (not TypeScript) + Tailwind v4 + Recharts + Phosphor icons + React Router + TanStack Query. The visual target was a Triple-style dashboard — light cards on a pale background, violet and mint accents, low density, diamond-marker line charts — with the **light theme locked**, a violet primary (`#a78bfa`) and mint secondary (`#86efac`).

It came up as five pages behind a sidebar — Performance, Positions, Costs, Signals, and Raw data — and was deliberately built against **mock fixtures first**, so the whole UI was runnable before any backend existed.

---

## Closing the loop: real data end to end

The final chapter wired the dashboard to live data and, along the way, finally built the benchmark that had been promised back at the start.

`main.py`'s `momentum_backtest()` now returns a **three-column** equity curve — `Halal Momentum`, `Halal Buy & Hold`, and `SPY`. That middle line is the one noted as missing in the early days: an equal-weighted, monthly-rebalanced hold of all the halal names, which finally separates "did the screen help?" from "did momentum help?"

A FastAPI service (`backend/api.py`) sits in front of it all, exposing `/api/summary`, `/api/equity-curve`, `/api/positions`, `/api/costs`, `/api/runs`, `/api/signals/{id}`, `/api/signal-history`, `/api/latest-allocation`, and `/api/health`. It reads `trades.db` directly and calls into `main.py` for live computation, caching per process so the backtest isn't rerun on every request.

On the frontend, `api.js` replaced the mock layer, all five pages moved to `useQuery` behind a shared `StateWrapper` for consistent loading/empty/error states, and the sidebar gained a backend-status pill that pings `/api/health` every 15 seconds. Empty states even tell you how to populate the database (`py -3 trading.py 100`). Vite proxies `/api/*` to port 8000, so the frontend never has to think about CORS or the backend port.

Two processes run it in dev:

```
py -3 -m uvicorn backend.api:app --reload --port 8000
cd frontend && npm run dev
```

---

## Where the codebase stands

| Path             | Role                                                                                |
|------------------|-------------------------------------------------------------------------------------|
| `main.py`        | Universe, prices, 3-way backtest (Momentum vs Halal B&H vs SPY). Reusable funcs.    |
| `trading.py`     | Point-in-time allocator: dollar amount → share orders. Logs every run.              |
| `db.py`          | SQLite logging layer (runs, signals, orders, fills, costs, snapshots).              |
| `backend/api.py` | FastAPI service exposing trades.db + backtest outputs over HTTP.                    |
| `frontend/`      | Vite + React + JS dashboard, talks to the FastAPI backend.                          |
| `trades.db`      | SQLite database (gitignored, regenerable from schema).                              |
| `cache/`         | Debt-ratio CSV + price pickle (gitignored).                                         |
| `HISTORY.md`     | This file.                                                                          |

## Standing conventions
- Explain the cause of any error in prose before patching it.
- Prefer extending the existing files over creating new ones.
- New checkpoints = git commits.
- Live broker trading is parked, not abandoned — `broker.py` against `ib_async` is the planned path, and the `fills`/`costs` tables are already waiting for it.
