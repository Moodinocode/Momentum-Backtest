"""
SQLite logging layer. Single file: trades.db in project root.

Schema:
  runs               one row per trading.py execution
  signals            per-ticker momentum score + rank + assigned weight per run
  orders             intended orders (dry-run or submitted)
  fills              actual fills from the broker (empty until IBKR is wired in)
  costs              per-fill fee breakdown (commission, regulatory, fx, ...)
  account_snapshots  cash / equity / positions at run time
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path("trades.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp       TEXT NOT NULL,
    amount          REAL NOT NULL,
    top_n           INTEGER NOT NULL,
    mode            TEXT NOT NULL,
    total_invested  REAL,
    leftover_cash   REAL
);

CREATE TABLE IF NOT EXISTS signals (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id    INTEGER NOT NULL REFERENCES runs(id),
    ticker    TEXT NOT NULL,
    momentum  REAL,
    rank      INTEGER,
    weight    REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_signals_run ON signals(run_id);

CREATE TABLE IF NOT EXISTS orders (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id           INTEGER NOT NULL REFERENCES runs(id),
    ticker           TEXT NOT NULL,
    side             TEXT NOT NULL,
    intended_shares  REAL NOT NULL,
    intended_price   REAL,
    order_type       TEXT,
    time_in_force    TEXT,
    status           TEXT NOT NULL,
    broker_order_id  TEXT,
    created_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_run ON orders(run_id);

CREATE TABLE IF NOT EXISTS fills (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL REFERENCES orders(id),
    filled_shares  REAL NOT NULL,
    fill_price     REAL NOT NULL,
    filled_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fills_order ON fills(order_id);

CREATE TABLE IF NOT EXISTS costs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    fill_id    INTEGER NOT NULL REFERENCES fills(id),
    cost_type  TEXT NOT NULL,
    amount     REAL NOT NULL,
    currency   TEXT NOT NULL DEFAULT 'USD'
);
CREATE INDEX IF NOT EXISTS idx_costs_fill ON costs(fill_id);

CREATE TABLE IF NOT EXISTS account_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          INTEGER REFERENCES runs(id),
    timestamp       TEXT NOT NULL,
    cash            REAL,
    total_equity    REAL,
    positions_json  TEXT
);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create tables if they don't exist. Safe to call every run."""
    with connect() as c:
        c.executescript(SCHEMA)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---------- writers ----------
def log_run(amount: float, top_n: int, mode: str) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO runs (timestamp, amount, top_n, mode) VALUES (?, ?, ?, ?)",
            (_now(), amount, top_n, mode),
        )
        return cur.lastrowid


def update_run_totals(run_id: int, total_invested: float, leftover_cash: float) -> None:
    with connect() as c:
        c.execute(
            "UPDATE runs SET total_invested = ?, leftover_cash = ? WHERE id = ?",
            (total_invested, leftover_cash, run_id),
        )


def log_signals(run_id: int, signal: pd.Series, weights: pd.Series) -> None:
    """signal: ticker -> momentum score (full ranking).
    weights: ticker -> assigned weight (only the picks; others get 0)."""
    ranked = signal.sort_values(ascending=False)
    rows = [
        (run_id, t, float(score), rank + 1, float(weights.get(t, 0.0)))
        for rank, (t, score) in enumerate(ranked.items())
    ]
    with connect() as c:
        c.executemany(
            "INSERT INTO signals (run_id, ticker, momentum, rank, weight) "
            "VALUES (?, ?, ?, ?, ?)",
            rows,
        )


def log_order(
    run_id: int,
    ticker: str,
    side: str,
    intended_shares: float,
    intended_price: float | None = None,
    order_type: str = "MKT",
    time_in_force: str = "DAY",
    status: str = "dry-run",
    broker_order_id: str | None = None,
) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO orders (run_id, ticker, side, intended_shares, intended_price, "
            "order_type, time_in_force, status, broker_order_id, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (run_id, ticker, side, intended_shares, intended_price,
             order_type, time_in_force, status, broker_order_id, _now()),
        )
        return cur.lastrowid


def log_fill(order_id: int, filled_shares: float, fill_price: float) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO fills (order_id, filled_shares, fill_price, filled_at) "
            "VALUES (?, ?, ?, ?)",
            (order_id, filled_shares, fill_price, _now()),
        )
        return cur.lastrowid


def log_cost(fill_id: int, cost_type: str, amount: float, currency: str = "USD") -> None:
    with connect() as c:
        c.execute(
            "INSERT INTO costs (fill_id, cost_type, amount, currency) VALUES (?, ?, ?, ?)",
            (fill_id, cost_type, amount, currency),
        )


def log_account_snapshot(
    run_id: int | None,
    cash: float | None,
    total_equity: float | None,
    positions: dict | None,
) -> None:
    with connect() as c:
        c.execute(
            "INSERT INTO account_snapshots (run_id, timestamp, cash, total_equity, positions_json) "
            "VALUES (?, ?, ?, ?, ?)",
            (run_id, _now(), cash, total_equity,
             json.dumps(positions) if positions is not None else None),
        )


# ---------- read helpers ----------
def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SELECT and return a DataFrame. For ad-hoc analysis."""
    with connect() as c:
        return pd.read_sql_query(sql, c, params=params)


if __name__ == "__main__":
    init_db()
    print(f"Initialized {DB_PATH.resolve()}")
