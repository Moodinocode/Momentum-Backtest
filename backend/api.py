"""
FastAPI backend for the dashboard.

Reads trades.db for orders/runs/costs and invokes main.py for live computations
(equity curve, current signals, mark-to-market prices).

Run with:
    uvicorn backend.api:app --reload --port 8000
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
import yfinance as yf
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Make project root importable so `import main`, `import db` works
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import db
import main as backtest

app = FastAPI(title="Halal Momentum Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- in-process cache to avoid recomputing the backtest on every request ----------
_cache: dict = {}


def _equity_df() -> pd.DataFrame:
    """Run the backtest once per process and cache the equity DataFrame."""
    if "equity" not in _cache:
        end = pd.Timestamp.today().normalize()
        start = end - pd.DateOffset(years=backtest.LOOKBACK_YEARS)
        halal = backtest.build_halal_universe()
        prices = backtest.get_prices(
            halal, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")
        )
        equity, log = backtest.momentum_backtest(prices)
        _cache["equity"] = equity
        _cache["log"] = log
        _cache["prices"] = prices
    return _cache["equity"]


def _latest_prices_for(tickers: list[str]) -> dict[str, float]:
    """Most recent close for a set of tickers, using a small yfinance batch call.
    Returns whatever it can; missing tickers are silently dropped."""
    if not tickers:
        return {}
    try:
        data = yf.download(tickers, period="5d", auto_adjust=True, progress=False)["Close"]
    except Exception:
        return {}
    if data is None or data.empty:
        return {}
    if isinstance(data, pd.Series):
        last = data.dropna()
        return {tickers[0]: float(last.iloc[-1])} if not last.empty else {}
    last = data.ffill()
    if last.empty:
        return {}
    last = last.iloc[-1]
    return {t: float(v) for t, v in last.items() if pd.notna(v)}


# ---------- endpoints ----------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/runs")
def list_runs():
    df = db.query(
        "SELECT id, timestamp, amount, top_n, mode, total_invested, leftover_cash "
        "FROM runs ORDER BY id DESC"
    )
    return df.to_dict(orient="records")


@app.get("/api/equity-curve")
def equity_curve():
    """Backtest equity curve (Halal Momentum vs Halal B&H vs SPY)."""
    eq = _equity_df().copy()
    eq.index = eq.index.strftime("%Y-%m-%d")
    eq = eq.reset_index().rename(columns={"index": "date"})
    return eq.to_dict(orient="records")


@app.get("/api/positions")
def positions():
    """Aggregate intended buys from the orders table → current notional position.
    Marks to market with latest yfinance close."""
    df = db.query(
        "SELECT ticker, SUM(intended_shares) AS shares, "
        "AVG(intended_price) AS avg_cost "
        "FROM orders WHERE side='BUY' GROUP BY ticker"
    )
    if df.empty:
        return []
    prices = _latest_prices_for(df["ticker"].tolist())
    df["price_now"] = df["ticker"].map(prices)
    df = df.dropna(subset=["price_now"])
    df["value_now"] = df["shares"] * df["price_now"]
    df["pnl"] = df["value_now"] - df["shares"] * df["avg_cost"]
    df["pnl_pct"] = df["price_now"] / df["avg_cost"] - 1
    df = df.sort_values("value_now", ascending=False)
    return df.round(4).to_dict(orient="records")


@app.get("/api/summary")
def summary():
    pos = positions()
    n_runs = int(db.query("SELECT COUNT(*) AS n FROM runs")["n"].iloc[0])
    total_invested = float(
        db.query("SELECT COALESCE(SUM(total_invested),0) AS s FROM runs")["s"].iloc[0]
    )
    current_value = sum(p["value_now"] for p in pos)
    pnl = current_value - total_invested
    return {
        "total_invested": round(total_invested, 2),
        "current_value": round(current_value, 2),
        "pnl": round(pnl, 2),
        "return_pct": round(pnl / total_invested, 4) if total_invested > 0 else 0,
        "n_runs": n_runs,
        "n_unique_tickers": len(pos),
    }


@app.get("/api/costs")
def costs():
    """Total costs per run, with per-type breakdown."""
    df = db.query(
        """
        SELECT r.id AS run_id, r.timestamp AS date, c.cost_type, SUM(c.amount) AS amount
        FROM costs c
        JOIN fills  f ON c.fill_id = f.id
        JOIN orders o ON f.order_id = o.id
        JOIN runs   r ON o.run_id  = r.id
        GROUP BY r.id, c.cost_type
        ORDER BY r.id
        """
    )
    if df.empty:
        return []
    wide = df.pivot_table(
        index=["run_id", "date"], columns="cost_type", values="amount", fill_value=0
    ).reset_index()
    return wide.to_dict(orient="records")


@app.get("/api/signals/{run_id}")
def signals(run_id: int):
    df = db.query(
        "SELECT ticker, momentum, rank, weight FROM signals "
        "WHERE run_id = ? ORDER BY rank",
        (run_id,),
    )
    if df.empty:
        raise HTTPException(status_code=404, detail=f"No signals for run {run_id}")
    return df.to_dict(orient="records")


@app.get("/api/signal-history")
def signal_history(top: int = 5):
    """Momentum score over time for the most-frequently-picked tickers."""
    most_picked = db.query(
        "SELECT ticker, COUNT(*) AS n FROM signals WHERE weight > 0 "
        "GROUP BY ticker ORDER BY n DESC LIMIT ?",
        (top,),
    )
    tickers = most_picked["ticker"].tolist()
    if not tickers:
        return []
    placeholders = ",".join("?" * len(tickers))
    df = db.query(
        f"""
        SELECT r.timestamp AS date, s.ticker, s.momentum, s.rank
        FROM signals s JOIN runs r ON s.run_id = r.id
        WHERE s.ticker IN ({placeholders})
        ORDER BY r.timestamp, s.ticker
        """,
        tuple(tickers),
    )
    out = []
    for ticker, group in df.groupby("ticker"):
        out.append({
            "ticker": ticker,
            "series": group[["date", "momentum", "rank"]].to_dict(orient="records"),
        })
    return out


@app.get("/api/latest-allocation")
def latest_allocation():
    """Re-runs the signal computation; returns top-N picks with momentum scores.
    For the 'what would I buy today?' view."""
    signal = backtest.latest_signal()
    return [
        {"ticker": t, "momentum": round(float(v), 4), "rank": i + 1}
        for i, (t, v) in enumerate(signal.items())
    ]
