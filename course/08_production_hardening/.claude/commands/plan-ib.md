---
description: Plan IB_insync implementation from validated backtest
argument-hint: "<strategy name or number>"
---

Create IB_insync implementation plan for: $ARGUMENTS

## Prerequisites
- Validated backtest at `research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py`
- Test report at `research_agent/files/{strategy_name}/6_backtest_report.md`

## Process
1. Read backtest code and test report
2. Map VBT Pro logic → IB_insync API
3. Plan connection management (3 retries), error handling, scheduling
4. Specify paper (7497) vs live (7496) configuration
5. Save → `research_agent/files/{strategy_name}/7_ib_plan.md`

Use `/implement-ib {strategy_name}` to generate live trading code.
