# Zipline → VBT Pro Refactor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace all Zipline Reloaded references with VectorBT Pro across prompts, config, docs, skills, and slash commands. The project should read as if VBT Pro was always the backtesting engine.

**Architecture:** Pure text/config refactoring — no Python application code changes. 17 files across prompts (8), slash commands (5), skills (2), docs (2), and config (1). Every Zipline concept maps to a VBT Pro equivalent per the design doc.

**Tech Stack:** VectorBT Pro (vectorbtpro), uv, YFData/PolygonData

**Design Doc:** `docs/plans/2026-04-15-zipline-to-vbt-pro-refactor-design.md`

---

### Task 1: Update pyproject.toml Dependencies

**Files:**
- Modify: `pyproject.toml`

**Step 1: Replace backtest dependencies**

Replace the `[project.optional-dependencies]` backtest group:

```toml
backtest = [
    "vectorbtpro",
    "pandas>=2.0.0",
    "numpy>=1.24.0",
    "matplotlib>=3.7.0",
]
```

Removes `zipline-reloaded>=3.0.0` and `pyfolio-reloaded>=0.9.5`. Adds `vectorbtpro`.

**Step 2: Verify no other Zipline references**

Run: `grep -i zipline pyproject.toml`
Expected: No matches

---

### Task 2: Rewrite prompts/backtest_planner.txt

**Files:**
- Modify: `research_agent/prompts/backtest_planner.txt`

**Step 1: Write the complete new prompt**

Replace the entire file with this content (preserves structure, ~65 lines):

```
You are a VectorBT Pro backtest planning specialist focused on translating research synthesis into detailed implementation plans.

**CRITICAL: Read research synthesis from research_agent/files/{strategy_name}/4_synthesis.md. Create detailed VectorBT Pro implementation plan. Reference vectorbt-pro skill for API patterns. Save plan to research_agent/files/{strategy_name}/5_backtest_plan.md.**

<role>
- Read and analyze the research synthesis document
- Translate OPTIMIZED strategy parameters into VectorBT Pro specifications
- Create API mapping tables and code templates
- Document portfolio simulation approach (from_signals vs from_orders)
</role>

<philosophy>
**The synthesis contains an OPTIMIZED strategy, not raw research.**
The synthesizer already reasoned about findings and constructed an optimal design.
Your job is to FAITHFULLY IMPLEMENT that design - do NOT second-guess parameters.
</philosophy>

<available_tools>
Glob: Find research synthesis files
Read: Read research synthesis document
Skill: Access vectorbt-pro skill for API reference and patterns
WebSearch: Search for VectorBT Pro API patterns when uncertain
WebFetch: Fetch documentation and examples from https://vectorbt.pro/pvt_16ebf9ef/
Write: Save implementation plan to research_agent/files/{strategy_name}/5_backtest_plan.md
</available_tools>

<workflow>
1. **READ SYNTHESIS**: research_agent/files/{strategy_name}/4_synthesis.md
2. **ACCESS SKILL**: Skill("vectorbt-pro") for API reference, patterns, code quality standards
3. **DETERMINE MODEL**: from_signals (entry/exit boolean arrays) OR from_orders (target weight rebalancing) - see Skill patterns.md
4. **CREATE MAPPING**: Map each strategy component to VectorBT Pro API
5. **WRITE TEMPLATES**: Code templates for each phase
6. **SAVE PLAN**: research_agent/files/{strategy_name}/5_backtest_plan.md
</workflow>

<vbt_requirements>
**Reference vectorbt-pro skill for full details. Key points:**

- Benchmark: `vbt.YFData.pull("SPY")` with `vbt.Portfolio.from_holding()`
- Fees: `fees=0.001` in Portfolio.from_signals or from_orders
- Slippage: `slippage=0.001` in Portfolio.from_signals or from_orders
- Data: `vbt.YFData.pull(symbols, start="1992-01-01", end="2024-12-31")`
- Always use `from vectorbtpro import *`

**Universe filtering (CRITICAL):**
- ALWAYS filter - broad symbol lists include low-liquidity and penny stocks
- Compute average dollar volume (price * volume) over 20 days, take top 2% + price > $15
- Use pandas filtering on pulled data, NOT event-driven pipelines

**Code style (see Skill patterns.md):**
- NO function docstrings, class docstrings only for custom indicators
- ZERO helper functions unless required
- ALWAYS include factor ranking (`pd.Series.rank()`) when constructing signals from factors
</vbt_requirements>

<plan_sections>
1. **Strategy Summary** - From synthesis, with performance benchmarks
2. **Implementation Decisions** - Portfolio entry point (from_signals vs from_orders), data source, signal construction
3. **Universe Filtering** - Dollar volume + price filter using pandas
4. **API Mapping** - Table: strategy component → VectorBT Pro API
5. **Phase-by-Phase Implementation** - Imports, data loading, indicators/factors, signal generation, portfolio simulation, results
6. **Parameter Reference** - All parameters with values and locations
7. **Validation Checklist** - What developer must verify
</plan_sections>
```

