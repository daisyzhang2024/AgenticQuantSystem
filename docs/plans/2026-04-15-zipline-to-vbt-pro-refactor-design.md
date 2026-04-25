# Refactor: Zipline Reloaded → VectorBT Pro

**Date**: 2026-04-15
**Goal**: Replace all Zipline Reloaded backtesting with VectorBT Pro across prompts, config, and documentation. The project should read as if VBT Pro was always the backtesting engine — no references to or memory of Zipline.

---

## Design Decisions

| Decision | Choice |
|----------|--------|
| Data source | `vbt.YFData` by default; `vbt.PolygonData` when explicitly specified |
| Execution environment | `uv` with `pyproject.toml` — no conda |
| IB translation approach | Strategy-logic extraction (not API-to-API mapping) |
| Prompt structure | Keep identical formatting, section layout, and line count |

---

## Files in Scope

### Heavy Rewrites

#### 1. `prompts/backtest_planner.txt` (~65 lines)
- **Identity**: "VBT Pro backtest planning specialist"
- **WebFetch**: `https://vectorbt.pro/pvt_16ebf9ef/`
- **Technical defaults**:
  - Benchmark: `vbt.YFData.pull("SPY")` with `Portfolio.from_holding()`
  - Fees: `fees=0.001` in Portfolio.from_signals/from_orders
  - Slippage: `slippage=0.001`
  - Data: `vbt.YFData.pull(symbols, start="1992-01-01", end="2024-12-31")`
  - Universe: Filter by dollar volume (price x volume) top 2% + price > $15 using pandas
  - Factor ranking: `pd.Series.rank()`
- **Execution model**: All logic vectorized on full arrays. Periodic rebalancing via `every_nth` or date-based signal filtering
- **Anti-patterns**: No event-driven patterns (initialize/handle_data). VBT Pro is array-based — no loops over bars

#### 2. `prompts/backtest_developer.txt` (~124 lines)
- **Identity**: "VBT Pro implementation specialist"
- **WebFetch**: `https://vectorbt.pro/pvt_16ebf9ef/`
- **Anti-patterns**: No event-driven code, no `for bar in data` loops. All computation vectorized
- **Universe filtering**: pandas-based — pull broad list, compute avg dollar volume, filter, then pull full data
- **Mandatory template**:
```python
from vectorbtpro import *
import pandas as pd
import numpy as np

# --- Data ---
symbols = [...]
data = vbt.YFData.pull(symbols, start="1992-01-01", end="2024-12-31")
close = data.get("Close")

# --- Signals ---
entries = ...  # Boolean array
exits = ...    # Boolean array

# --- Portfolio ---
pf = vbt.Portfolio.from_signals(
    close=close,
    entries=entries,
    exits=exits,
    init_cash=1_000_000,
    fees=0.001,
    slippage=0.001,
)

# --- Results ---
cagr = pf.annualized_return()
sharpe = pf.sharpe_ratio()
max_dd = pf.max_drawdown()
annual_vol = pf.annualized_volatility()
total_return = pf.total_return()

print("=" * 60)
print("BACKTEST RESULTS")
print("=" * 60)
print(f"CAGR:            {cagr:.2%}")
print(f"Sharpe Ratio:    {sharpe:.2f}")
print(f"Max Drawdown:    {max_dd:.2%}")
print(f"Annual Vol:      {annual_vol:.2%}")
print(f"Total Return:    {total_return:.2%}")
print("=" * 60)
```
- **Note**: `from_orders` variant for allocation-based rebalancing strategies

