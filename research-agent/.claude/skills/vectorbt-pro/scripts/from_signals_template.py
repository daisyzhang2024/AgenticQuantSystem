"""
VectorBT Pro — Signal-based backtest scaffold (Portfolio.from_signals).

Use when the strategy is naturally expressed as boolean entry/exit conditions
(crossovers, threshold breaks, breakouts) with optional stop-loss / take-profit.

Run: python from_signals_template.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import vectorbtpro as vbt


# -----------------------------------------------------------------------------
# 1. DATA
# -----------------------------------------------------------------------------

def load_data(symbols: list[str], start: str, end: str, freq: str = "1D"):
    """Return (open, high, low, close) DataFrames with DatetimeIndex.

    Replace this body with the project's data source: vbt.YFData, vbt.CCXTData,
    vbt.BinanceData, ArcticDB, parquet, CSV, etc.
    """
    data = vbt.YFData.pull(symbols, start=start, end=end, timeframe=freq)
    return (
        data.get("Open"),
        data.get("High"),
        data.get("Low"),
        data.get("Close"),
    )


# -----------------------------------------------------------------------------
# 2. SIGNALS
# -----------------------------------------------------------------------------

def build_signals(close: pd.DataFrame, fast: int, slow: int):
    """Build entry/exit boolean arrays. Same shape as close.

    This template implements a simple MA crossover. Replace with the actual
    strategy logic — RSI thresholds, breakouts, multi-condition logic, etc.
    """
    fast_ma = vbt.MA.run(close, window=fast).ma
    slow_ma = vbt.MA.run(close, window=slow).ma

    entries = fast_ma.vbt.crossed_above(slow_ma)
    exits = fast_ma.vbt.crossed_below(slow_ma)
    return entries, exits


# -----------------------------------------------------------------------------
# 3. PORTFOLIO
# -----------------------------------------------------------------------------

def run_backtest(close, entries, exits, *, freq: str = "1D"):
    pf = vbt.Portfolio.from_signals(
        close=close,
        entries=entries,
        exits=exits,
        init_cash=100_000,
        fees=0.001,
        slippage=0.0005,
        sl_stop=0.05,
        tp_stop=0.10,
        direction="longonly",
        freq=freq,
    )
    return pf


# -----------------------------------------------------------------------------
# 4. ANALYSIS & VALIDATION
# -----------------------------------------------------------------------------

def summarize(pf: vbt.Portfolio):
    metrics = {
        "total_return": pf.total_return(),
        "annualized_return": pf.annualized_return(),
        "sharpe_ratio": pf.sharpe_ratio(),
        "sortino_ratio": pf.sortino_ratio(),
        "calmar_ratio": pf.calmar_ratio(),
        "max_drawdown": pf.max_drawdown(),
        "win_rate": pf.trades.win_rate(),
        "profit_factor": pf.trades.profit_factor(),
        "n_trades": pf.trades.count(),
    }
    if isinstance(pf.total_return(), pd.Series):
        return pd.DataFrame(metrics)
    return pd.Series(metrics)


def validate(pf: vbt.Portfolio):
    n = pf.trades.count()
    if isinstance(n, pd.Series):
        n = n.sum()
    if n == 0:
        raise RuntimeError(
            "Zero trades. Likely causes: (1) signals never trigger, "
            "(2) entries/exits misaligned with close, "
            "(3) accumulate=False filtered them out."
        )
    sharpe = pf.sharpe_ratio()
    if isinstance(sharpe, pd.Series):
        if sharpe.isna().all():
            raise RuntimeError("All Sharpe values NaN. Check freq.")
    elif pd.isna(sharpe):
        raise RuntimeError("Sharpe is NaN. Check freq.")


# -----------------------------------------------------------------------------
# 5. MAIN
# -----------------------------------------------------------------------------

def main():
    SYMBOLS = ["SPY", "QQQ", "IWM"]
    START = "2018-01-01"
    END = "2024-12-31"
    FREQ = "1D"

    open_, high, low, close = load_data(SYMBOLS, START, END, FREQ)
    print(f"Loaded {close.shape[0]} bars × {close.shape[1]} symbols")

    entries, exits = build_signals(close, fast=10, slow=50)
    pf = run_backtest(close, entries, exits, freq=FREQ)

    validate(pf)
    print("\n=== Summary ===")
    print(summarize(pf))
    print("\n=== Full stats (per symbol) ===")
    print(pf.stats(agg_func=None))

    # pf.save("results/from_signals.pickle")
    # pf.plot().show()


if __name__ == "__main__":
    main()