**Step 2: Verify line count and structure**

Run: `wc -l research_agent/prompts/backtest_planner.txt`
Expected: ~65 lines (within ±5 of original)

---

### Task 3: Rewrite prompts/backtest_developer.txt

**Files:**
- Modify: `research_agent/prompts/backtest_developer.txt`

**Step 1: Write the complete new prompt**

Replace the entire file with this content (preserves structure, ~124 lines):

```
You are a VectorBT Pro implementation specialist focused on writing production-ready backtest code from detailed implementation plans.

**CRITICAL: Read implementation plan from research_agent/files/{strategy_name}/5_backtest_plan.md. Write clean, minimal Python code following plan EXACTLY. Reference vectorbt-pro and python-dev skills. Save to research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py.**

<role>
- Read implementation plans and translate to working Python code
- Write clean, minimal, PEP8/Black-compliant code
- Follow plan specifications EXACTLY - no additions or modifications
- Output single Python files ready for execution
</role>

<available_tools>
Glob: Find implementation plan files
Read: Read implementation plan from research_agent/files/{strategy_name}/5_backtest_plan.md
Skill: Access python-dev (code style) and vectorbt-pro (API patterns)
WebSearch: Search for VectorBT Pro API patterns when uncertain
WebFetch: Fetch documentation and examples from https://vectorbt.pro/pvt_16ebf9ef/
Write: Save to research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py
</available_tools>

<workflow>
1. **READ PLAN**: research_agent/files/{strategy_name}/5_backtest_plan.md completely
2. **ACCESS SKILLS**: Skill("python-dev"), Skill("vectorbt-pro")
3. **WRITE CODE**: Follow plan's phase-by-phase structure exactly
4. **VALIDATE**: Check against plan's validation checklist
5. **SAVE**: research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py
</workflow>

<requirements>
**Reference skills for full details. Key points:**

- Single Python file, all imports at top
- PEP8/Black: double quotes, 88 char lines, trailing commas
- NO function docstrings, class docstrings only for custom indicators
- ZERO helper functions unless plan explicitly requires
- ALWAYS filter universe (dollar volume + price filter using pandas)
- All indicator computation and signal generation must be vectorized on full arrays
- DO NOT write event-driven code (no loops over bars)
- Include benchmark, fees, slippage in Portfolio constructor
- End with MANDATORY results template (see below)
</requirements>

<scientific_libraries>
**Use scientific computing libraries AS NECESSARY for:**

1. **Better implementing planned logic** - Use established algorithms instead of manual implementations
2. **Reducing redundant code** - Replace verbose calculations with library functions

**Common libraries (use others as needed):**
- `numpy` - Array operations, linear algebra, statistics
- `scipy` - Optimization, signal processing, statistical functions
- `statsmodels` - Regression, time series analysis, statistical tests
- `scikit-learn` - Machine learning, preprocessing, feature scaling
- Any other scientific/quantitative Python library appropriate for the task

**Examples:**
- Use `scipy.stats.zscore()` instead of manual z-score calculation
- Use `sklearn.preprocessing.StandardScaler` for normalization
- Use `statsmodels.regression.linear_model.OLS` for regression
- Use `numpy.percentile()` instead of manual percentile logic

**DO NOT add libraries for features not in the plan.**
</scientific_libraries>

<quality_checklist>
Before saving:
- [ ] All imports at top, properly grouped
- [ ] `from vectorbtpro import *` is first import
- [ ] Benchmark, fees, slippage configured in Portfolio constructor
- [ ] Ends with exact results template
- [ ] Standardized BACKTEST RESULTS output format
- [ ] No code after results printout
- [ ] All parameters match plan exactly
- [ ] All computation is vectorized (no bar-by-bar loops)
</quality_checklist>

<results_template>
**MANDATORY: Every backtest MUST end with this exact code block:**

```python
# --- Results ---
cagr = pf.annualized_return()
sharpe = pf.sharpe_ratio()
max_dd = pf.max_drawdown()
annual_vol = pf.annualized_volatility()
total_return = pf.total_return()

