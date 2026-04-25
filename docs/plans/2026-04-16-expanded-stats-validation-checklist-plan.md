# Expanded Statistics & Validation Checklist Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the 5-metric BACKTEST RESULTS block with 22 metrics across 5 categories, and add a rigorous 7-point validation checklist distributed across the planner, developer, and tester prompts.

**Architecture:** Pure text edits to 6 files — 3 prompt files, 1 lead agent prompt, 2 documentation files. No code to test. All changes are additive XML sections or replacement of existing sections. The 22-metric output format and 7-check validation checklist must be consistent across all files.

**Tech Stack:** Plain text prompt files, Markdown documentation.

**Design doc:** `docs/plans/2026-04-16-expanded-stats-validation-checklist-design.md`

---

### Task 1: Add validation plan section to backtest_planner.txt

**Files:**
- Modify: `research_agent/prompts/backtest_planner.txt`

**Step 1: Add 8th plan section**

In `<plan_sections>`, add item 8 after item 7:

Replace:
```
7. **Validation Checklist** - What developer must verify
</plan_sections>
```

With:
```
7. **Validation Checklist** - What developer must verify
8. **Validation Plan** - How each of the 7 bias/correctness checks will be addressed
</plan_sections>
```

**Step 2: Add validation_plan section**

Add this new section immediately after the closing `</plan_sections>` tag:

```xml
<validation_plan>
**MANDATORY: Every backtest plan MUST include a "Validation Plan" section specifying how each check is addressed.**

The plan must state the approach for ALL 7 checks:

1. **Lookahead Bias** - Identify every signal/weight derivation and state where `.shift()` is needed. Specify which values are computed on bar T and used for decisions on bar T (requires shift) vs computed on bar T-1 and used on bar T (no shift needed).

2. **Survivorship Bias** - Specify universe selection approach:
   - Fixed universe (e.g., current S&P 500 members): Document the limitation explicitly
   - Dynamic universe: Specify as-of-date filtering methodology
   - Single asset/ETF: Not applicable — state why

3. **Transaction Costs** - Confirm `fees` and `slippage` values. Default minimums: `fees=0.001`, `slippage=0.001`. State if higher values are appropriate (e.g., small-cap, illiquid assets).

4. **Date Alignment** - Specify how data from different sources or frequencies is aligned. If all data comes from a single `vbt.YFData.pull()` call, state that alignment is automatic. If multiple pulls or frequencies, specify reindexing approach.

5. **NaN Handling** - Specify the warmup period for each indicator and the NaN strategy:
   - Drop NaN rows before signal generation
   - Fill with specific values (e.g., `fillna(False)` for boolean signals)
   - State the expected number of warmup rows

6. **Index Alignment** - Confirm that entries/exits/weights and close share identical index and columns. State whether signals are derived directly from the close DataFrame (automatic alignment) or constructed separately (requires explicit alignment).

7. **Dividends/Splits** - Specify price type:
   - `vbt.YFData`: Uses adjusted close by default — state this
   - `vbt.PolygonData`: Specify if adjusted or raw
   - Other sources: Specify adjustment approach
</validation_plan>
```

**Step 3: Verify**

Read the file and confirm:
- `<plan_sections>` has 8 items
- `<validation_plan>` appears after `</plan_sections>`
- No duplicate or orphaned tags

---

### Task 2: Expand results template and add validation guards to backtest_developer.txt

**Files:**
- Modify: `research_agent/prompts/backtest_developer.txt`

**Step 1: Replace the results template**

Replace the entire `<results_template>` section (lines 77-103) with:

