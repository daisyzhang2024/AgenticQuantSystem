---
description: Research a trading strategy (stops before implementation)
argument-hint: "<strategy description>"
---

Research the following trading strategy: $ARGUMENTS

## Pipeline (Phases 1-3 Only)

All files saved to `research_agent/files/{strategy_name}/`

1. **Parse Strategy** → Extract strategy type, indicators, timeframe, create strategy directory
2. **Research (Parallel)** → Spawn 3 researchers:
   - Academic: SSRN, arXiv, journals → `1_academic.md`
   - Web: QuantConnect, blogs → `2_web.md`
   - Code: GitHub, Kaggle → `3_code.md`
3. **Synthesize** → Combine findings, extract benchmarks (CAGR, Sharpe, Max DD) → `4_synthesis.md`

## Output
Research synthesis document ready for backtest planning.

Use `/plan-backtest {strategy_name}` to continue.