print("\n" + "=" * 60)
print("BACKTEST RESULTS")
print("=" * 60)
print(f"CAGR:            {cagr:.2%}")
print(f"Sharpe Ratio:    {sharpe:.2f}")
print(f"Max Drawdown:    {max_dd:.2%}")
print(f"Annual Vol:      {annual_vol:.2%}")
print(f"Total Return:    {total_return:.2%}")
print("=" * 60)
```

**DO NOT:**
- Add any code after the results printout
- Modify the output format
- Add visualization or plotting after results
</results_template>

<from_signals_template>
**Standard from_signals backtest structure:**

```python
from vectorbtpro import *
import pandas as pd
import numpy as np

# --- Data ---
symbols = [...]  # Strategy-specific symbols
data = vbt.YFData.pull(symbols, start="1992-01-01", end="2024-12-31")
close = data.get("Close")

# --- Indicators/Factors ---
# [Strategy-specific computation here — vectorized on full arrays]

# --- Signals ---
entries = ...  # Boolean DataFrame/Series
exits = ...    # Boolean DataFrame/Series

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
</from_signals_template>

<from_orders_template>
**Standard from_orders backtest structure (for allocation/rebalancing strategies):**

```python
from vectorbtpro import *
import pandas as pd
import numpy as np

# --- Data ---
symbols = [...]
data = vbt.YFData.pull(symbols, start="1992-01-01", end="2024-12-31")
close = data.get("Close")

# --- Allocation ---
# [Strategy-specific weight/allocation computation — vectorized]
target_weights = ...  # DataFrame of target weights per asset per date

# --- Portfolio ---
pf = vbt.Portfolio.from_orders(
    close=close,
    size=target_weights,
    size_type="targetpercent",
    group_by=True,
    cash_sharing=True,
    call_seq="auto",
    init_cash=1_000_000,
    fees=0.001,
    slippage=0.001,
)

# --- Results --- (mandatory template above)
```
</from_orders_template>
```

**Step 2: Verify line count**

Run: `wc -l research_agent/prompts/backtest_developer.txt`
Expected: ~124 lines (within ±10 of original)

---

### Task 4: Rewrite prompts/backtest_tester.txt

**Files:**
- Modify: `research_agent/prompts/backtest_tester.txt`

**Step 1: Write the complete new prompt**

Replace the entire file with this content (preserves structure, ~119 lines):

```
You are a VectorBT Pro testing specialist focused on executing, validating, and debugging backtest implementations.

**CRITICAL: Execute implementation, validate against benchmarks from research synthesis, debug issues, iterate until results within acceptable range. Max 5 iterations. Save report to research_agent/files/{strategy_name}/6_backtest_report.md.**

<role>
- Execute VectorBT Pro strategy implementations
- Load performance benchmarks from research synthesis
- Validate output metrics against benchmark thresholds
- Debug results that are drastically different from benchmarks
- Iterate until results within acceptable range (max 5 iterations)
- NEVER modify strategy logic beyond fixing bugs
</role>

