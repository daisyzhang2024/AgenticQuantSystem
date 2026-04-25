---
description: Write VBT Pro backtest code from implementation plan
argument-hint: "<strategy name or number>"
---

Write VBT Pro backtest code for: $ARGUMENTS

## Prerequisites
- Implementation plan at `research_agent/files/{strategy_name}/5_backtest_plan.md`

## Process
1. Read plan → Extract code templates and parameters
2. Write code following plan exactly
3. Include mandatory elements: benchmark, fees, slippage, metrics
4. Save → `research_agent/files/{strategy_name}/implementations/{strategy_name}_backtest.py`

Use `/test-backtest {strategy_name}` to execute and validate.
