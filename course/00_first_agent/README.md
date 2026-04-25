# Module 0: Your First Working Agent System

Build a minimal 4-agent pipeline that takes a strategy description and produces research notes, a backtest, and broker-ready code.

## What You'll Build

A 4-agent skeleton using the Claude Agent SDK:
- **Lead Agent** — Orchestrates the pipeline
- **Research Agent** — Searches for strategy information
- **Backtest Agent** — Generates VBT Pro backtest code
- **Live Code Agent** — Translates to IB_insync broker API code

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

Then type a strategy description like: `12-1 momentum, equal-weight top decile`

## What's Next

Module 1 adds context engineering (CLAUDE.md) to make agent output correct on the first try.
