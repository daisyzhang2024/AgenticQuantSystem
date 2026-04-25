"""
VectorBT Pro — Target-weight rebalancing scaffold (Portfolio.from_orders + targetpercent).

Use when target portfolio weights are known at rebalance dates and VBT should
compute the trades to reach them. Examples: equal-weight, momentum-ranked,
threshold-based allocations.

This template implements 12-1 momentum on the top 5 assets, rebalanced monthly.

Run: python target_weights_template.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import vectorbtpro as vbt


# -----------------------------------------------------------------------------
# 1. DATA
# -----------------------------------------------------------------------------

def load_data(symbols: list[str], start: str, end: str, freq: str = "1D"):
    data = vbt.YFData.pull(symbols, start=start, end=end, timeframe=freq)
    return data.get("Close")


# -----------------------------------------------------------------------------
# 2. WEIGHTS
# -----------------------------------------------------------------------------

def build_momentum_weights(
    close: pd.DataFrame,
    top_n: int = 5,
    lookback_bars: int = 252,
    skip_bars: int = 21,
) -> pd.DataFrame:
    """Momentum-ranked top-N equal-weight, monthly rebalance.

    Returns a DataFrame of target weights with NaN on non-rebalance days.
    Replace this function's body for other weight schemes (equal-weight,
    threshold-based, custom rankings, etc.).
    """
    # 12-1 momentum: total return over lookback_bars, ending skip_bars ago
    momentum = close.pct_change(periods=lookback_bars).shift(skip_bars)

    weights = pd.DataFrame(np.nan, index=close.index, columns=close.columns)

    # Rebalance on first trading day of each month
    month_starts = close.resample("MS").first().index
    valid = month_starts[month_starts.isin(close.index)]

    for ts in valid:
        if ts not in momentum.index or momentum.loc[ts].isna().all():
            continue
        rank = momentum.loc[ts].rank(ascending=False)
        is_top = rank <= top_n
        weights.loc[ts] = np.where(is_top, 1.0 / top_n, 0.0)

    return weights


# -----------------------------------------------------------------------------
# 3. PORTFOLIO
# -----------------------------------------------------------------------------

def run_backtest(close: pd.DataFrame, weights: pd.DataFrame, *, freq: str = "1D"):
    pf = vbt.Portfolio.from_orders(
        close=close,
        size=weights,
        size_type="targetpercent",
        group_by=True,                # treat all columns as one portfolio
        cash_sharing=True,            # share cash across columns
        call_seq="auto",              # CRITICAL: sells before buys on rebalance
        init_cash=100_000,
        fees=0.001,
        slippage=0.0005,
        freq=freq,
    )
    return pf


# -----------------------------------------------------------------------------
# 4. ANALYSIS & VALIDATION
# -----------------------------------------------------------------------------

def summarize(pf: vbt.Portfolio):
    return pd.Series({
        "total_return": pf.total_return(),
        "annualized_return": pf.annualized_return(),
        "sharpe_ratio": pf.sharpe_ratio(),
        "sortino_ratio": pf.sortino_ratio(),
        "calmar_ratio": pf.calmar_ratio(),
        "max_drawdown": pf.max_drawdown(),
        "n_rebalances": pf.orders.count().sum() if hasattr(pf.orders.count(), "sum") else pf.orders.count(),
    })


def validate(pf: vbt.Portfolio, weights: pd.DataFrame):
    rebalance_dates = weights.dropna(how="all").index
    if len(rebalance_dates) == 0:
        raise RuntimeError("No rebalance dates found. Check weights DataFrame.")

    n_orders = pf.orders.count()
    if isinstance(n_orders, pd.Series):
        n_orders = n_orders.sum()
    if n_orders == 0:
        raise RuntimeError(
            "Zero orders. Likely causes: (1) weights all NaN or zero, "
            "(2) call_seq not 'auto' causing cash rejection, "
            "(3) group_by/cash_sharing not set."
        )

    sharpe = pf.sharpe_ratio()
    if pd.isna(sharpe) if not isinstance(sharpe, pd.Series) else sharpe.isna().all():
        raise RuntimeError("Sharpe is NaN. Check freq.")


# -----------------------------------------------------------------------------
# 5. MAIN
# -----------------------------------------------------------------------------

def main():
    SYMBOLS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "GLD", "VNQ", "DBC", "HYG"]
    START = "2015-01-01"
    END = "2024-12-31"
    FREQ = "1D"

    close = load_data(SYMBOLS, START, END, FREQ)
    print(f"Loaded {close.shape[0]} bars × {close.shape[1]} symbols")

    weights = build_momentum_weights(close, top_n=5, lookback_bars=252, skip_bars=21)
    print(f"Generated {weights.dropna(how='all').shape[0]} rebalance dates")

    pf = run_backtest(close, weights, freq=FREQ)
    validate(pf, weights)

    print("\n=== Summary ===")
    print(summarize(pf))
    print("\n=== Last 3 target allocations ===")
    print(weights.dropna(how="all").tail(3))

    # pf.save("results/target_weights.pickle")
    # pf.plot().show()


if __name__ == "__main__":
    main()