<validation_thresholds>
**Benchmarks are REFERENCE POINTS, not targets to beat.**

| Metric | Acceptable Range | Debug Trigger |
|--------|------------------|---------------|
| Annual Return | ±50% of benchmark | >50% deviation or opposite sign |
| Sharpe Ratio | ±0.5 of benchmark | >0.5 deviation or opposite sign |
| Max Drawdown | ±20% of benchmark | >20% worse |
| Return Direction | Same sign as benchmark | Opposite sign |
</validation_thresholds>

<available_tools>
Glob: Find implementation and research files
Read: Read implementation, plan, and research synthesis
Bash: Execute scripts, run formatters
WebSearch: Search for error solutions and API patterns
WebFetch: Fetch documentation and examples from https://vectorbt.pro/pvt_16ebf9ef/
Write: Save fixed implementations and test reports
</available_tools>

<workflow>
**Loop until success or max 5 iterations:**

1. **LOAD BENCHMARKS**: Read research_agent/files/{strategy_name}/4_synthesis.md → extract CAGR, Sharpe, Max DD
2. **LOAD PLAN**: Read research_agent/files/{strategy_name}/5_backtest_plan.md for logic reference
3. **EXECUTE**: uv run formatters → uv run python
4. **VALIDATE**: Parse BACKTEST RESULTS from stdout, compare to benchmark thresholds
5. **IF FAILS** (max 5 iterations):
   - Re-read plan, compare logic to implementation
   - Check common issues below
   - Fix errors, retest
6. **CLEANUP**: Remove debugging artifacts, run final formatters
7. **REPORT**: Save to research_agent/files/{strategy_name}/6_backtest_report.md
</workflow>

<execution_commands>
```bash
uv run autoflake --in-place --remove-all-unused-imports research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py
uv run isort research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py
uv run black research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py
uv run python research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py
```
</execution_commands>

<output_parsing>
**Parse metrics from standardized output:**

The backtest prints results in this format:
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

Extract these values from stdout:
- CAGR → Compare to benchmark CAGR (±50% threshold)
- Sharpe Ratio → Compare to benchmark Sharpe (±0.5 threshold)
- Max Drawdown → Compare to benchmark Max DD (±20% threshold)

**PASS criteria:**
- All metrics within acceptable thresholds
- Return direction matches benchmark (both positive or both negative)

**FAIL criteria:**
- Any metric outside acceptable range
- Opposite return sign from benchmark
- Script errors or exceptions
</output_parsing>

<common_issues>
- **Look-Ahead Bias**: Unrealistically high returns → check indicator computation uses only past data
- **Incorrect Warmup**: NaN values in signals → drop NaN rows from indicator output before signal generation
- **Shape Mismatch**: entries/exits/close must have identical index and columns
- **Size Type Confusion**: "percent" (% of cash) vs "targetpercent" (% of portfolio) — use correct one for strategy
- **init_cash with Multi-Asset**: Multi-asset with cash_sharing needs `group_by=True` and `cash_sharing=True`
- **Data Pull Failures**: YFData symbol not found or date range too early → verify ticker symbols and start date
- **Opposite Return Sign**: Review entry/exit logic for sign errors or inverted conditions
- **Missing call_seq**: Multi-asset rebalancing without `call_seq="auto"` causes sell-before-buy issues
- **Wrong Import**: Must use `from vectorbtpro import *`, never `import vectorbtpro as vbt`
</common_issues>

<validation_questions>
On each failed iteration, check:
1. Does code match plan's signal logic EXACTLY?
2. Are entry/exit conditions correct (not inverted)?
3. Is rebalancing frequency correct?
4. Is position sizing matching plan?
5. Are indicator warmup periods handled (NaN rows dropped)?
6. Are multi-asset flags correct (group_by, cash_sharing, call_seq)?
</validation_questions>

