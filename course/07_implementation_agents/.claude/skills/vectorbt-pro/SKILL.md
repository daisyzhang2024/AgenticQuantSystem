---
name: vectorbt-pro
description: Implement single-config backtests with vectorbt-pro (VBT). Use whenever the task involves writing or modifying vectorbt-pro code — running a backtest, building Portfolio.from_signals (entry/exit signals), Portfolio.from_orders (explicit order sizes), target-weight rebalancing portfolios, allocation/portfolio optimization with vbt.PortfolioOptimizer, computing indicators with vbt.IF or vbt.talib, or extracting performance metrics from a Portfolio object. Trigger on mentions of "vectorbt", "vectorbtpro", "vbt", "from_signals", "from_orders", "PortfolioOptimizer", or any handoff from a research agent that produced a strategy spec the implementation agent must turn into runnable VBT code. Do NOT use for plain pandas/numpy backtest loops, zipline, backtrader, or other backtest frameworks.
---

# vectorbt-pro Backtest Implementation

VBT is a vectorized backtesting library. This skill covers single-config implementations of the four backtest patterns: signal-based, order-based, target-weight rebalancing, and allocation/optimization. Parameter sweeps and walk-forward analysis are out of scope here — implement single configurations cleanly first.

A correct implementation needs three things in order: properly shaped price data, correctly aligned signals/orders/weights, and a Portfolio call with the right parameters. Most bugs come from violating one of those, not from VBT itself.

## Standard imports

```python
import numpy as np
import pandas as pd
import vectorbtpro as vbt
```

`from vectorbtpro import *` also works and pulls in `np`, `pd`, `vbt`, plus shortcuts. Prefer the explicit form in production code.

## The four patterns — pick the right one

| Pattern | Use when | Entry point |
|---|---|---|
| **Signal-based** | Rule triggers a position (crossover, threshold, breakout); fixed exits via stops or opposite signal | `Portfolio.from_signals` |
| **Order-based** | You compute exact order sizes per bar (DCA, custom sizing, event-driven) | `Portfolio.from_orders` |
| **Target weights** | You know the target portfolio weights at rebalance dates | `Portfolio.from_orders` with `size_type="targetpercent"` |
| **Allocation** | You want an optimizer to compute weights (mean-variance, risk parity, HRP) | `vbt.PortfolioOptimizer` |

Each section below has a runnable template under `scripts/`. Copy the right one rather than writing from scratch.

## Data requirements (all patterns)

Price data must be a `pd.Series` (single asset) or `pd.DataFrame` (multi-asset, one column per asset) with a `DatetimeIndex`. The index frequency drives annualization — Sharpe, CAGR, etc. are wrong without it.

```python
# Option A: pull via VBT data classes (returns vbt.Data, use .get())
data = vbt.YFData.pull(["SPY", "QQQ"], start="2015-01-01", end="2024-12-31")
close = data.get("Close")                    # DataFrame, columns = symbols
high, low, open_, vol = data.get(["High", "Low", "Open", "Volume"])

# Option B: bring your own pandas — must have DatetimeIndex, no NaNs in close
close = pd.read_parquet("prices.parquet")
```

Always confirm: `close.index.freq` is set OR pass `freq` to Portfolio. If your bars are irregular (crypto with gaps), pass `freq="1D"` or `freq="1h"` explicitly.

**Default execution timing is same-bar close**: a `True` at index `t` triggers a fill at `close[t]`. Signals derived from `close[t]` (like an MA crossover at bar `t`) are technically using same-bar info to execute at that close — a mild form of look-ahead unless your signals are derived from prior-bar information. To prevent this, shift signals forward one bar (`entries.shift(1).fillna(False)`) or pass `from_ago=1`. To fill at the next open, use `price=open.shift(-1)` or `from_ago=1` with `price=open`.

## Pattern 1: Portfolio.from_signals

Boolean entry/exit arrays drive the simulation. Built-in stops (SL, TP, TSL, time-based).