```xml
<results_template>
**MANDATORY: Every backtest MUST end with this exact code block.**

The benchmark section goes right before results. Add after the Portfolio section:

```python
# --- Benchmark ---
benchmark_data = vbt.YFData.pull("SPY", start="1992-01-01", end="2024-12-31")
benchmark_close = benchmark_data.get("Close")
pf_benchmark = vbt.Portfolio.from_holding(benchmark_close, init_cash=1_000_000)
```

Then the results block:

```python
# --- Results ---
cagr = pf.annualized_return()
total_return = pf.total_return()
benchmark_return = pf_benchmark.total_return()
end_value = pf.end_value()
sharpe = pf.sharpe_ratio()
sortino = pf.sortino_ratio()
calmar = pf.calmar_ratio()
omega = pf.omega_ratio()
annual_vol = pf.annualized_volatility()
max_dd = pf.max_drawdown()
max_dd_dur = pf.max_drawdown_duration()
returns = pf.returns()
var_95 = returns.vbt.returns.value_at_risk()
cvar_95 = returns.vbt.returns.conditional_var()
total_trades = pf.total_trades()
win_rate = pf.trades.win_rate()
best_trade = pf.trades.returns.max()
worst_trade = pf.trades.returns.min()
avg_win = pf.trades.winning.returns.mean()
avg_loss = pf.trades.losing.returns.mean()
profit_factor = pf.trades.profit_factor()
expectancy = pf.trades.expectancy()
max_exposure = pf.gross_exposure().max()
total_fees = pf.total_fees_paid()

print("\n" + "=" * 60)
print("BACKTEST RESULTS")
print("=" * 60)
print("\nPERFORMANCE")
print(f"  CAGR:                  {cagr:.2%}")
print(f"  Total Return:          {total_return:.2%}")
print(f"  Benchmark Return:      {benchmark_return:.2%}")
print(f"  End Value:             ${end_value:,.2f}")
print("\nRISK-ADJUSTED RETURNS")
print(f"  Sharpe Ratio:          {sharpe:.2f}")
print(f"  Sortino Ratio:         {sortino:.2f}")
print(f"  Calmar Ratio:          {calmar:.2f}")
print(f"  Omega Ratio:           {omega:.2f}")
print("\nRISK")
print(f"  Annual Volatility:     {annual_vol:.2%}")
print(f"  Max Drawdown:          {max_dd:.2%}")
print(f"  Max DD Duration:       {max_dd_dur}")
print(f"  Value at Risk (95%):   {var_95:.2%}")
print(f"  CVaR (95%):            {cvar_95:.2%}")
print("\nTRADE STATISTICS")
print(f"  Total Trades:          {total_trades}")
print(f"  Win Rate:              {win_rate:.2%}")
print(f"  Best Trade:            {best_trade:.2%}")
print(f"  Worst Trade:           {worst_trade:.2%}")
print(f"  Avg Winning Trade:     {avg_win:.2%}")
print(f"  Avg Losing Trade:      {avg_loss:.2%}")
print(f"  Profit Factor:         {profit_factor:.2f}")
print(f"  Expectancy:            ${expectancy:,.2f}")
print("\nEXPOSURE")
print(f"  Max Gross Exposure:    {max_exposure:.2%}")
print(f"  Total Fees Paid:       ${total_fees:,.2f}")
print("=" * 60)
```

**DO NOT:**
- Add any code after the results printout
- Modify the output format or metric order
- Add visualization or plotting after results
- Omit the benchmark section
</results_template>
```

**Step 2: Update from_signals_template to include benchmark**

In `<from_signals_template>`, add benchmark comment before the results line. Replace:

```
# --- Portfolio ---
pf = vbt.Portfolio.from_signals(
    close=close,
    entries=entries,
    exits=exits,
    init_cash=1_000_000,
    fees=0.001,
    slippage=0.001,
)

# --- Results --- (mandatory template above)
```

With:

```
# --- Portfolio ---
pf = vbt.Portfolio.from_signals(
    close=close,
    entries=entries,
    exits=exits,
    init_cash=1_000_000,
    fees=0.001,
    slippage=0.001,
)

# --- Benchmark --- (mandatory template above)
# --- Results --- (mandatory template above)
```

**Step 3: Update from_orders_template to include benchmark**

In `<from_orders_template>`, same change. Replace:

```
# --- Results --- (mandatory template above)
```

With:

```
# --- Benchmark --- (mandatory template above)
# --- Results --- (mandatory template above)
```

