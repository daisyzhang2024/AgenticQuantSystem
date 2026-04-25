# Module 2: Skills

Add reusable domain knowledge documents (skills) that give agents deep expertise in VBT Pro backtesting and strategy research.

## What You'll Build

The same 4-agent system from Module 1, enhanced with:
- **strategy-research skill** — Guides the researcher through source evaluation, parameter triangulation, and robustness checks
- **vectorbt-pro skill** — Gives the backtest developer complete API knowledge for all four VBT Pro patterns (signals, orders, target weights, allocation)
- **setting_sources** — Tells the SDK to load skills from the project's `.claude/skills/` directory

## What Changed from Module 1

- Added `.claude/skills/strategy-research/SKILL.md` with research methodology
- Added `.claude/skills/vectorbt-pro/SKILL.md` with VBT Pro API patterns and 5 reference files
- `agent.py` adds `setting_sources=["project"]` to `ClaudeAgentOptions`
- Researcher and backtest-developer agents gain the `Skill` tool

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

Module 3 adds custom tools that let agents execute code, validate outputs, and interact with external services.
