# Module 4: Validating Agent Outputs

Add an automated validation agent that checks backtest output against the Financial Code Review Checklist.

## What's New

- **Backtest tester** (5th agent) runs between backtest and live code generation
- 12-point Financial Code Review Checklist
- Benchmark comparison against synthesis metrics (pf.stats())
- Pipeline stops on FAIL — no silent errors

## Agents (5 total)

1. Lead Agent — Orchestrates pipeline
2. Research Agent — Searches for strategy info
3. Backtest Developer — Writes VBT Pro backtest code
4. **Backtest Tester (NEW)** — Executes and validates output against checklist
5. Live Code Generator — Translates to IB_insync

## Setup

```bash
pip install -e .
cp .env.example .env
```

## Run

```bash
python -m research_agent.agent
```

## What's Next

Module 5 splits the single research agent into 3 parallel researchers.
