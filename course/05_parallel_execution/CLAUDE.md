# Trading Strategy Development Agent

Multi-agent system (Claude Agent SDK) that takes a strategy from research → backtest → live IB trading.

## Pipeline

`research (3 parallel) → synthesize → plan_backtest → develop_backtest → test_backtest → plan_ib → implement_ib`

All artifacts land in `research_agent/files/{strategy_name}/` (numbered `1_*.md` … `7_*.md` plus `implementations/{name}_backtest.py` and `_ib.py`).

## Layout

- `research_agent/agent.py` — entry point.
- `research_agent/prompts/*.md` — one prompt per subagent; the prompts are the source of truth for each stage's rules (budgets, output formats, checklists). Read the relevant prompt before changing pipeline behavior.
- `research_agent/utils/` — session transcript + subagent tracker (logs go to `<repo>/logs/session_<ts>/`).

## Conventions

- **Environment:** `uv` for everything (`uv run python …`, `uv run isort`, etc.).
- **Code style:** PEP8/Black, double quotes, 88-char lines, trailing commas. One-line docstrings. Comments explain WHY, not WHAT.
- **VBT imports:** always `from vectorbtpro import *`.
- **Logs:** session/agent logs at `<repo>/logs/`; backtest debug logs at `research_agent/files/{name}/logs/` and removed in tester cleanup. IB scripts do not write log files.

## Skills

`vectorbt-pro` (backtest API), `ib-insync` (live trading API), `python-dev` (style), `strategy-research` (research queries).

## Validation Thresholds

| Metric | Acceptable Range | Debug Trigger |
|--------|------------------|---------------|
| Annual Return | ±50% of benchmark | >50% deviation |
| Sharpe Ratio | ±0.5 of benchmark | >0.5 deviation |
| Max Drawdown | ±20% of benchmark | >20% worse |
| Return Direction | Same sign | Opposite sign |
