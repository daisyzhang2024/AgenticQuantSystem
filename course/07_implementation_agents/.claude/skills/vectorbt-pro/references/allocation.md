# Allocation & PortfolioOptimizer — Deep Reference

Read this when implementing portfolio optimization (mean-variance, risk parity, HRP, Black-Litterman, custom objective). VBT's `PortfolioOptimizer` (alias `vbt.PFO`) handles rebalance scheduling and produces a Portfolio.

## The two-step model

1. **Build a `PortfolioOptimizer`** — defines the rebalance schedule and the optimization logic
2. **Call `.simulate(close, ...)`** — runs the rebalance schedule, applies weights, returns a `Portfolio`

```python
pfo = vbt.PortfolioOptimizer.from_optimize_func(
    wrapper=close.vbt.wrapper,
    optimize_func=my_optimizer,
    every="M",
    lookback_period="252D",
    prices=close,
)
pf = pfo.simulate(close, freq="1D", fees=0.001)
print(pf.stats())
```

The intermediate `pfo` object exposes the chosen weights:

```python
pfo.allocations         # DataFrame of weights at each rebalance date
pfo.plot().show()       # stacked area chart of weights over time
```

## Rebalance scheduling

Both `every` and `on` control timing. Common patterns:

```python
every="M"                    # Monthly (any pandas offset alias)
every="W"                    # Weekly
every="Q"                    # Quarterly
every=pd.offsets.MonthEnd()  # Pandas offset object
```

Combined with `on`:

```python
every="M", on="day=1"        # First day of each month
every="W", on="dayofweek=0"  # Each Monday
```

For event-driven rebalancing (rebalance only when weights drift > threshold), pre-compute rebalance dates and use `from_allocations` instead.

## Pattern A: Precomputed allocations

When you've already computed weights externally:

```python
# weights_df: DataFrame indexed by rebalance dates, columns = assets, values = weights
weights_df = pd.DataFrame(
    [[0.4, 0.3, 0.3], [0.5, 0.3, 0.2], [0.6, 0.2, 0.2]],
    index=pd.to_datetime(["2023-01-01", "2023-04-01", "2023-07-01"]),
    columns=["SPY", "TLT", "GLD"],
)

pfo = vbt.PortfolioOptimizer.from_allocations(
    wrapper=close.vbt.wrapper,
    allocations=weights_df,
)
pf = pfo.simulate(close, freq="1D", fees=0.001)
```

Weights between rebalance dates are held constant (the position drifts with returns until the next rebalance).

## Pattern B: Custom optimize function

The function receives historical prices and returns a weight vector:

```python
def inverse_volatility(prices: pd.DataFrame) -> pd.Series:
    """Inverse-vol weighting on the lookback window."""
    rets = prices.pct_change().dropna()
    vol = rets.std()
    inv = 1.0 / vol
    return inv / inv.sum()

def risk_parity(prices: pd.DataFrame) -> pd.Series:
    """Equal risk contribution via inverse-vol approximation."""
    rets = prices.pct_change().dropna()
    cov = rets.cov()
    inv_vol = 1.0 / np.sqrt(np.diag(cov))
    return inv_vol / inv_vol.sum()

pfo = vbt.PortfolioOptimizer.from_optimize_func(
    wrapper=close.vbt.wrapper,
    optimize_func=inverse_volatility,
    every="M",
    lookback_period="252D",
    prices=close,
)
```

Function contract:
- Input: a `pd.DataFrame` of prices for the lookback window (columns = assets)
- Output: a `pd.Series` of weights (index = asset names) summing to 1.0 (or close to it)
- Must handle missing data — if an asset has too little history, return 0 weight or raise

If the optimizer can fail (e.g., singular covariance matrix), wrap with try/except and return an equal-weight fallback.

## Pattern C: PyPortfolioOpt integration

Requires `pypfopt` (`pip install PyPortfolioOpt`).

```python
pfo = vbt.PortfolioOptimizer.from_pypfopt(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    lookback_period="252D",
    target="max_sharpe",
)
pf = pfo.simulate(close, freq="1D", fees=0.001)
```

