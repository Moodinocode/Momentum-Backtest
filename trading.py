"""
Allocator: turns a dollar amount into a halal momentum portfolio.

Weights are proportional to each stock's 12-1 momentum score (negative
scores floored at 0), with a per-position cap to prevent over-concentration.

Every run is logged to trades.db (see db.py). Default mode is 'dry-run' —
nothing is sent to any broker; we just record what we *would* have done.
"""

import argparse
import sys

import pandas as pd
import yfinance as yf

import db
from main import latest_full_signal, TOP_N

MAX_WEIGHT = 0.15   # no single stock above 15% of the portfolio


def proportional_weights(scores: pd.Series, cap: float = MAX_WEIGHT) -> pd.Series:
    """Weights ∝ scores, floored at 0, capped per name, then renormalized.

    The cap is only satisfiable when ``len(scores) * cap >= 1``: with a 15% cap
    that means at least seven names. Below that no allocation can put every
    weight under the cap, so the redistribution below would spin forever — the
    condition has to be recognised up front instead.
    """
    s = scores.clip(lower=0)
    n = len(s)
    if n == 0:
        return s

    # Equal weight is the only sensible answer when the scores carry no signal,
    # and the only reachable one when the cap cannot be satisfied at all.
    if s.sum() == 0 or n * cap < 1.0:
        return pd.Series(1.0 / n, index=s.index)

    w = s / s.sum()
    # Each pass moves excess off the capped names onto the rest, which can push
    # those over in turn. It converges, but bound it anyway so a pathological
    # input degrades to equal weight rather than hanging.
    for _ in range(100):
        over = w > cap + 1e-9
        if not over.any():
            return w
        excess = (w[over] - cap).sum()
        w[over] = cap
        under = ~over
        if w[under].sum() == 0:
            break
        w[under] += excess * (w[under] / w[under].sum())

    return pd.Series(1.0 / n, index=s.index)


def latest_prices(tickers: list[str]) -> pd.Series:
    data = yf.download(tickers, period="5d", auto_adjust=True,
                       progress=False)["Close"]
    return data.iloc[-1]


def build_allocation(amount: float, top_n: int) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    print(f"Computing latest momentum signal (top {top_n})...")
    full_signal = latest_full_signal()
    signal = full_signal.head(top_n)

    print("Fetching latest prices...")
    prices = latest_prices(signal.index.tolist())

    weights = proportional_weights(signal)
    dollars = weights * amount
    shares = (dollars / prices).round().astype(int)
    actual_dollars = shares * prices

    alloc = pd.DataFrame({
        "momentum":  signal.round(4),
        "weight":    weights.round(4),
        "price":     prices.round(2),
        "target_$":  dollars.round(2),
        "shares":    shares,
        "actual_$":  actual_dollars.round(2),
    }).sort_values("weight", ascending=False)
    return alloc, full_signal, weights


def main():
    p = argparse.ArgumentParser(description="Halal momentum allocator")
    p.add_argument("amount", type=float, help="Dollar amount to allocate")
    p.add_argument("--top", type=int, default=TOP_N,
                   help=f"Number of holdings (default {TOP_N})")
    p.add_argument("--mode", choices=["dry-run", "paper", "live"],
                   default="dry-run",
                   help="dry-run = log only (default); paper/live = also submit orders (not yet implemented)")
    args = p.parse_args()

    if args.amount <= 0:
        sys.exit("amount must be positive")

    db.init_db()

    alloc, full_signal, weights = build_allocation(args.amount, args.top)

    # log everything
    run_id = db.log_run(amount=args.amount, top_n=args.top, mode=args.mode)
    db.log_signals(run_id, full_signal, weights)
    for ticker, row in alloc.iterrows():
        if row["shares"] <= 0:
            continue
        db.log_order(
            run_id=run_id,
            ticker=ticker,
            side="BUY",
            intended_shares=float(row["shares"]),
            intended_price=float(row["price"]),
            order_type="MKT",
            time_in_force="DAY",
            status=args.mode,  # 'dry-run' / 'paper' / 'live'
        )

    invested = float(alloc["actual_$"].sum())
    cash = args.amount - invested
    db.update_run_totals(run_id, invested, cash)

    print(f"\n=== Allocation for ${args.amount:,.2f}  ({args.mode}) ===")
    print(alloc.to_string())
    print(f"\nInvested: ${invested:,.2f}   Cash leftover: ${cash:,.2f}")
    print(f"Logged to {db.DB_PATH} (run_id={run_id}).")

    if args.mode in ("paper", "live"):
        print(f"\nNOTE: '{args.mode}' mode is recorded but no broker is connected yet — "
              "orders were logged but NOT submitted.")

    alloc.to_csv("allocation.csv")


if __name__ == "__main__":
    main()
