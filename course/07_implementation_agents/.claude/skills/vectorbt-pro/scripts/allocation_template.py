"""
VectorBT Pro — Allocation scaffold (PortfolioOptimizer).

Use when weights come from an optimizer (mean-variance, risk parity, HRP,
custom). PortfolioOptimizer handles the rebalance schedule and produces a
Portfolio.

This template implements inverse-volatility weighting with monthly rebalancing.
Swap the `optimize_func` for other schemes (mean-variance, risk parity, HRP),
or use `from_pypfopt` / `from_riskfolio` for those libraries' built-in solvers.

Run: python allocation_template.py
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
# 2. OPTIMIZER
# -----------------------------------------------------------------------------

def inverse_volatility(prices: pd.DataFrame) -> pd.Series:
    """Inverse-volatility weights from the lookback window of prices.

    Replace with any optimizer that takes prices and returns a weight Series.
    Examples: risk parity, mean-variance, HRP, Black-Litterman, custom.
    """
    rets = prices.pct_change().dropna()
    if rets.shape[0] < 5:
        # Not enough history — equal weight fallback
        n = prices.shape[1]
        return pd.Series(1.0 / n, index=prices.columns)

    vol = rets.std()
    vol = vol.replace(0, np.nan).fillna(vol.mean())
    inv = 1.0 / vol
    return inv / inv.sum()


def risk_parity(prices: pd.DataFrame) -> pd.Series:
    """Equal risk contribution via inverse-vol approximation (placeholder).

    For exact ERC, use riskfolio-lib's RP solver via from_riskfolio with
    obj='Sharpe', rm='MV', port_cls='HCPortfolio'.
    """
    return inverse_volatility(prices)


# -----------------------------------------------------------------------------
# 3. PORTFOLIO OPTIMIZER
# -----------------------------------------------------------------------------

def build_pfo(close: pd.DataFrame, freq: str = "1D"):
    """Build a PortfolioOptimizer with custom optimize function."""
    pfo = vbt.PortfolioOptimizer.from_optimize_func(
        wrapper=close.vbt.wrapper,
        optimize_func=inverse_volatility,
        every="M",                    # monthly rebalance
        lookback_period="252D",       # 1 year of data passed to optimizer
        prices=close,
    )
    return pfo


def build_pfo_pypfopt(close: pd.DataFrame, freq: str = "1D"):
    """Alternative: use PyPortfolioOpt's solvers. Requires pypfopt installed."""
    return vbt.PortfolioOptimizer.from_pypfopt(
        wrapper=close.vbt.wrapper,
        prices=close,
        every="M",
        lookback_period="252D",
        target="max_sharpe",
        weight_bounds=(0, 0.4),       # max 40% per asset
    )


# -----------------------------------------------------------------------------
# 4. SIMULATION
# -----------------------------------------------------------------------------

def run_backtest(pfo: vbt.PortfolioOptimizer, close: pd.DataFrame, freq: str = "1D"):
    pf = pfo.simulate(
        close,
        init_cash=100_000,
        fees=0.001,
        slippage=0.0005,
        freq=freq,
    )
    return pf


# -----------------------------------------------------------------------------
# 5. ANALYSIS & VALIDATION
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


def validate(pfo: vbt.PortfolioOptimizer, pf: vbt.Portfolio):
    n_failures = pfo.allocations.isna().any(axis=1).sum()
    if n_failures > 0:
        print(f"WARNING: {n_failures} rebalance(s) produced NaN weights — optimizer failed on those dates.")

    n_orders = pf.orders.count()
    if isinstance(n_orders, pd.Series):
        n_orders = n_orders.sum()
    if n_orders == 0:
        raise RuntimeError(
            "Zero orders. Likely causes: (1) lookback_period too long for data range, "
            "(2) optimize_func returned NaN every rebalance."
        )

    sharpe = pf.sharpe_ratio()
    if pd.isna(sharpe) if not isinstance(sharpe, pd.Series) else sharpe.isna().all():
        raise RuntimeError("Sharpe is NaN. Check freq.")


# -----------------------------------------------------------------------------
# 6. MAIN
# -----------------------------------------------------------------------------

def main():
    SYMBOLS = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "GLD"]
    START = "2015-01-01"
    END = "2024-12-31"
    FREQ = "1D"

    close = load_data(SYMBOLS, START, END, FREQ)
    print(f"Loaded {close.shape[0]} bars × {close.shape[1]} symbols")

    pfo = build_pfo(close, freq=FREQ)
    pf = run_backtest(pfo, close, freq=FREQ)

    validate(pfo, pf)
    print("\n=== Summary ===")
    print(summarize(pf))
    print("\n=== Last 3 allocations ===")
    print(pfo.allocations.tail(3))

    # pf.save("results/allocation.pickle")
    # pfo.plot().show()
    # pf.plot().show()


if __name__ == "__main__":
    main()
