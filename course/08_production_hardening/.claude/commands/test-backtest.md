---
description: Execute and validate a VBT Pro backtest against benchmarks
argument-hint: "<strategy name or number>"
---

Test and validate VBT Pro backtest for: $ARGUMENTS

## Prerequisites
- Backtest code at `research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py`
- Research synthesis at `research_agent/files/{strategy_name}/4_synthesis.md`

## Process
1. Load benchmarks from research synthesis
2. Execute: `uv run python {file}.py` → capture output
3. Compare against synthesis benchmarks, flag drastic deviations
4. Debug loop if needed (max 5 runs)
5. Save report → `research_agent/files/{strategy_name}/6_backtest_report.md`

Use `/plan-ib {strategy_name}` if clean run achieved.