#### 3. `prompts/backtest_tester.txt` (~119 lines)
- **Identity**: "VBT Pro testing specialist"
- **Execution commands**:
```bash
uv run autoflake --in-place --remove-all-unused-imports {file}
uv run isort {file}
uv run black {file}
uv run python {file}
```
- **Output parsing**: Unchanged — same BACKTEST RESULTS block format
- **Validation thresholds**: Unchanged — CAGR ±50%, Sharpe ±0.5, Max Drawdown ±20%, same sign check
- **Common issues** (replaces Zipline-specific errors):
  - Look-Ahead Bias (universal)
  - Incorrect Warmup — indicator NaN rows not dropped before signal generation
  - Shape Mismatch — entries/exits/close must have identical index and columns
  - Size Type Confusion — `"percent"` (of cash) vs `"targetpercent"` (of portfolio)
  - init_cash as list — multi-asset needs `cash_sharing=True` and `group_by=True`
  - Data Pull Failures — YFData symbols not found, date range issues
  - Opposite Return Sign — check entry/exit logic reversal

#### 4. `prompts/implementation_planner.txt` (~52 lines)
- **Identity**: "Translating validated backtests into live trading strategy plans"
- **Approach**: Strategy-logic extraction, not API mapping
  1. Read validated VBT Pro backtest
  2. Identify entry rules (conditions producing `entries = True`)
  3. Identify exit rules (conditions producing `exits = True`)
  4. Identify position sizing (percent, fixed, risk-based)
  5. Identify rebalancing frequency
  6. Identify universe (symbols, filtering)
  7. Map each to scheduled IB_insync actions
- **Translation table**:

| Strategy Logic | IB_insync Implementation |
|---|---|
| Entry signal triggers | `ib.placeOrder()` with `MarketOrder` or `LimitOrder` |
| Exit signal triggers | `ib.placeOrder()` to close position |
| Position sizing (% of portfolio) | `ib.accountSummary()` NetLiquidation → calculate shares |
| Current positions check | `ib.positions()` |
| Historical data for indicators | `ib.reqHistoricalData()` |
| Real-time price | `ib.reqMktData()` + `ticker.last` |
| Periodic rebalancing | APScheduler / cron job |
| Stop-loss/take-profit | `ib.placeOrder()` with `StopOrder` / `LimitOrder` |

- **Ports**: Paper 7497 (default), Live 7496 (`--live` flag)

### Moderate Rewrites

#### 5. `prompts/lead_agent.txt` (~141 lines)
- Line 26: "Write VBT Pro backtest code"
- Line 107: "VBT Pro Backtest →" (file paths unchanged)
- Everything else stays identical

#### 6. `prompts/code_researcher.txt` (~52 lines)
- "Find implementations using VectorBT Pro, pandas, numpy"
- "Quantopian archives - Legacy vectorized implementations"
- "VBT Pro-specific patterns"
- "Highlight VBT Pro-compatible patterns"

#### 7. `prompts/strategy_implementer.txt` (~61 lines)
- "validated backtest" (no framework name needed)

#### 8. `CLAUDE.md` (~195 lines)
- Technical details: YFData (default), Polygon (when specified)
- Environment: uv (no conda)
- Config: VBT Pro fees, slippage, init_cash
- Dependencies updated

#### 9. `README.md` (~190 lines)
- Pipeline: "VBT Pro backtest"
- Technical config: VBT Pro settings
- Installation: uv/vectorbtpro
- Running: `uv run python`

### Config Change

#### 10. `pyproject.toml` (~46 lines)
- Backtest deps: `vectorbtpro` (replaces zipline-reloaded, pyfolio-reloaded)
- Keep pandas, numpy, matplotlib

### No Changes

- `prompts/academic_researcher.txt`
- `prompts/web_researcher.txt`
- `prompts/research_synthesizer.txt`
- `research_agent/agent.py`
- `research_agent/utils/*`

---

## Constraints

- No references to Zipline Reloaded anywhere in the final output
- Prompt structure, formatting, section layout, and approximate line counts preserved
- Same BACKTEST RESULTS stdout format so tester parsing is unchanged
- Same validation thresholds
- Same file output paths and naming conventions
- IB translation is strategy-logic focused, not API-to-API