**Step 4: Expand quality checklist**

Replace the `<quality_checklist>` section with:

```xml
<quality_checklist>
Before saving:
- [ ] All imports at top, properly grouped
- [ ] `from vectorbtpro import *` is first import
- [ ] Benchmark, fees, slippage configured in Portfolio constructor
- [ ] Ends with exact results template (benchmark + 22-metric output)
- [ ] Standardized BACKTEST RESULTS output format with all 5 categories
- [ ] No code after results printout
- [ ] All parameters match plan exactly
- [ ] All computation is vectorized (no bar-by-bar loops)
- [ ] **Lookahead**: All signals/weights use `.shift(1)` or equivalent — no current-bar values in decisions
- [ ] **Survivorship**: Universe selection does not use end-of-period knowledge
- [ ] **Transaction costs**: `fees` and `slippage` both present and non-zero in Portfolio constructor
- [ ] **Date alignment**: All DataFrames share same index before signal generation
- [ ] **NaN handling**: Indicator warmup NaNs handled before signal generation
- [ ] **Index alignment**: Signals and close have matching shape, index, and columns
- [ ] **Dividends/splits**: Using adjusted close (YFData default) or explicit adjustment
</quality_checklist>
```

**Step 5: Add validation guards section**

Add this new section immediately after `</quality_checklist>`:

```xml
<validation_guards>
**MANDATORY: Implement these guards in every backtest. Any violation = auto-FAIL in testing.**

1. **Lookahead Bias** - Every signal or weight that uses a value computed on bar T must apply `.shift(1)` before using it for bar T decisions. Indicators computed with `.rolling()` or `.pct_change()` already use only past data for their window, but the RESULT is available on bar T — if you act on it on bar T, that is lookahead. Apply `.shift(1)` to the signal or factor, not to raw prices.

2. **Survivorship Bias** - If the universe is a fixed list (e.g., current FAANG stocks), add a code comment: `# NOTE: Fixed universe — survivorship bias present`. If the plan specifies dynamic universe selection, implement it using only data available at each historical point.

3. **Transaction Costs** - Both `fees` and `slippage` MUST be present and non-zero in the Portfolio constructor. Minimum values: `fees=0.001`, `slippage=0.001`. Never set to 0 or omit.

4. **Date Alignment** - If using multiple data sources or frequencies, explicitly align with `.reindex()` or ensure all arrays share the same DatetimeIndex. If all data comes from a single `vbt.YFData.pull()`, alignment is automatic.

5. **NaN Handling** - After computing indicators, handle warmup NaNs BEFORE generating signals:
   - For boolean signals: `entries = entries.fillna(False)`
   - For weight arrays: `weights = weights.dropna()` or `weights = weights.fillna(0)`
   - NEVER pass NaN-containing arrays directly to Portfolio constructors

6. **Index Alignment** - All signal arrays (entries, exits, weights) MUST have the same index and columns as the close DataFrame. Derive signals from the close DataFrame or its transformations to guarantee alignment.

7. **Dividends/Splits** - Use `data.get("Close")` from `vbt.YFData` which returns split/dividend-adjusted prices by default. Do NOT manually adjust prices. If using a data source that returns raw prices, apply adjustment explicitly.
</validation_guards>
```

**Step 6: Verify**

Read the file and confirm:
- `<results_template>` has 22 metrics with benchmark section
- `<from_signals_template>` has benchmark comment
- `<from_orders_template>` has benchmark comment
- `<quality_checklist>` has 15 items (8 original + 7 validation)
- `<validation_guards>` appears after `</quality_checklist>`
- No duplicate or orphaned tags

---

### Task 3: Expand output parsing and add validation checklist to backtest_tester.txt

**Files:**
- Modify: `research_agent/prompts/backtest_tester.txt`

**Step 1: Replace output_parsing section**

Replace the entire `<output_parsing>` section (lines 58-87) with:

```xml
<output_parsing>
**Parse metrics from standardized output:**

