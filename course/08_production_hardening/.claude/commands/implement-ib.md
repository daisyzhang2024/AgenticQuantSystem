---
description: Write IB_insync trading code from implementation plan
argument-hint: "<strategy name>"
---

Write IB_insync trading implementation for: $ARGUMENTS

## Prerequisites
- IB implementation plan at `research_agent/files/{strategy_name}/7_ib_plan.md`

## Process
1. Read implementation plan
2. Write strategy class with exact signal logic from backtest
3. Include mandatory safety: paper default (7497), --live for live (7496), retry, logging
4. Save → `research_agent/files/{strategy_name}/implementations/{strategy_name}_ib.py`

## Usage
```bash
python research_agent/files/{strategy_name}/implementations/{strategy_name}_ib.py          # Paper trading (default)
python research_agent/files/{strategy_name}/implementations/{strategy_name}_ib.py --live   # Live trading
```

**WARNING**: Live mode (--live) uses real money. Test in paper mode first.
