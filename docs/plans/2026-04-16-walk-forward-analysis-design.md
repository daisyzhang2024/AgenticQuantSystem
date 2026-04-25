# Walk-Forward Analysis Integration Design

## Goal

Make walk-forward analysis a mandatory part of every backtest. Instead of hardcoding fixed parameters from synthesis, the system sweeps parameter ranges using `@vbt.cv_split` with rolling train/test windows. Out-of-sample results become the backtest metrics. The last split's selected parameters are extracted for the IB live strategy.

## Design Decisions

- **Walk-forward IS the backtest** — OOS concatenated results are the reported metrics, not a separate single-pass run
- **Synthesis provides parameter ranges** — Not fixed values. Research context bounds the ranges
- **Default splitter: `from_n_rolling`** — 10 splits, 70/30 train/test. Planner can override
- **Default selection metric: Sharpe Ratio** — Planner can override based on strategy type
- **Live trading uses last split's parameters** — Most recent training window is most relevant to current conditions
- **Walk-forward summary + 22-metric block** — Both are printed. Tester validates the 22-metric block. Walk-forward summary shows parameter stability

---

## Pipeline Flow

### Phase 3: Research Synthesizer
- Parameter values MUST include sweep ranges
- Format: `Momentum lookback: 252 days (sweep: 63-504, step 63)`
- Fixed parameters (fees, slippage, init_cash) stay as point values
- Ranges bounded by research findings (academic consensus, practitioner norms)

### Phase 4: Backtest Planner
- New mandatory plan section: "Walk-Forward Configuration"
- Specifies: splitter type, n_splits, train/test ratio, parameter grid, selection metric
- Defaults: `from_n_rolling`, 10, 0.7, Sharpe
- Identifies which parameters are swept vs fixed
- Plans warm-up buffer if indicators require lookback

### Phase 5: Backtest Developer
- Strategy logic moves INSIDE `@vbt.cv_split` decorated function
- Parameters use `vbt.Param([...])` for sweep ranges
- Code extracts last split's selected parameters
- Builds OOS portfolio from concatenated returns for 22-metric output
- Prints walk-forward summary table before 22-metric block

### Phase 6: Backtest Tester
- Validates 22-metric output as before (from OOS portfolio)
- Additional walk-forward validation:
  - OOS/IS ratio below 0.3 = warning (extreme overfitting)
  - Parameter stability check (too many unique combos = not robust)
  - Zero-trade splits flagged
- Report includes walk-forward analysis section

### Phases 7-8: IB Implementation
- Implementation planner extracts parameters from "LIVE TRADING PARAMETERS" section of backtest report
- These are the last split's selected parameters
- Hardcoded into IB strategy as constants

---

## Walk-Forward Output Format

Printed BEFORE the 22-metric BACKTEST RESULTS block:

```
============================================================
WALK-FORWARD ANALYSIS
============================================================
Splits:          10
Train/Test:      70/30
Selection:       Sharpe Ratio (max)

PARAMETER SELECTIONS:
  Split   Train Sharpe   Test Sharpe   param1   param2
  1       1.42            0.89         126      20
  2       1.38            0.95         189      25
  3       1.55            1.02         189      20
  ...

SUMMARY:
  Mean IS Sharpe:          1.40
  Mean OOS Sharpe:         0.91
  OOS/IS Ratio:            0.65
  Most Selected:           param1=189, param2=20
  Last Split Params:       param1=252, param2=20
  Parameter Stability:     3 unique combos across 10 splits

LIVE TRADING PARAMETERS (from last split):
  param1 = 252
  param2 = 20
============================================================
```

---

## Code Template: Walk-Forward from_signals

```python
from vectorbtpro import *
import pandas as pd
import numpy as np

# --- Data ---
symbols = [...]
data = vbt.YFData.pull(symbols, start="1992-01-01", end="2024-12-31")
close = data.get("Close")

# --- Walk-Forward Configuration ---
N_SPLITS = 10
TRAIN_TEST_RATIO = 0.7
SELECTION_METRIC = "sharpe_ratio"

# --- Selection Function ---
def selection(grid_results):
    return vbt.LabelSel([grid_results.idxmax()])

# --- Walk-Forward Pipeline ---
@vbt.cv_split(
    splitter="from_n_rolling",
    splitter_kwargs=dict(n=N_SPLITS, split=TRAIN_TEST_RATIO,
                         set_labels=["train", "test"]),
    takeable_args=["data"],
    parameterized_kwargs=dict(merge_func="concat"),
    merge_func="concat",
    selection=vbt.RepFunc(selection),
)
def strategy(data, param1, param2):
    # [Strategy-specific indicator/signal logic]
    entries = ...
    exits = ...
    pf = vbt.PF.from_signals(
        data.close, entries, exits,
        init_cash=1_000_000, fees=0.001, slippage=0.001,
    )
    return pf.sharpe_ratio()

# --- Execute Walk-Forward ---
results = strategy(
    data,
    vbt.Param([...]),  # param1 range from synthesis
    vbt.Param([...]),  # param2 range from synthesis
)

# --- Extract Last Split Parameters ---
# [Extract selected params from final split]

# --- Build OOS Portfolio for Metrics ---
# [Reconstruct portfolio from OOS returns]

# --- Walk-Forward Summary ---
# [Per-split parameter selections and OOS metrics table]

# --- Benchmark --- (mandatory template)
# --- Results --- (22-metric template)
```

## Code Template: Walk-Forward from_orders

Same pattern but the decorated function uses `vbt.PF.from_orders()`:

```python
@vbt.cv_split(...)
def strategy(data, param1, param2):
    # [Strategy-specific allocation logic]
    target_weights = ...
    pf = vbt.PF.from_orders(
        data.close, size=target_weights,
        size_type="targetpercent",
        group_by=True, cash_sharing=True, call_seq="auto",
        init_cash=1_000_000, fees=0.001, slippage=0.001,
    )
    return pf.sharpe_ratio()
```

---

## Walk-Forward Validation (Tester)

In addition to the existing 22-metric benchmark validation and 7-point correctness checklist:

| Check | Threshold | Action |
|-------|-----------|--------|
| OOS/IS Ratio | < 0.3 | WARNING: Possible overfitting |
| Parameter Stability | > 7 unique combos in 10 splits | WARNING: Unstable parameters |
| Zero-Trade Splits | Any split with 0 trades OOS | FAIL: Degenerate split |
| Negative Mean OOS Sharpe | < 0 when IS is positive | WARNING: Strategy may not generalize |

Warnings are logged in report but don't auto-FAIL. Zero-trade splits do auto-FAIL.

---

## Files to Change

| File | Change |
|------|--------|
| `research_agent/prompts/research_synthesizer.txt` | Add parameter range requirement |
| `research_agent/prompts/backtest_planner.txt` | Add walk-forward configuration section and defaults |
| `research_agent/prompts/backtest_developer.txt` | Replace templates with walk-forward versions, add WFO summary output |
| `research_agent/prompts/backtest_tester.txt` | Add walk-forward validation, expand output parsing and report |
| `research_agent/prompts/implementation_planner.txt` | Extract params from LIVE TRADING PARAMETERS section |
| `research_agent/prompts/lead_agent.txt` | Add last split params to completion summary |
| `.claude/skills/vectorbt-pro/SKILL.md` | Update to reference walk-forward as mandatory |
| `.claude/skills/vectorbt-pro/references/advanced.md` | Expand cross-validation section with full WFO API |
| `CLAUDE.md` | Document walk-forward output format |
| `README.md` | Document walk-forward output format |