The backtest prints results in this format:
```
============================================================
BACKTEST RESULTS
============================================================

PERFORMANCE
  CAGR:                  X.XX%
  Total Return:          X.XX%
  Benchmark Return:      X.XX%
  End Value:             $X,XXX,XXX.XX

RISK-ADJUSTED RETURNS
  Sharpe Ratio:          X.XX
  Sortino Ratio:         X.XX
  Calmar Ratio:          X.XX
  Omega Ratio:           X.XX

RISK
  Annual Volatility:     X.XX%
  Max Drawdown:          -X.XX%
  Max DD Duration:       X days
  Value at Risk (95%):   -X.XX%
  CVaR (95%):            -X.XX%

TRADE STATISTICS
  Total Trades:          X
  Win Rate:              X.XX%
  Best Trade:            X.XX%
  Worst Trade:           -X.XX%
  Avg Winning Trade:     X.XX%
  Avg Losing Trade:      -X.XX%
  Profit Factor:         X.XX
  Expectancy:            $X,XXX.XX

EXPOSURE
  Max Gross Exposure:    X.XX%
  Total Fees Paid:       $X,XXX.XX

============================================================
```

Extract ALL 22 values from stdout. Key metrics for benchmark comparison:
- CAGR → Compare to benchmark CAGR (±50% threshold)
- Sharpe Ratio → Compare to benchmark Sharpe (±0.5 threshold)
- Max Drawdown → Compare to benchmark Max DD (±20% threshold)
- Return Direction → CAGR and Benchmark Return must have same sign

**PASS criteria:**
- All benchmark-compared metrics within acceptable thresholds
- Return direction matches benchmark
- Validation checklist all PASS (see `<validation_checklist>`)
- Script runs without errors

**FAIL criteria:**
- Any benchmark metric outside acceptable range
- Opposite return sign from benchmark
- ANY validation checklist item FAIL
- Script errors or exceptions
</output_parsing>
```

**Step 2: Replace validation_questions with validation_checklist**

Replace the entire `<validation_questions>` section (lines 101-109) with:

```xml
<validation_checklist>
**MANDATORY: Read the implementation code and verify ALL 7 checks. Any single FAIL = overall FAIL.**

For each check, read the code, identify the relevant lines, and determine PASS or FAIL with specific evidence.

1. **Lookahead Bias** [AUTO-FAIL]
   - READ: Every signal/weight derivation
   - PASS IF: `.shift(1)` or equivalent lag applied to signals/factors before use in trading decisions. Rolling indicators that only use past data in their window are OK, but the resulting value on bar T must be shifted if used for bar T decisions.
   - FAIL IF: Any signal or weight uses a value computed on bar T for a decision on bar T without shifting

2. **Survivorship Bias** [AUTO-FAIL]
   - READ: Universe/symbol selection
   - PASS IF: Dynamic as-of-date selection, OR fixed universe with explicit comment documenting the limitation, OR single asset/ETF (not applicable)
   - FAIL IF: Universe selected using end-of-period knowledge with no acknowledgment

3. **Transaction Costs** [AUTO-FAIL]
   - READ: Portfolio constructor call
   - PASS IF: Both `fees` and `slippage` present with non-zero values
   - FAIL IF: Either `fees` or `slippage` missing, set to 0, or omitted

4. **Date Alignment** [AUTO-FAIL]
   - READ: Data loading and signal generation
   - PASS IF: All data from single `vbt.YFData.pull()` call (automatic alignment), OR explicit `.reindex()` / `.align()` for multi-source data
   - FAIL IF: Multiple data sources without explicit alignment

5. **NaN Handling** [AUTO-FAIL]
   - READ: Indicator computation → signal generation pipeline
   - PASS IF: Explicit NaN handling (`.dropna()`, `.fillna()`, boolean masking) between indicator output and signal/weight arrays
   - FAIL IF: Raw indicator output with NaN warmup period fed directly to Portfolio constructor

6. **Index Alignment** [AUTO-FAIL]
   - READ: Signal/weight array construction
   - PASS IF: Signals derived from close DataFrame transformations (automatic alignment), OR explicit index/column matching
   - FAIL IF: Signal arrays constructed with independent index that may not match close