Common `target` values:
- `"max_sharpe"` — maximum Sharpe ratio
- `"min_volatility"` — minimum variance
- `"max_quadratic_utility"` — Markowitz utility
- `"efficient_risk"` — max return for given target volatility
- `"efficient_return"` — min volatility for given target return

Pass model parameters via PyPortfolioOpt's standard API:

```python
pfo = vbt.PortfolioOptimizer.from_pypfopt(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    target="max_sharpe",
    target_kwargs={"risk_free_rate": 0.04},
    weight_bounds=(0, 0.4),      # max 40% per asset
    expected_returns="mean_historical_return",
    cov_matrix="ledoit_wolf",    # shrinkage estimator
)
```

## Pattern D: Riskfolio-Lib integration

Requires `riskfolio-lib` (`pip install Riskfolio-Lib`).

```python
pfo = vbt.PortfolioOptimizer.from_riskfolio(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    lookback_period="252D",
    model="Classic",             # "Classic", "BL" (Black-Litterman), "FM" (Factor)
    rm="CVaR",                   # risk measure
    obj="Sharpe",                # "Sharpe", "MinRisk", "MaxRet", "Utility"
    rf=0.04 / 252,               # daily risk-free
    l=2,                         # risk aversion (for Utility)
)
```

Risk measures (`rm`):
- `"MV"` — variance
- `"MAD"` — mean absolute deviation
- `"MSV"` — semi-variance
- `"FLPM"` / `"SLPM"` — first/second lower partial moment
- `"CVaR"` / `"EVaR"` — conditional / entropic VaR
- `"WR"` — worst realization
- `"MDD"` — max drawdown
- `"ADD"` — average drawdown

For Hierarchical Risk Parity (HRP):

```python
pfo = vbt.PortfolioOptimizer.from_riskfolio(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    port_cls="HCPortfolio",
    model="HRP",
    rm="MV",
)
```

## Constraint specification

For constrained optimization (sector caps, long-only, etc.), use the optimizer-native constraint API and pass via `target_kwargs` or `constraints`:

```python
# PyPortfolioOpt: weight bounds and sector constraints
sector_mapper = {"SPY": "Equity", "TLT": "Bond", "GLD": "Commodity"}
sector_lower = {"Equity": 0.2, "Bond": 0.1}
sector_upper = {"Equity": 0.7, "Bond": 0.5}

pfo = vbt.PortfolioOptimizer.from_pypfopt(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    target="max_sharpe",
    weight_bounds=(0, 0.5),
    sector_mapper=sector_mapper,
    sector_lower=sector_lower,
    sector_upper=sector_upper,
)
```

## Inspecting allocations

```python
# Weights at each rebalance date
print(pfo.allocations)

# Time-series weights (forward-filled between rebalances)
print(pfo.filled_allocations)

# Plot weight evolution
pfo.plot().show()

# Effective leverage (sum of absolute weights)
gross_exposure = pfo.allocations.abs().sum(axis=1)
```

## Common allocation gotchas

1. **`lookback_period` is in calendar time, not bars.** `"252D"` = 252 calendar days, which on a daily index is roughly 175 trading days. Use `"1Y"` or compute trading days explicitly if precision matters.
2. **Optimizer failures silently fall through to NaN weights.** Check `pfo.allocations.isna().any(axis=1).sum()` — if non-zero, some rebalances failed.
3. **First rebalance needs enough history.** With `lookback_period="252D"`, the first rebalance can't happen until 252 days into the data. The portfolio sits in cash before then unless you set `init_cash` differently.
4. **Transaction costs aren't modeled inside the optimizer.** PyPortfolioOpt and Riskfolio assume frictionless rebalancing. The fees pass to `pfo.simulate()` apply on the actual trades VBT generates, but the optimizer doesn't penalize turnover. For turnover-aware optimization, use a custom `optimize_func` with a turnover penalty term.
5. **Cash is implicit.** If weights sum to less than 1.0, the remainder is held in cash. If you want a pure allocation that always sums to 1, normalize inside your optimize_func.
