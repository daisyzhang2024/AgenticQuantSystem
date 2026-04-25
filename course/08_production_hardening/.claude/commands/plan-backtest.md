---
description: Create a VBT Pro backtest plan from research synthesis
argument-hint: "<strategy name or number>"
---

Create a VBT Pro implementation plan for: $ARGUMENTS

## Prerequisites
- Research synthesis at `research_agent/files/{strategy_name}/4_synthesis.md`

## Process
1. Read synthesis → Extract parameters and benchmarks
2. Determine portfolio entry point (from_signals vs from_orders)
3. Create API mapping table
4. Generate code templates
5. Save → `research_agent/files/{strategy_name}/5_backtest_plan.md`

Use `/develop-backtest {strategy_name}` to generate code.