7. **Dividends/Splits** [AUTO-FAIL]
   - READ: Data loading and price usage
   - PASS IF: Using `data.get("Close")` from YFData (adjusted by default), OR explicit adjustment applied
   - FAIL IF: Manual price manipulation that could break adjustment, OR using raw unadjusted prices without explicit handling
</validation_checklist>
```

**Step 3: Update report_sections**

Replace the `<report_sections>` section (lines 111-117) with:

```xml
<report_sections>
1. **Execution Summary** - File, status, iterations, benchmark source
2. **Benchmark Comparison** - Implementation vs benchmark for CAGR, Sharpe, Max DD
3. **Full Performance Metrics** - All 22 metrics from stdout organized by category
4. **Validation Checklist** - Table with all 7 checks:
   ```
   | Check | Status | Evidence |
   |-------|--------|----------|
   | Lookahead bias | PASS/FAIL | [specific code reference] |
   | Survivorship bias | PASS/FAIL | [specific code reference] |
   | Transaction costs | PASS/FAIL | [specific code reference] |
   | Date alignment | PASS/FAIL | [specific code reference] |
   | NaN handling | PASS/FAIL | [specific code reference] |
   | Index alignment | PASS/FAIL | [specific code reference] |
   | Dividends/splits | PASS/FAIL | [specific code reference] |
   ```
5. **Issues Found and Fixed** - Description and fix applied per iteration
6. **Final Status** - PASS or FAIL with reasoning. PASS requires: all benchmark metrics in range AND all 7 validation checks PASS.
</report_sections>
```

**Step 4: Update workflow to include validation**

In the `<workflow>` section, replace step 4:

Replace:
```
4. **VALIDATE**: Parse BACKTEST RESULTS from stdout, compare to benchmark thresholds
```

With:
```
4. **VALIDATE**: Parse all 22 metrics from BACKTEST RESULTS stdout, compare key metrics to benchmark thresholds, AND read implementation code to run validation checklist (7 checks)
```

**Step 5: Verify**

Read the file and confirm:
- `<output_parsing>` shows 22-metric format
- `<validation_checklist>` has 7 checks, all AUTO-FAIL
- `<report_sections>` has 6 sections including Validation Checklist table
- `<workflow>` step 4 mentions both metric validation and checklist
- No `<validation_questions>` section remains

---

### Task 4: Expand completion summary in lead_agent.txt

**Files:**
- Modify: `research_agent/prompts/lead_agent.txt`

**Step 1: Replace the BACKTEST RESULTS table in completion_summary**

In `<completion_summary>`, replace the BACKTEST RESULTS table:

Replace:
```
BACKTEST RESULTS:
┌──────────────────┬─────────────┐
│ Metric           │ Value       │
├──────────────────┼─────────────┤
│ CAGR             │ {cagr}      │
│ Sharpe Ratio     │ {sharpe}    │
│ Max Drawdown     │ {max_dd}    │
│ Total Return     │ {total_ret} │
└──────────────────┴─────────────┘
```

With:
```
BACKTEST RESULTS:
┌──────────────────────────┬─────────────────┐
│ Metric                   │ Value           │
├──────────────────────────┼─────────────────┤
│ PERFORMANCE              │                 │
│   CAGR                   │ {cagr}          │
│   Total Return           │ {total_ret}     │
│   Benchmark Return       │ {bench_ret}     │
│   End Value              │ {end_val}       │
├──────────────────────────┼─────────────────┤
│ RISK-ADJUSTED RETURNS    │                 │
│   Sharpe Ratio           │ {sharpe}        │
│   Sortino Ratio          │ {sortino}       │
│   Calmar Ratio           │ {calmar}        │
│   Omega Ratio            │ {omega}         │
├──────────────────────────┼─────────────────┤
│ RISK                     │                 │
│   Annual Volatility      │ {annual_vol}    │
│   Max Drawdown           │ {max_dd}        │
│   Max DD Duration        │ {max_dd_dur}    │
│   Value at Risk (95%)    │ {var_95}        │
│   CVaR (95%)             │ {cvar_95}       │
├──────────────────────────┼─────────────────┤
│ TRADE STATISTICS         │                 │
│   Total Trades           │ {trades}        │
│   Win Rate               │ {win_rate}      │
│   Best Trade             │ {best}          │
│   Worst Trade            │ {worst}         │
│   Avg Winning Trade      │ {avg_win}       │
│   Avg Losing Trade       │ {avg_loss}      │
│   Profit Factor          │ {pf_ratio}      │
│   Expectancy             │ {expectancy}    │
├──────────────────────────┼─────────────────┤
│ EXPOSURE                 │                 │
│   Max Gross Exposure     │ {exposure}      │
│   Total Fees Paid        │ {fees}          │
├──────────────────────────┼─────────────────┤
│ VALIDATION               │ {valid_status}  │
└──────────────────────────┴─────────────────┘
```

**Step 2: Verify**

Read the file and confirm:
- The completion summary has 22 metric rows plus category headers plus validation status
- The CREATED FILES table is unchanged
- The RUN LIVE STRATEGY section is unchanged

---

### Task 5: Update CLAUDE.md documentation

**Files:**
- Modify: `CLAUDE.md`

**Step 1: Replace Backtest Output Format section**

Replace the entire "Backtest Output Format" section (lines 93-106):

Replace:
```
## Backtest Output Format

