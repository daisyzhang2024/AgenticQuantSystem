---
description: Develop a complete trading strategy from research to live implementation
argument-hint: "<strategy description>"
---

Develop a complete trading strategy based on: $ARGUMENTS

## Pipeline

All files saved to `research_agent/files/{strategy_name}/`

1. **Parse Strategy** → Extract strategy type, indicators, timeframe, create strategy directory
2. **Research (Parallel)** → Academic, Web, Code researchers → `1_academic.md`, `2_web.md`, `3_code.md`
3. **Synthesize** → Combine findings, extract benchmarks → `4_synthesis.md`
4. **Plan Backtest** → Create VBT Pro plan → `5_backtest_plan.md`
5. **Develop Backtest** → Write VBT Pro code → `implementations/{strategy_name}_backtest.py`
6. **Test Backtest** → Execute, validate, debug → `6_backtest_report.md` **STOP if FAIL**
7. **Plan IB** → Create IB translation plan → `7_ib_plan.md`
8. **Implement IB** → Write live trading code → `implementations/{strategy_name}_ib.py`