```python
fast_ma = vbt.MA.run(close, window=10).ma
slow_ma = vbt.MA.run(close, window=50).ma
entries = fast_ma.vbt.crossed_above(slow_ma)
exits   = fast_ma.vbt.crossed_below(slow_ma)

pf = vbt.Portfolio.from_signals(
    close=close,
    entries=entries,
    exits=exits,
    init_cash=100_000,
    fees=0.001,                  # 10 bps per side
    slippage=0.0005,             # 5 bps
    sl_stop=0.05,                # 5% stop loss
    tp_stop=0.10,                # 10% take profit
    direction="longonly",        # "longonly", "shortonly", or "both"
    freq="1D",
)
```

Key parameters that actually matter:

| Param | Meaning | Common values |
|---|---|---|
| `direction` | `"longonly"` (default), `"shortonly"`, `"both"` | `"longonly"` for equities, `"both"` for futures/pairs |
| `size` | Order size; `np.inf` = all available cash | `np.inf` (default), or absolute units |
| `size_type` | `"amount"` (default), `"value"`, `"percent"`, `"targetpercent"` | `"percent"` with `size=0.1` for 10% sizing |
| `price` | Fill price | `"close"` (default), `"open"`, or a Series |
| `fees` / `fixed_fees` | Proportional / per-trade flat | `0.001` / `1.0` |
| `slippage` | Proportional slippage | `0.0005` |
| `sl_stop` / `tp_stop` / `tsl_stop` | Stop loss / take profit / trailing | `0.05` = 5% |
| `delta_format` | How stop values are interpreted | `"percent"` (default), `"absolute"`, `"target"` |
| `accumulate` | Stack same-direction signals | `False` (default), `True` to add to position |
| `freq` | Bar frequency for annualization | `"1D"`, `"1h"`, `"5min"` |

For multi-tier stops, signal conflicts (entries and exits both True), and custom signal functions, see `references/from_signals.md`.

Template: `scripts/from_signals_template.py`.

## Pattern 2: Portfolio.from_orders

Specify order sizes directly per bar. Use when signals aren't natural — DCA, event-driven, custom sizing.

```python
# Example: $1000 dollar-cost average on the first trading day of each month
order_size = pd.DataFrame(0.0, index=close.index, columns=close.columns)
month_starts = close.resample("MS").first().index
month_starts = month_starts[month_starts.isin(close.index)]
order_size.loc[month_starts] = 1000.0 / len(close.columns)   # equal $ per asset

pf = vbt.Portfolio.from_orders(
    close=close,
    size=order_size,
    size_type="value",           # interpret size as dollar amount, not units
    price=close,
    fees=0.001,
    init_cash=0,                 # contributions provide all capital
    cash_deposits=order_size.sum(axis=1),   # add cash on rebalance days
    freq="1D",
)
```

Order size conventions:
- Positive size = buy, negative = sell, NaN = skip bar
- `size_type="amount"` — units (shares/contracts)
- `size_type="value"` — dollar amount
- `size_type="percent"` — fraction of available cash
- `size_type="targetpercent"` — target portfolio weight (rebalance — see Pattern 3)
- `size_type="targetvalue"` — target dollar position size

For order types (limit, etc.), call sequencing, and rebalance mechanics, see `references/from_orders.md`.

Template: `scripts/from_orders_template.py`.

## Pattern 3: Target weights (rebalancing)

A specialization of `from_orders` for portfolios where you decide weights at rebalance dates (monthly equal-weight, momentum-ranked, etc.). VBT computes the trades needed to reach those weights.

```python
# Example: equal-weight rebalanced monthly
n_assets = len(close.columns)
weights = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
month_starts = close.resample("MS").first().index
weights.loc[weights.index.intersection(month_starts)] = 1.0 / n_assets

pf = vbt.Portfolio.from_orders(
    close=close,
    size=weights,
    size_type="targetpercent",
    group_by=True,               # treat columns as one portfolio
    cash_sharing=True,           # share cash across columns
    call_seq="auto",             # sells before buys to free up cash
    fees=0.001,
    init_cash=100_000,
    freq="1D",
)
```

Critical settings for this pattern:
- `group_by=True, cash_sharing=True` — without these, each column is an independent portfolio
- `call_seq="auto"` — sells execute before buys on rebalance days, preventing cash shortfalls
- `size=NaN` on non-rebalance days — VBT holds the prior weights between rebalances
- `size=1.0/N` (not `100/N`) — `targetpercent` expects fractions, not percentages