All backtests use a standardized output format:
```
============================================================
BACKTEST RESULTS
============================================================
CAGR:            X.XX%
Sharpe Ratio:    X.XX
Max Drawdown:    -X.XX%
Annual Vol:      X.XX%
Total Return:    X.XX%
============================================================
```
```

With:
```
## Backtest Output Format

All backtests use a standardized 22-metric output format across 5 categories:
```
============================================================
BACKTEST RESULTS
============================================================

PERFORMANCE
  CAGR:                  X.XX%
  Total Return:          X.XX%
  Benchmark Return:      X.XX%
  End Value:             $X,XXX,XXX.XX

RISK-ADJUSTED RETURNS
  Sharpe Ratio:          X.XX
  Sortino Ratio:         X.XX
  Calmar Ratio:          X.XX
  Omega Ratio:           X.XX

RISK
  Annual Volatility:     X.XX%
  Max Drawdown:          -X.XX%
  Max DD Duration:       X days
  Value at Risk (95%):   -X.XX%
  CVaR (95%):            -X.XX%

TRADE STATISTICS
  Total Trades:          X
  Win Rate:              X.XX%
  Best Trade:            X.XX%
  Worst Trade:           -X.XX%
  Avg Winning Trade:     X.XX%
  Avg Losing Trade:      -X.XX%
  Profit Factor:         X.XX
  Expectancy:            $X,XXX.XX

EXPOSURE
  Max Gross Exposure:    X.XX%
  Total Fees Paid:       $X,XXX.XX

============================================================
```

## Backtest Validation

Backtests must pass TWO gates before proceeding to IB implementation:

### Gate 1: Benchmark Metric Validation
| Metric | Acceptable Range | Debug Trigger |
|--------|------------------|---------------|
| Annual Return | ±50% of benchmark | >50% deviation |
| Sharpe Ratio | ±0.5 of benchmark | >0.5 deviation |
| Max Drawdown | ±20% of benchmark | >20% worse |
| Return Direction | Same sign | Opposite sign |

### Gate 2: Correctness Validation Checklist
| Check | What It Catches |
|-------|----------------|
| Lookahead bias | Signals using future data |
| Survivorship bias | Universe selected with hindsight |
| Transaction costs | Missing fees/slippage |
| Date alignment | Mismatched data frequencies |
| NaN handling | Unhandled indicator warmup |
| Index alignment | Shape mismatches in signals/prices |
| Dividends/splits | Unadjusted price errors |