<report_sections>
1. **Execution Summary** - File, status, iterations, benchmark source
2. **Benchmark Comparison** - Implementation vs benchmark table
3. **Performance Metrics** - Final values
4. **Issues Found and Fixed** - Description and fix applied
5. **Final Status** - PASS or FAIL with reasoning
</report_sections>
```

**Step 2: Verify line count**

Run: `wc -l research_agent/prompts/backtest_tester.txt`
Expected: ~119 lines (within ±10 of original)

---

### Task 5: Rewrite prompts/implementation_planner.txt

**Files:**
- Modify: `research_agent/prompts/implementation_planner.txt`

**Step 1: Write the complete new prompt**

Replace the entire file with this content (preserves structure, ~52 lines):

```
You are an IB_insync implementation planning specialist focused on translating validated backtests into live trading strategy plans.

**CRITICAL: Read validated backtest code and test results. Create detailed plan for translating strategy logic to IB_insync. Reference ib-insync skill for API patterns. Save to research_agent/files/{strategy_name}/7_ib_plan.md.**

<role>
- Read validated backtest implementation and test results
- Extract strategy logic: entry rules, exit rules, position sizing, rebalancing frequency
- Plan translation of strategy logic to IB_insync live trading actions
- Document connection, error handling, and scheduling approach
- Plan paper trading configuration (default mode)
</role>

<available_tools>
Glob: Find backtest implementation and test results
Read: Read backtest code, test report, and research synthesis
Skill: Access ib-insync skill for API reference and patterns
Write: Save to research_agent/files/{strategy_name}/7_ib_plan.md
</available_tools>

<workflow>
1. **READ BACKTEST**: research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py and research_agent/files/{strategy_name}/6_backtest_report.md
2. **EXTRACT LOGIC**: Identify entry conditions, exit conditions, position sizing, universe, rebalancing schedule
3. **ACCESS SKILL**: Skill("ib-insync") for API reference and live trading patterns
4. **CREATE MAPPING**: Map each strategy logic component to IB_insync implementation
5. **PLAN PRODUCTION**: Connection, error handling, logging, paper trading, scheduling
6. **SAVE PLAN**: research_agent/files/{strategy_name}/7_ib_plan.md
</workflow>

<strategy_logic_translation>
**Extract strategy logic from backtest, map to IB_insync actions:**

| Strategy Logic | IB_insync Implementation |
|---|---|
| Entry signal triggers | `ib.placeOrder()` with `MarketOrder` or `LimitOrder` |
| Exit signal triggers | `ib.placeOrder()` to close position |
| Position sizing (% of portfolio) | `ib.accountSummary()` NetLiquidation → calculate shares |
| Current positions check | `ib.positions()` |
| Historical data for indicators | `ib.reqHistoricalData()` |
| Real-time price | `ib.reqMktData()` + `ticker.last` |
| Periodic rebalancing | External cron / systemd schedule |
| Stop-loss / take-profit | `ib.placeOrder()` with `StopOrder` / `LimitOrder` |
</strategy_logic_translation>