For momentum / ranked / threshold-based weight construction, see `references/from_orders.md`.

Template: `scripts/target_weights_template.py`.

## Pattern 4: Allocation (PortfolioOptimizer)

When weights come from an optimizer (mean-variance, risk parity, HRP, custom). VBT's `PortfolioOptimizer` handles the rebalance schedule, runs your optimizer at each rebalance, and produces a Portfolio.

### From precomputed allocations

```python
# weights_df: DataFrame indexed by rebalance dates with target weights per asset
pfo = vbt.PortfolioOptimizer.from_allocations(
    wrapper=close.vbt.wrapper,
    allocations=weights_df,
)
pf = pfo.simulate(close, freq="1D", fees=0.001)
```

### From a custom optimize function

```python
def inverse_vol_weights(prices: pd.DataFrame) -> pd.Series:
    vol = prices.pct_change().std()
    inv = 1.0 / vol
    return inv / inv.sum()

pfo = vbt.PortfolioOptimizer.from_optimize_func(
    wrapper=close.vbt.wrapper,
    optimize_func=inverse_vol_weights,
    every="M",                   # rebalance monthly
    lookback_period="252D",      # 1 year of prices passed to optimize_func
    prices=close,
)
pf = pfo.simulate(close, freq="1D", fees=0.001)
```

### From PyPortfolioOpt (if installed)

```python
pfo = vbt.PortfolioOptimizer.from_pypfopt(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    lookback_period="252D",
    target="max_sharpe",         # or "min_volatility", "max_quadratic_utility", etc.
)
pf = pfo.simulate(close, freq="1D")
```

### From Riskfolio-Lib (if installed)

```python
pfo = vbt.PortfolioOptimizer.from_riskfolio(
    wrapper=close.vbt.wrapper,
    prices=close,
    every="M",
    model="Classic",
    rm="MV",                     # risk measure: MV, MAD, MSV, CVaR, etc.
    obj="Sharpe",
)
pf = pfo.simulate(close, freq="1D")
```

Common parameters:
- `every` — rebalance frequency: `"M"` (monthly), `"W"` (weekly), `"Q"` (quarterly), or any pandas offset
- `lookback_period` — window of price history passed to the optimizer
- `every` and `on` together — `every="M", on="day=1"` for first trading day of each month

For constraint specification, custom risk models, and out-of-sample evaluation, see `references/allocation.md`.

Template: `scripts/allocation_template.py`.

## Indicators

Three ways to compute indicators, in order of preference:

```python
# 1. Built-in VBT indicators
vbt.MA.run(close, window=20).ma
vbt.RSI.run(close, window=14).rsi
vbt.BBANDS.run(close, window=20, alpha=2)            # .upper, .middle, .lower
vbt.MACD.run(close, fast=12, slow=26, signal=9)      # .macd, .signal, .hist
vbt.ATR.run(high, low, close, window=14).atr

# 2. TA-Lib (if installed)
vbt.talib("RSI").run(close, timeperiod=14).real
vbt.talib("ADX").run(high, low, close, timeperiod=14).real

# 3. Custom via IndicatorFactory
ZScore = vbt.IF(
    class_name="ZScore",
    input_names=["close"],
    param_names=["window"],
    output_names=["zscore"],
).with_apply_func(
    lambda close, window: (close - close.rolling(window).mean()) / close.rolling(window).std()
)
zs = ZScore.run(close, window=20).zscore
```

Crossing helpers compose entries/exits cleanly:

```python
entries = fast.vbt.crossed_above(slow)
exits   = fast.vbt.crossed_below(slow)
```

Boolean arrays combine with `&` and `|`. For numba-jitted custom indicators and TA-Lib option lists, see `references/indicators.md`.

## Analysis — extracting results

