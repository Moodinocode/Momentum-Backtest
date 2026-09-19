"""
Halal Momentum Backtest
-----------------------
Universe : S&P 500, Shariah-screened (sector exclusions + debt/assets < 33%)
Signal   : 12-1 month momentum (trailing 12-month return, skipping most recent month)
Rule     : Each month-end, hold top N equal-weighted, rebalance monthly
Benchmark: SPY
"""

from __future__ import annotations

import time
from pathlib import Path

import io
import numpy as np
import pandas as pd
import requests
import yfinance as yf
import matplotlib.pyplot as plt

# ---------- Config ----------
LOOKBACK_YEARS   = 3       # need >12m of history before the first rebalance
TOP_N            = 20      # portfolio size
MOMENTUM_LOOKBACK = 12     # months
MOMENTUM_SKIP     = 1      # skip most recent month
MAX_DEBT_RATIO    = 0.33   # Shariah debt screen
CACHE_DIR        = Path("cache")
CACHE_DIR.mkdir(exist_ok=True)

# GICS sectors / industries that are non-compliant
EXCLUDED_SECTORS = {"Financial Services", "Financials"}
EXCLUDED_INDUSTRY_KEYWORDS = [
    "bank", "insurance", "capital markets", "asset management",
    "alcohol", "brewer", "distiller", "winer",
    "tobacco",
    "gambling", "casino", "resort & casino",
    "defense", "aerospace & defense", "weapon",
    "adult",
]


# ---------- Universe ----------
def get_sp500() -> pd.DataFrame:
    """S&P 500 constituents from Wikipedia."""
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    headers = {"User-Agent": "Mozilla/5.0 (compatible; MomentumBacktest/1.0)"}
    html = requests.get(url, headers=headers, timeout=15).text
    df = pd.read_html(io.StringIO(html))[0]
    df = df.rename(columns={"Symbol": "ticker", "GICS Sector": "sector",
                            "GICS Sub-Industry": "industry"})
    df["ticker"] = df["ticker"].str.replace(".", "-", regex=False)
    return df[["ticker", "sector", "industry"]]


def sector_screen(df: pd.DataFrame) -> pd.DataFrame:
    mask = ~df["sector"].isin(EXCLUDED_SECTORS)
    industry_lc = df["industry"].str.lower()
    for kw in EXCLUDED_INDUSTRY_KEYWORDS:
        mask &= ~industry_lc.str.contains(kw, na=False)
    return df[mask].reset_index(drop=True)


def debt_screen(tickers: list[str]) -> list[str]:
    """Keep tickers whose total debt / total assets < MAX_DEBT_RATIO."""
    cache = CACHE_DIR / "debt_ratios.csv"
    if cache.exists():
        ratios = pd.read_csv(cache, index_col=0)["ratio"].to_dict()
    else:
        ratios = {}

    todo = [t for t in tickers if t not in ratios]
    for i, t in enumerate(todo):
        try:
            bs = yf.Ticker(t).balance_sheet
            if bs is None or bs.empty:
                ratios[t] = np.nan
                continue
            latest = bs.iloc[:, 0]
            debt = latest.get("Total Debt", np.nan)
            assets = latest.get("Total Assets", np.nan)
            ratios[t] = float(debt) / float(assets) if assets else np.nan
        except Exception:
            ratios[t] = np.nan
        if (i + 1) % 25 == 0:
            print(f"  debt screen: {i+1}/{len(todo)}")
            pd.Series(ratios, name="ratio").to_frame().to_csv(cache)
        time.sleep(0.05)

    pd.Series(ratios, name="ratio").to_frame().to_csv(cache)
    kept = [t for t, r in ratios.items()
            if t in tickers and pd.notna(r) and r < MAX_DEBT_RATIO]
    return kept


# ---------- Prices ----------
def get_prices(tickers: list[str], start: str, end: str) -> pd.DataFrame:
    cache = CACHE_DIR / f"prices_{start}_{end}.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    data = yf.download(tickers + ["SPY"], start=start, end=end,
                       auto_adjust=True, progress=False)["Close"]
    data = data.dropna(how="all", axis=1)
    data.to_parquet(cache)
    return data