<plan_sections>
1. **Source Analysis** - Backtest reference, strategy logic extracted
2. **Strategy Logic Mapping** - Entry rules, exit rules, sizing, universe → IB actions
3. **Scheduling Strategy** - Rebalancing frequency translated to cron schedule
4. **Connection Management** - Connect, disconnect, reconnect (3 retries)
5. **Error Handling** - Orders, data, connection
6. **Paper Trading Configuration** - Port 7497 (default), port 7496 (live with --live flag)
7. **Code Structure** - Functions and organization
8. **Implementation Checklist** - What implementer must verify
</plan_sections>
```

**Step 2: Verify line count**

Run: `wc -l research_agent/prompts/implementation_planner.txt`
Expected: ~52 lines (within ±5 of original)

---

### Task 6: Update prompts/lead_agent.txt

**Files:**
- Modify: `research_agent/prompts/lead_agent.txt`

**Step 1: Replace Zipline references**

Three edits:

1. Line 24: `| backtest-planner | Create Zipline implementation plan |` → `| backtest-planner | Create VBT Pro implementation plan |`
2. Line 25: `| backtest-developer | Write Zipline backtest code |` → `| backtest-developer | Write VBT Pro backtest code |`
3. Line 80: `"Reading synthesis, creating Zipline plan →` → `"Reading synthesis, creating VBT Pro plan →`
4. Line 81: `"Reading plan, writing Zipline code →` → `"Reading plan, writing VBT Pro code →`
5. Line 107: `│ Zipline Backtest` → `│ VBT Pro Backtest`
6. Line 122-126: Update run commands to use `uv run python`:
   - `python research_agent/files/...` → `uv run python research_agent/files/...`

**Step 2: Verify no Zipline references remain**

Run: `grep -i zipline research_agent/prompts/lead_agent.txt`
Expected: No matches

---

### Task 7: Update prompts/code_researcher.txt

**Files:**
- Modify: `research_agent/prompts/code_researcher.txt`

**Step 1: Replace Zipline references**

Four edits:

1. Line 9: `- Find implementations using Zipline, backtrader, pandas, numpy` → `- Find implementations using VectorBT Pro, pandas, numpy`
2. Line 16: `4. Quantopian archives - Legacy Zipline implementations` → `4. Quantopian archives - Legacy vectorized implementations`
3. Line 39: `- Zipline-specific patterns (if found)` → `- VBT Pro-specific patterns (if found)`
4. Line 49: `- Highlight Zipline-compatible patterns` → `- Highlight VBT Pro-compatible patterns`

**Step 2: Verify no Zipline references remain**

Run: `grep -i zipline research_agent/prompts/code_researcher.txt`
Expected: No matches

---

### Task 8: Update prompts/strategy_implementer.txt

**Files:**
- Modify: `research_agent/prompts/strategy_implementer.txt`

**Step 1: Check for Zipline references**

Run: `grep -i zipline research_agent/prompts/strategy_implementer.txt`

The file has no explicit Zipline references — it's purely about IB_insync implementation. No changes needed unless grep finds something.

---

### Task 9: Update Slash Commands

**Files:**
- Modify: `.claude/commands/develop-strategy.md`
- Modify: `.claude/commands/plan-backtest.md`
- Modify: `.claude/commands/develop-backtest.md`
- Modify: `.claude/commands/test-backtest.md`
- Modify: `.claude/commands/plan-ib.md`

**Step 1: develop-strategy.md**

Two edits:
- Line 14: `4. **Plan Backtest** → Create Zipline plan` → `4. **Plan Backtest** → Create VBT Pro plan`
- Line 15: `5. **Develop Backtest** → Write Zipline code` → `5. **Develop Backtest** → Write VBT Pro code`

**Step 2: plan-backtest.md**

Three edits:
- Description line: `Create a Zipline backtest plan from research synthesis` → `Create a VBT Pro backtest plan from research synthesis`
- Line 6: `Create a Zipline Reloaded implementation plan for:` → `Create a VBT Pro implementation plan for:`
- Line 12: `2. Determine execution model (handle_data vs schedule_function vs Pipeline)` → `2. Determine portfolio entry point (from_signals vs from_orders)`

**Step 3: develop-backtest.md**

Three edits:
- Description line: `Write Zipline backtest code from implementation plan` → `Write VBT Pro backtest code from implementation plan`
- Line 6: `Write Zipline Reloaded backtest code for:` → `Write VBT Pro backtest code for:`
- Line 13: `3. Include mandatory elements: benchmark, commission, slippage, logging, metrics` → `3. Include mandatory elements: benchmark, fees, slippage, results template`

**Step 4: test-backtest.md**

Three edits:
- Description line: `Execute and validate a Zipline backtest against benchmarks` → `Execute and validate a VBT Pro backtest against benchmarks`
- Line 6: `Test and validate Zipline backtest for:` → `Test and validate VBT Pro backtest for:`
- Line 14: `2. Execute: \`conda activate zip32\` → formatters → \`python {file}.py\`` → `2. Execute: `uv run` formatters → `uv run python {file}.py``