Any single failure in either gate = FAIL. Max 5 debug iterations.
```

**Step 2: Update Pipeline Completion Summary description**

Replace:
```
## Pipeline Completion Summary

After full pipeline completes, a formatted summary is printed with:
- Table of all created files (9 files)
- Backtest results (CAGR, Sharpe, Max DD, Total Return)
- Commands to run the IB strategy (paper and live)
```

With:
```
## Pipeline Completion Summary

After full pipeline completes, a formatted summary is printed with:
- Table of all created files (9 files)
- Full backtest results (22 metrics across 5 categories + validation status)
- Commands to run the IB strategy (paper and live)
```

**Step 3: Remove the old standalone Benchmark Validation Thresholds section**

The old section at lines 80-87 is now incorporated into the new "Backtest Validation" section above. Remove:
```
### Benchmark Validation Thresholds
| Metric | Acceptable Range | Debug Trigger |
|--------|------------------|---------------|
| Annual Return | ±50% of benchmark | >50% deviation |
| Sharpe Ratio | ±0.5 of benchmark | >0.5 deviation |
| Max Drawdown | ±20% of benchmark | >20% worse |
| Return Direction | Same sign | Opposite sign |
```

**Step 4: Verify**

Read the file and confirm:
- Backtest Output Format shows 22-metric format
- New "Backtest Validation" section has both gates
- Old "Benchmark Validation Thresholds" section is removed (no duplication)
- Pipeline Completion Summary mentions 22 metrics

---

### Task 6: Update README.md documentation

**Files:**
- Modify: `README.md`

**Step 1: Replace Backtest Output Format section**

Replace the Backtest Output Format section (lines 159-169):

Replace:
```
### Backtest Output Format
```
============================================================
BACKTEST RESULTS
============================================================
CAGR:            X.XX%
Sharpe Ratio:    X.XX
Max Drawdown:    -X.XX%
Annual Vol:      X.XX%
Total Return:    X.XX%
============================================================
```
```

With:
```
### Backtest Output Format
```
============================================================
BACKTEST RESULTS
============================================================

PERFORMANCE
  CAGR:                  X.XX%
  Total Return:          X.XX%
  Benchmark Return:      X.XX%
  End Value:             $X,XXX,XXX.XX

RISK-ADJUSTED RETURNS
  Sharpe Ratio:          X.XX
  Sortino Ratio:         X.XX
  Calmar Ratio:          X.XX
  Omega Ratio:           X.XX

RISK
  Annual Volatility:     X.XX%
  Max Drawdown:          -X.XX%
  Max DD Duration:       X days
  Value at Risk (95%):   -X.XX%
  CVaR (95%):            -X.XX%

TRADE STATISTICS
  Total Trades:          X
  Win Rate:              X.XX%
  Best Trade:            X.XX%
  Worst Trade:           -X.XX%
  Avg Winning Trade:     X.XX%
  Avg Losing Trade:      -X.XX%
  Profit Factor:         X.XX
  Expectancy:            $X,XXX.XX

EXPOSURE
  Max Gross Exposure:    X.XX%
  Total Fees Paid:       $X,XXX.XX

============================================================
```
```

**Step 2: Replace Benchmark Validation section**

Replace the Benchmark Validation section (lines 172-178):

Replace:
```
### Benchmark Validation
| Metric | Acceptable Range |
|--------|------------------|
| CAGR | ±50% of benchmark |
| Sharpe Ratio | ±0.5 of benchmark |
| Max Drawdown | ±20% of benchmark |
```

With:
```
### Backtest Validation

Backtests must pass two gates:

**Benchmark Metrics** — CAGR (±50%), Sharpe (±0.5), Max Drawdown (±20%), return direction must match.

**Correctness Checklist** — 7 automated checks: lookahead bias, survivorship bias, transaction costs, date alignment, NaN handling, index alignment, dividends/splits. Any failure = auto-FAIL.
```

**Step 3: Verify**

Read the file and confirm:
- Backtest Output Format shows 22-metric format
- Benchmark Validation replaced with two-gate validation description
- Rest of README unchanged
