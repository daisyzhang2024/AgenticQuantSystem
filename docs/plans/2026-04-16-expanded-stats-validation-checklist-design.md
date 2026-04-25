# Expanded Statistics & Validation Checklist Design

## Goal

Two enhancements to the backtest pipeline:
1. Replace the 5-metric BACKTEST RESULTS block with a 22-metric block covering performance, risk-adjusted returns, risk, trade statistics, and exposure
2. Add a rigorous 7-point validation checklist distributed across the planner, developer, and tester to catch lookahead bias, survivorship bias, missing transaction costs, date misalignment, NaN issues, index misalignment, and dividend/split handling

## Design Decisions

- **Statistics format**: Explicit `print()` statements (not `pf.stats()`) so we control the format and parsing is deterministic
- **Validation distribution**: All 3 phases — planner specifies approach, developer implements guards, tester validates presence. Three chances to catch each issue
- **Failure mode**: Any validation checklist violation is an auto-FAIL. These are correctness issues — a backtest with lookahead bias is meaningless regardless of metrics
- **Completion summary**: Shows all 22 metrics grouped by category

---

## Part 1: Expanded Statistics Output

### Output Format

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

### VBT Pro API Mapping

| Metric | VBT Pro Call |
|--------|-------------|
| CAGR | `pf.annualized_return()` |
| Total Return | `pf.total_return()` |
| Benchmark Return | `pf_benchmark.total_return()` |
| End Value | `pf.end_value()` |
| Sharpe Ratio | `pf.sharpe_ratio()` |
| Sortino Ratio | `pf.sortino_ratio()` |
| Calmar Ratio | `pf.calmar_ratio()` |
| Omega Ratio | `pf.omega_ratio()` |
| Annual Volatility | `pf.annualized_volatility()` |
| Max Drawdown | `pf.max_drawdown()` |
| Max DD Duration | `pf.max_drawdown_duration()` |
| Value at Risk (95%) | `pf.returns().vbt.returns.value_at_risk()` |
| CVaR (95%) | `pf.returns().vbt.returns.conditional_var()` |
| Total Trades | `pf.total_trades()` |
| Win Rate | `pf.trades.win_rate()` |
| Best Trade | `pf.trades.returns.max()` |
| Worst Trade | `pf.trades.returns.min()` |
| Avg Winning Trade | `pf.trades.winning.returns.mean()` |
| Avg Losing Trade | `pf.trades.losing.returns.mean()` |
| Profit Factor | `pf.trades.profit_factor()` |
| Expectancy | `pf.trades.expectancy()` |
| Max Gross Exposure | `pf.gross_exposure().max()` |
| Total Fees Paid | `pf.total_fees_paid()` |

### Files Affected

| File | Change |
|------|--------|
| `research_agent/prompts/backtest_developer.txt` | Replace `<results_template>` with 22-metric version |
| `research_agent/prompts/backtest_tester.txt` | Expand `<output_parsing>` to parse all 22 metrics |
| `research_agent/prompts/lead_agent.txt` | Expand completion summary table to all 22 metrics |
| `CLAUDE.md` | Update Backtest Output Format section |
| `README.md` | Update Backtest Output Format section |

---

## Part 2: Validation Checklist

### The 7 Checks

#### 1. Lookahead Bias
- **Planner**: State where `.shift()` is needed and why for each signal/weight derivation
- **Developer**: All signals/weights use only past data. `.shift(1)` on any value used for current-bar decisions
- **Tester**: Read code — every signal derivation must use `.shift()` or equivalent lag. Flag any indicator used on same bar it's computed

#### 2. Survivorship Bias
- **Planner**: Specify universe selection approach — as-of date selection or acknowledge fixed universe limitation
- **Developer**: If universe is dynamic, select based on data available at each point. If fixed, add code comment documenting the limitation
- **Tester**: Read code — check universe is not selected using end-of-period knowledge. Flag "today's top N" applied to full historical backtest