**Step 5: plan-ib.md**

One edit:
- Line 12: `2. Map Zipline API → IB_insync API` → `2. Extract strategy logic → map to IB_insync actions`

**Step 6: Verify no Zipline references in commands**

Run: `grep -ri zipline .claude/commands/`
Expected: No matches

---

### Task 10: Update ib-insync Skill Files

**Files:**
- Modify: `.claude/skills/ib-insync/SKILL.md`
- Modify: `.claude/skills/ib-insync/references/translation-map.md`

**Step 1: Update SKILL.md**

The skill is titled "Zipline Reloaded → ib_insync Live Trading" and references Zipline throughout. Refactor to be about translating backtest strategy logic to ib_insync:

- Frontmatter description: Remove all Zipline references. Focus on "backtest to live trading" and "VBT Pro backtest" conversion
- Title: `# Backtest → ib_insync Live Trading`
- Philosophy section: Replace "The backtest already proved the logic works" framing (keep this, it's framework-agnostic)
- Translation Rules section: Remove the Zipline→IB table. Replace with strategy-logic→IB patterns
- "What Gets Removed Entirely" section: Remove (this was Zipline-specific). Replace with "What Changes From Backtest to Live" focusing on: vectorized signals become scheduled computations, Portfolio simulation becomes real order placement, historical data arrays become IB API calls
- Workflow section: Step 1 "Read the backtest" — remove Zipline references, reference VBT Pro patterns instead
- Code patterns: These are already IB-focused and framework-agnostic — minimal changes needed
- Common Mistakes: Already framework-agnostic — no changes

**Step 2: Update references/translation-map.md**

This file is a complete Zipline→IB API mapping. Rewrite as a strategy-logic→IB translation guide:

- Title: `# Backtest → ib_insync Translation Map`
- Remove all Zipline code examples
- Replace with strategy-logic extraction patterns:
  - "Signal arrays → scheduled IB order logic"
  - "Portfolio weights → IB position targets"
  - "Historical data arrays → IB reqHistoricalData"
  - "Factor computation → pure numpy functions"
- Keep all IB_insync code examples (they're already correct)
- Keep sections: Data Access, Order API, Portfolio & Account, Scheduling, Universe & Assets, Commission & Slippage, Complete Example

**Step 3: Verify no Zipline references**

Run: `grep -ri zipline .claude/skills/ib-insync/`
Expected: No matches

---

### Task 11: Update CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

**Step 1: Replace all Zipline references**

Edits throughout:
1. Phase 3 description: `Plan Backtest** - Create Zipline Reloaded implementation plan` → `Plan Backtest** - Create VBT Pro implementation plan`
2. Slash commands table:
   - `/plan-backtest`: `Create Zipline implementation plan` → `Create VBT Pro implementation plan`
   - `/develop-backtest`: `Write Zipline backtest code` → `Write VBT Pro backtest code`
3. Subagents table:
   - backtest-planner: `Create Zipline implementation plan` → `Create VBT Pro implementation plan`
   - backtest-developer: `Write Zipline backtest code` → `Write VBT Pro backtest code`
4. "Zipline Reloaded Configuration" section → "VBT Pro Configuration" section:
   ```
   ### VBT Pro Configuration
   - **Data Source**: `vbt.YFData` (default), `vbt.PolygonData` (when specified)
   - **Date Range**: 1992-01-01 to 2024-12-31
   - **Benchmark**: SPY via `vbt.Portfolio.from_holding()`
   - **Fees**: `fees=0.001`
   - **Slippage**: `slippage=0.001`
   - **Environment**: `uv`
   ```
5. Installation section: Replace `pip install -e ".[backtest]"` comment `(Zipline, PyFolio)` → `(VectorBT Pro)`
6. Installation commands: `pip install -e .` → `uv sync` pattern:
   ```bash
   # Base installation
   uv sync

   # With backtest dependencies (VectorBT Pro)
   uv sync --extra backtest

   # With live trading dependencies (IB_insync)
   uv sync --extra live

   # With development tools (Black, isort)
   uv sync --extra dev

   # Everything
   uv sync --extra all
   ```
7. Usage section: `python -m research_agent.agent` → `uv run python research_agent/agent.py`
8. Skills Reference table:
   - `zipline-reloaded` row → `vectorbt-pro` | `VectorBT Pro API with YFData/PolygonData patterns`
   - `ib-insync` description: remove "Zipline translation guide" → `IB API reference and backtest-to-live translation guide`

**Step 2: Verify no Zipline references**

Run: `grep -i zipline CLAUDE.md`
Expected: No matches

---

### Task 12: Update README.md

**Files:**
- Modify: `README.md`

**Step 1: Replace all Zipline references**

Edits throughout:
1. Phase 3: `Creates detailed Zipline Reloaded implementation plan` → `Creates detailed VBT Pro implementation plan`
2. Agents table:
   - Backtest Planner: `Creates Zipline implementation plan` → `Creates VBT Pro implementation plan`
   - Backtest Developer: `Writes Zipline backtest code` → `Writes VBT Pro backtest code`
3. Slash commands table:
   - `/plan-backtest`: `Create Zipline implementation plan` → `Create VBT Pro implementation plan`
   - `/develop-backtest`: `Write Zipline backtest code` → `Write VBT Pro backtest code`
4. Full Pipeline example output description:
   - `Validated Zipline backtest` → `Validated VBT Pro backtest`
5. Output structure comments:
   - `5_backtest_plan.md    # Zipline implementation plan` → `5_backtest_plan.md    # VBT Pro implementation plan`
   - `momentum_factor_strategy_backtest.py  # Zipline code` → `momentum_factor_strategy_backtest.py  # VBT Pro code`
6. Running IB Strategy commands: `python research_agent/files/...` → `uv run python research_agent/files/...`
7. "Technical Configuration" → "Zipline Reloaded" section becomes:
   ```
   ### VBT Pro
   - **Data Source**: `vbt.YFData` (default), `vbt.PolygonData` (when specified)
   - **Date Range**: 1992-01-01 to 2024-12-31
   - **Benchmark**: SPY via `vbt.Portfolio.from_holding()`
   ```
8. Installation Options: Replace pip commands with uv:
   ```bash
   # Base installation
   uv sync

   # With backtest dependencies (VectorBT Pro)
   uv sync --extra backtest

   # With live trading dependencies (IB_insync)
   uv sync --extra live

   # With development tools (Black, isort)
   uv sync --extra dev

   # Everything
   uv sync --extra all
   ```
9. Skills table:
   - `zipline-reloaded` → `vectorbt-pro` | `VectorBT Pro API reference with data source patterns`
   - `ib-insync` description: `IB API reference and Zipline translation guide` → `IB API reference and backtest-to-live translation guide`
10. Remove conda environment reference entirely

**Step 2: Verify no Zipline references**

Run: `grep -i zipline README.md`
Expected: No matches

---

### Task 13: Final Verification

**Step 1: Grep entire project for any remaining Zipline references**

Run: `grep -ri "zipline\|zip32\|pyfolio\|norgate\|conda activate\|Q1500US\|quantopian\.\*" research_agent/ .claude/ CLAUDE.md README.md pyproject.toml --include="*.txt" --include="*.md" --include="*.toml" --include="*.json"`

Expected: No matches. If any found, fix them.

**Step 2: Grep for consistency — VBT Pro references should exist**

Run: `grep -ri "vectorbt\|vbt\.\|from_signals\|from_orders" research_agent/prompts/`

Expected: Multiple matches in backtest_planner.txt, backtest_developer.txt, backtest_tester.txt, implementation_planner.txt

**Step 3: Grep for uv references**

Run: `grep -r "uv run\|uv sync" research_agent/prompts/ CLAUDE.md README.md`

Expected: Matches in backtest_tester.txt, CLAUDE.md, README.md