# ---------- Backtest ----------
def momentum_backtest(prices: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    spy = prices["SPY"]
    px = prices.drop(columns=["SPY"])

    monthly = px.resample("ME").last()
    spy_m = spy.resample("ME").last()

    # 12-1 momentum: return from t-13 to t-1
    mom = monthly.shift(MOMENTUM_SKIP) / monthly.shift(MOMENTUM_LOOKBACK + MOMENTUM_SKIP) - 1

    monthly_ret = monthly.pct_change()
    spy_ret = spy_m.pct_change()

    port_ret = pd.Series(index=monthly.index, dtype=float)
    picks_log = []

    for date in monthly.index:
        signal = mom.loc[date].dropna()
        if len(signal) < TOP_N:
            continue
        top = signal.nlargest(TOP_N).index.tolist()
        # next-month return
        try:
            nxt = monthly.index[monthly.index.get_loc(date) + 1]
        except IndexError:
            break
        r = monthly_ret.loc[nxt, top].mean()
        port_ret.loc[nxt] = r
        picks_log.append({"rebalance": date.date(),
                          "next_month": nxt.date(),
                          "return": r,
                          "holdings": ", ".join(top)})

    port_ret = port_ret.dropna()
    bench_ret = spy_ret.reindex(port_ret.index)

    # Halal buy-and-hold: equal-weighted across all halal names, monthly rebalance.
    # Isolates the screen effect from the momentum-picking effect.
    halal_bh_ret = monthly_ret.mean(axis=1).reindex(port_ret.index)

    equity = pd.DataFrame({
        "Halal Momentum":     (1 + port_ret).cumprod(),
        "Halal Buy & Hold":   (1 + halal_bh_ret).cumprod(),
        "SPY":                (1 + bench_ret).cumprod(),
    })
    log = pd.DataFrame(picks_log)
    return equity, log


def build_halal_universe() -> list[str]:
    """Run the full universe pipeline and return the halal ticker list."""
    sp = get_sp500()
    sp = sector_screen(sp)
    return debt_screen(sp["ticker"].tolist())


def latest_full_signal() -> pd.Series:
    """Full 12-1 momentum ranking at the latest month-end (all halal tickers)."""
    end = pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(years=LOOKBACK_YEARS)
    halal = build_halal_universe()
    prices = get_prices(halal, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
    px = prices.drop(columns=["SPY"], errors="ignore")
    monthly = px.resample("ME").last()
    mom = monthly.shift(MOMENTUM_SKIP) / monthly.shift(MOMENTUM_LOOKBACK + MOMENTUM_SKIP) - 1
    return mom.iloc[-1].dropna().sort_values(ascending=False)


def latest_signal(top_n: int = TOP_N) -> pd.Series:
    """Top-N picks from today's signal."""
    return latest_full_signal().head(top_n)


def summary(equity: pd.DataFrame) -> pd.DataFrame:
    """Headline statistics for each equity curve.

    `Return/Vol` is annualised return divided by annualised volatility. That is
    a Sharpe ratio with the risk-free rate taken as zero, which over this period
    it was not, so it is named for what it actually measures rather than being
    labelled Sharpe.

    All figures are gross: the backtest rebalances monthly without deducting
    commission, spread or slippage, so realised returns would be lower.
    """
    rets = equity.pct_change().dropna()

    # The curve is (1 + r).cumprod(), so its final value is the growth factor
    # over every period in it — len(equity), not len(rets). Annualising over
    # pct_change's output drops a period and overstates CAGR.
    n_months = len(equity)
    cagr = equity.iloc[-1] ** (12 / n_months) - 1

    vol = rets.std() * np.sqrt(12)
    ret_vol = (rets.mean() * 12) / vol
    mdd = (equity / equity.cummax() - 1).min()
    return pd.DataFrame({"CAGR": cagr, "Vol": vol, "Return/Vol": ret_vol, "MaxDD": mdd})


# ---------- Main ----------
def main():
    end = pd.Timestamp.today().normalize()
    start = end - pd.DateOffset(years=LOOKBACK_YEARS)

    print("[1/4] Fetching S&P 500...")
    sp = get_sp500()
    print(f"      {len(sp)} tickers")

    print("[2/4] Sector / industry screen...")
    sp = sector_screen(sp)
    print(f"      {len(sp)} after exclusions")

    print("[3/4] Debt screen (debt/assets < 33%)...")
    halal = debt_screen(sp["ticker"].tolist())
    print(f"      {len(halal)} halal-compliant")

    print("[4/4] Downloading prices...")
    prices = get_prices(halal, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))

    print("Running momentum backtest...")
    equity, log = momentum_backtest(prices)

    print("\n=== Performance ===")
    print(summary(equity).round(3))

    print("\n=== Monthly top picks (last 12 rebalances) ===")
    for _, row in log.tail(12).iterrows():
        print(f"{row['next_month']}  ret={row['return']:+.2%}  "
              f"top5={', '.join(row['holdings'].split(', ')[:5])}")

    log.to_csv("backtest_log.csv", index=False)
    equity.to_csv("equity_curve.csv")

    equity.plot(title="Halal Momentum vs SPY", figsize=(10, 5))
    plt.ylabel("Growth of $1")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("equity_curve.png", dpi=120)
    print("\nSaved: backtest_log.csv, equity_curve.csv, equity_curve.png")


if __name__ == "__main__":
    main()