#### 3. Transaction Costs
- **Planner**: Include `fees` and `slippage` values in the plan
- **Developer**: Portfolio constructor includes `fees=0.001` and `slippage=0.001` (minimum)
- **Tester**: Parse code — confirm both `fees` and `slippage` are present and non-zero in Portfolio constructor

#### 4. Date Alignment
- **Planner**: Specify how different-frequency data is aligned
- **Developer**: All DataFrames share the same index before signal generation. Rebalancing dates are properly masked
- **Tester**: Read code — check `.reindex()`, `.align()`, or shared index. Flag mismatched frequencies without explicit alignment

#### 5. NaN Handling
- **Planner**: Specify warmup period and NaN strategy
- **Developer**: Indicator warmup NaNs are dropped or filled before signal generation. No NaN in final signals/weights
- **Tester**: Read code — check for `.dropna()`, `.fillna()`, or explicit NaN handling after indicator computation. Flag raw indicator output fed directly to signals

#### 6. Index Alignment
- **Planner**: Specify that entries/exits/close share identical index and columns
- **Developer**: Signals and price arrays have matching shape, index, and columns
- **Tester**: Read code — confirm signal arrays are derived from or aligned to the close DataFrame. Flag manual index construction

#### 7. Dividends/Splits
- **Planner**: Specify adjusted vs raw prices
- **Developer**: Use adjusted close (YFData default) or explicitly document raw price usage
- **Tester**: Read code — confirm using `data.get("Close")` (adjusted by default in YFData) or explicit adjustment. Flag raw price manipulation

### Report Format

The `6_backtest_report.md` gains a new section:

```markdown
## Validation Checklist
| Check | Status | Evidence |
|-------|--------|----------|
| Lookahead bias | PASS | Signals use `.shift(1)` at line 45 |
| Survivorship bias | PASS | Fixed universe documented at line 12 |
| Transaction costs | PASS | `fees=0.001, slippage=0.001` at line 58 |
| Date alignment | PASS | All arrays derived from same `close` DataFrame |
| NaN handling | PASS | `.dropna()` after indicator computation at line 38 |
| Index alignment | PASS | Signals derived from `close`, same shape confirmed |
| Dividends/splits | PASS | Using `data.get("Close")` (adjusted) at line 15 |
```

Any single FAIL = overall FAIL regardless of metric validation.

### Prompt Integration

| File | Section Added | Placement |
|------|--------------|-----------|
| `backtest_planner.txt` | `<validation_plan>` | After `<plan_sections>`, becomes 8th mandatory plan section |
| `backtest_developer.txt` | `<validation_guards>` | After `<quality_checklist>`, adds 7 items to checklist |
| `backtest_tester.txt` | `<validation_checklist>` | Replaces `<validation_questions>`, 7 formal checks with auto-FAIL |

---

## Metric Validation Thresholds (Unchanged)

The existing benchmark metric validation still applies alongside the new checklist:

| Metric | Acceptable Range | Debug Trigger |
|--------|------------------|---------------|
| Annual Return | +/-50% of benchmark | >50% deviation or opposite sign |
| Sharpe Ratio | +/-0.5 of benchmark | >0.5 deviation or opposite sign |
| Max Drawdown | +/-20% of benchmark | >20% worse |
| Return Direction | Same sign as benchmark | Opposite sign |

Both gates must pass: metric validation AND validation checklist.

---

## Summary of All File Changes

| File | What Changes |
|------|-------------|
| `research_agent/prompts/backtest_planner.txt` | Add `<validation_plan>` section, add 8th plan section |
| `research_agent/prompts/backtest_developer.txt` | Replace `<results_template>`, add `<validation_guards>`, expand `<quality_checklist>` |
| `research_agent/prompts/backtest_tester.txt` | Expand `<output_parsing>`, replace `<validation_questions>` with `<validation_checklist>`, expand `<report_sections>` |
| `research_agent/prompts/lead_agent.txt` | Expand completion summary metrics table to 22 rows |
| `CLAUDE.md` | Update Backtest Output Format, update Benchmark Validation Thresholds |
| `README.md` | Update Backtest Output Format |
