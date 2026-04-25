"""
VectorBT Pro — Order-based backtest scaffold (Portfolio.from_orders).

Use when order sizes are computed directly per bar (DCA, custom sizing,
event-driven). For target-weight rebalancing, see target_weights_template.py.

This template implements monthly dollar-cost averaging across multiple assets.

Run: python from_orders_template.py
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
# 2. ORDERS
# -----------------------------------------------------------------------------

def build_dca_orders(
    close: pd.DataFrame,
    monthly_contribution: float,
) -> tuple[pd.DataFrame, pd.Series]:
    """Generate monthly DCA orders and matching cash deposits.

    Returns:
        order_size: DataFrame of dollar amounts to invest per asset per bar (NaN = skip)
        deposits: Series of cash deposits per bar
    """
    n_assets = len(close.columns)
    per_asset = monthly_contribution / n_assets

    order_size = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    deposits = pd.Series(0.0, index=close.index)

    # First trading day of each month
    month_starts = close.resample("MS").first().index
    valid = month_starts[month_starts.isin(close.index)]

    order_size.loc[valid] = per_asset
    deposits.loc[valid] = monthly_contribution

    return order_size, deposits


# -----------------------------------------------------------------------------
# 3. PORTFOLIO
# -----------------------------------------------------------------------------

def run_backtest(
    close: pd.DataFrame,
    order_size: pd.DataFrame,
    deposits: pd.Series,
    *,
    freq: str = "1D",
):
    pf = vbt.Portfolio.from_orders(
        close=close,
        size=order_size,
        size_type="value",            # interpret as dollars, not units
        price=close,
        cash_deposits=deposits,
        init_cash=0,                  # all capital comes from deposits
        cash_sharing=True,
        group_by=True,
        fees=0.001,
        slippage=0.0005,
        freq=freq,
    )
    return pf


# -----------------------------------------------------------------------------
# 4. ANALYSIS
# -----------------------------------------------------------------------------

def summarize(pf: vbt.Portfolio):
    return pd.Series({
        "total_invested": pf.cash_deposits.sum(),
        "final_value": pf.value().iloc[-1],
        "total_return": pf.total_return(),
        "money_weighted_return": pf.annualized_return(),
        "sharpe_ratio": pf.sharpe_ratio(),
        "max_drawdown": pf.max_drawdown(),
        "n_orders": pf.orders.count().sum() if hasattr(pf.orders.count(), "sum") else pf.orders.count(),
    })


def validate(pf: vbt.Portfolio):
    n_orders = pf.orders.count()
    if isinstance(n_orders, pd.Series):
        n_orders = n_orders.sum()
    if n_orders == 0:
        raise RuntimeError("Zero orders filled. Check order_size alignment with close index.")


# -----------------------------------------------------------------------------
# 5. MAIN
# -----------------------------------------------------------------------------

def main():
    SYMBOLS = ["SPY", "QQQ", "GLD", "TLT"]
    START = "2015-01-01"
    END = "2024-12-31"
    FREQ = "1D"
    MONTHLY = 1000.0

    close = load_data(SYMBOLS, START, END, FREQ)
    print(f"Loaded {close.shape[0]} bars × {close.shape[1]} symbols")

    order_size, deposits = build_dca_orders(close, MONTHLY)
    pf = run_backtest(close, order_size, deposits, freq=FREQ)

    validate(pf)
    print("\n=== Summary ===")
    print(summarize(pf))
    print("\n=== Final allocations ===")
    final_alloc = pf.allocations().iloc[-1]
    print(final_alloc)

    # pf.save("results/from_orders.pickle")
    # pf.plot().show()


if __name__ == "__main__":
    main()