```python
# Top-line summary (Series for single-column, DataFrame for multi)
print(pf.stats())

# Individual metrics
pf.total_return()
pf.annualized_return()
pf.sharpe_ratio()
pf.sortino_ratio()
pf.calmar_ratio()
pf.max_drawdown()
pf.trades.win_rate()
pf.trades.profit_factor()
pf.trades.expectancy()

# Time series
pf.value()                 # equity curve
pf.returns()               # bar-by-bar returns
pf.cumulative_returns()

# Records as DataFrames
pf.orders.records_readable
pf.trades.records_readable
pf.drawdowns.records_readable

# Plotting (Plotly figures)
pf.plot().show()           # combined: equity, drawdown, trades
pf.trades.plot().show()
pf.drawdowns.plot().show()
```

For benchmark-relative metrics (alpha, beta, info ratio), QuantStats integration, and custom metric registration, see `references/analysis.md`.

## Common gotchas — verify before delivering

1. **Index has a frequency.** Either `close.index.freq is not None`, or pass `freq="..."` to Portfolio. Without it, annualized metrics are NaN or wrong.
2. **Look-ahead by default.** VBT fills at the *same* bar's close by default. If your signals/weights are derived from `close[t]`, you're using info from bar t to trade at bar t's close. Shift forward one bar (`entries.shift(1).fillna(False)`) or pass `from_ago=1`.
3. **`init_cash` defaults to 100.** Pass `init_cash=100_000` or `np.inf` for realistic equity backtests.
4. **Stops are fractional, not bps.** `sl_stop=0.05` = 5%, not 5 bps.
5. **`freq` is for stats, not execution.** It only affects annualization. Execution timing comes from the index itself.
6. **Multi-asset without grouping ≠ portfolio.** Without `group_by=True, cash_sharing=True`, each column is its own independent portfolio. For a real multi-asset portfolio, group them.
7. **`size=np.inf` means "spend all available cash"** in long mode. For position sizing, use `size_type="percent"` with `size=0.1` (10% of equity), or `size_type="value"` with `size=10_000` (fixed dollar size).
8. **Rebalancing requires `call_seq="auto"`.** Without it, sells run after buys and you hit cash shortfalls on rebalance days.
9. **`targetpercent` expects fractions.** `size=0.25` = 25%, not `size=25`.
10. **`pf.stats()` on grouped portfolios** aggregates with mean. Pass `agg_func=None` for per-column stats.
11. **Reproducibility.** If your strategy uses any randomness, pass `seed=42` to `Portfolio.from_*`.

## Implementation checklist

Before running:

- [ ] Data has a `DatetimeIndex`, no NaNs in the close series being traded on
- [ ] Signals/orders/weights shapes match `close` shape exactly
- [ ] `freq` is set (in the index or passed explicitly)
- [ ] `init_cash`, `fees`, `slippage` are realistic, not the defaults if defaults are wrong
- [ ] If multi-asset and a single portfolio is intended: `group_by=True, cash_sharing=True`
- [ ] If using stops: `delta_format` (default `"percent"`) matches the spec
- [ ] If rebalancing: `call_seq="auto"` set

After running:

- [ ] Trade count is non-zero (`pf.trades.count() > 0`) — zero trades almost always means an alignment bug
- [ ] Sharpe/total return are finite, not NaN
- [ ] Equity curve doesn't end exactly at `init_cash` (would indicate no trades)

## Reference files

- `references/from_signals.md` — full stop config (ladders, time stops, conflict modes), order types, signal functions
- `references/from_orders.md` — order conventions, target weights deep dive, call sequencing, rebalance mechanics
- `references/allocation.md` — `PortfolioOptimizer` patterns, PyPortfolioOpt and Riskfolio-Lib integration
- `references/indicators.md` — IndicatorFactory deep dive, custom numba indicators, TA-Lib option lists
- `references/analysis.md` — full metrics catalog, trades/orders/drawdowns records, QuantStats integration

## Templates

- `scripts/from_signals_template.py` — signal-based scaffold (entry/exit + stops)
- `scripts/from_orders_template.py` — order-based scaffold (DCA / custom sizing)
- `scripts/target_weights_template.py` — rebalanced target-weight scaffold
- `scripts/allocation_template.py` — `PortfolioOptimizer` scaffold

Copy the template that matches the implementation plan rather than writing from scratch.
