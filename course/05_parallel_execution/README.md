# Module 5: Parallel Execution

Split the single research agent into 3 specialized researchers that run simultaneously, then add a synthesizer.

## What's New

- **3 specialized research agents**: Academic, Web, Code
- **Research synthesizer**: Combines findings into strategy specification
- **Lead agent spawns all 3 researchers in PARALLEL** via Task tool
- **System now has 8 agents** (up from 5 in Module 4)
- **Research phase ~3x faster** — parallel instead of sequential

## Agents (8 total)

1. **Lead Agent** — Orchestrates pipeline, spawns researchers in parallel
2. **Academic Researcher** — SSRN, arXiv, journals
3. **Web Researcher** — Blogs, forums, QuantConnect
4. **Code Researcher** — GitHub, Kaggle
5. **Research Synthesizer** — Combines findings into strategy spec
6. **Backtest Developer** — Writes VBT Pro code
7. **Backtest Tester** — Validates against benchmarks
8. **Live Code Generator** — Translates to IB_insync

## Workflow Phases

```
PHASE 1: Parse Strategy
PHASE 2: Spawn 3 Researchers (PARALLEL)
PHASE 3: Spawn Synthesizer
PHASE 4: Spawn Backtest Developer
PHASE 5: Spawn Backtest Tester
PHASE 6: Spawn Live Code Generator
PHASE 7: Confirm
```

## Setup

```bash
uv sync
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Run

```bash
uv run python -m research_agent.agent
```

Then describe your trading strategy:

```
You: Momentum strategy using 20-day RSI, entry at oversold, exit at overbought
```

The system will:
1. Spawn 3 researchers simultaneously to find academic papers, web guides, and code examples
2. Synthesize findings into an optimal strategy spec
3. Generate VBT Pro backtest code
4. Run backtest and validate against benchmarks
5. Convert to IB_insync live trading code (if validation passes)

All outputs saved to `research_agent/files/{strategy_name}/`

## Project Context

See `CLAUDE.md` for:
- Validation thresholds (+/-50% CAGR, +/-0.5 Sharpe, +/-20% Max DD)
- Quality standards for each agent
- File structure and skill references
- Environment variables

## What's Next

Module 6 adds lifecycle hooks for observability and logging.
