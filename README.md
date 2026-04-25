# Agentic Quant System

> **Not financial advice.** Nothing in this repository is investment, legal, tax, or other professional advice. See [research-agent/docs/DISCLAIMER.md](research-agent/docs/DISCLAIMER.md).

> **Private course materials.** Licensed for enrolled students only. Sharing, publication, and reuse are not permitted. See [LICENSE.md](LICENSE.md).

Course collateral for **The PyQuant News Agentic Quant System** — the implementation program that builds a 9-agent trading strategy development pipeline on the [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python).

The pipeline takes a plain-English strategy description (e.g., *"intraday statistical arbitrage between uranium mining stocks"*) and produces 9 numbered artifacts: 3 research files, a synthesis, a backtest plan, runnable [VectorBT Pro](https://vectorbt.pro) backtest code, a validated backtest report, an [IB_insync](https://ib-insync.readthedocs.io) translation plan, and a paper-trading-by-default live strategy script.

## Repository Layout

```
AgenticQuantSystem/
├── course/             # 9-module step-by-step build (00 → 08)
├── research-agent/     # Final, production-grade reference implementation
├── docs/               # Disclaimers and shared documentation
└── LICENSE.md          # Private student license
```

The `course/` modules are not separate projects — each one extends the prior module's `agent.py`, prompts, and `.claude/` directory until the system reaches the final state captured in `research-agent/`.

## Course Progression (`course/`)

The course builds the agent system in nine stages. Each stage adds one architectural primitive and ships a runnable system.

| Module | Concept | What gets added |
|---|---|---|
| `00_first_agent` | Minimal orchestration | 4-agent skeleton: lead → researcher → backtest → live code |
| `01_context_engineering` | Project context | `CLAUDE.md` injected into the lead agent's system prompt |
| `02_skills` | Reusable domain knowledge | `.claude/skills/` for `strategy-research` and `vectorbt-pro`, loaded via `setting_sources=["project"]` |
| `03_tools` | Tool scoping | Per-agent `allowed_tools` (researcher gets `WebSearch`/`WebFetch`; backtester gets `Bash`; live-code gets neither) |
| `04_validation` | Validation gate | Backtest-tester agent with a 12-point Financial Code Review Checklist; pipeline halts on FAIL |
| `05_parallel_execution` | Concurrent subagents | One researcher splits into 3 (academic, web, code) spawned in parallel via `Task`; synthesizer merges output (~3x faster research phase) |
| `06_hooks` | Observability | `PreToolUse`/`PostToolUse` hooks wired to `SubagentTracker`; per-session transcripts and `tool_calls.jsonl` |
| `07_implementation_agents` | Live-trading translation | Implementation-planner + strategy-implementer agents map validated VBT Pro code to IB_insync |
| `08_production_hardening` | Production-grade pipeline | Capped debug iteration budget, paper-trading-by-default with explicit `--live` flag, live-mode warning banner |

Each module has its own `README.md` with a 3-line setup, run command, and a "What's Next" pointer to the following module.

## Final System (`research-agent/`)

The reference implementation that all course modules converge toward. See [research-agent/README.md](research-agent/README.md) for the full setup guide.

**Pipeline (7 phases, 9 specialized agents):**

```
                       ┌──────────────────────────┐
                       │   USER STRATEGY PROMPT   │
                       └────────────┬─────────────┘
                                    ▼
                       ┌──────────────────────────┐
                       │        LEAD AGENT        │
                       │   parse · plan · spawn   │
                       └────────────┬─────────────┘
                                    │
            ┌───────────────────────┼───────────────────────┐
            ▼                       ▼                       ▼
    ┌───────────────┐       ┌───────────────┐       ┌───────────────┐
    │   ACADEMIC    │       │      WEB      │       │     CODE      │
    │  RESEARCHER   │       │  RESEARCHER   │       │  RESEARCHER   │
    │ SSRN / arXiv  │       │ blogs / forum │       │ GitHub/Kaggle │
    └───────┬───────┘       └───────┬───────┘       └───────┬───────┘
            ▼                       ▼                       ▼
       1_academic.md            2_web.md                3_code.md
            │                       │                       │
            └───────────────────────┼───────────────────────┘
                                    ▼
                       ┌──────────────────────────┐
                       │   RESEARCH SYNTHESIZER   │
                       │   merged strategy spec   │
                       └────────────┬─────────────┘
                                    ▼
                            4_synthesis.md
                                    │
                                    ▼
                       ┌──────────────────────────┐
                       │     BACKTEST PLANNER     │
                       │    VBT Pro impl plan     │
                       └────────────┬─────────────┘
                                    ▼
                          5_backtest_plan.md
                                    │
                                    ▼
                       ┌──────────────────────────┐
                       │    BACKTEST DEVELOPER    │
                       │   writes VBT Pro code    │
                       └────────────┬─────────────┘
                                    ▼
                  implementations/{name}_backtest.py
                                    │
                                    ▼
                       ┌──────────────────────────┐   retry on
                       │     BACKTEST TESTER      │ ◀───────┐
                       │  exec · debug · report   │         │
                       │  (capped iter budget)    │ ────────┘
                       └────────────┬─────────────┘    runtime err
                                    │  HALT on dirty run
                                    ▼
                          6_backtest_report.md
                                    │
                                    ▼
                       ┌──────────────────────────┐
                       │  IMPLEMENTATION PLANNER  │
                       │   VBT Pro → IB_insync    │
                       └────────────┬─────────────┘
                                    ▼
                             7_ib_plan.md
                                    │
                                    ▼
                       ┌──────────────────────────┐
                       │   STRATEGY IMPLEMENTER   │
                       │  paper-default IB code   │
                       └────────────┬─────────────┘
                                    ▼
                      implementations/{name}_ib.py
```

The three researchers run in parallel via a single `Task` fan-out from the lead agent (~3x faster than sequential). Stages 4–9 are sequential, with the tester acting as a hard gate: if the backtest cannot be made to run cleanly within the iteration budget, the pipeline halts before any IB code is written.

**Agents** (defined in `research_agent/agent.py`):

1. `academic-researcher` (Sonnet) — SSRN, arXiv, journals
2. `web-researcher` (Sonnet) — practitioner blogs, QuantConnect
3. `code-researcher` (Sonnet) — GitHub, Kaggle
4. `research-synthesizer` (Opus) — unified strategy spec with benchmark metrics
5. `backtest-planner` (Opus) — VBT Pro implementation plan
6. `backtest-developer` (Sonnet) — writes the backtest from the plan
7. `backtest-tester` (Opus) — executes, debugs within a capped budget, reports `pf.stats()` against benchmarks
8. `implementation-planner` (Sonnet) — VBT Pro → IB_insync API mapping
9. `strategy-implementer` (Sonnet) — production IB code with paper-default

**Skills** loaded from `research-agent/.claude/skills/`: `vectorbt-pro`, `ib-insync`, `python-dev`, `strategy-research`.

**Output structure** under `research_agent/files/{strategy_name}/`:

```
1_academic.md  2_web.md  3_code.md  4_synthesis.md
5_backtest_plan.md  6_backtest_report.md  7_ib_plan.md
implementations/{strategy_name}_backtest.py
implementations/{strategy_name}_ib.py
```

**Slash commands** (see `research-agent/README.md`): `/develop-strategy`, `/research-strategy`, `/plan-backtest`, `/develop-backtest`, `/test-backtest`, `/plan-ib`, `/implement-ib`.

## Quick Start (final system)

```bash
cd research-agent
cp .env.example .env                 # add ANTHROPIC_API_KEY and GH_TOKEN
uv sync --extra all                  # base + VBT Pro + IB_insync + dev tools
uv run python research_agent/agent.py
```

Then describe a strategy at the prompt:

> Develop an intraday statistical arbitrage strategy between uranium mining stocks.

Session transcripts and tool-call logs land in `research-agent/logs/session_{timestamp}/`.

## Example Strategy Prompts

Five daily-frequency strategies that the agent handles cleanly. Each has a canonical source, an unambiguous parameter set, published performance benchmarks for the tester to validate against, and a direct mapping to one of VBT Pro's four implementation patterns.

1. **Cross-sectional momentum, S&P 500.**
   *"Develop a 12-1 cross-sectional momentum strategy: rank S&P 500 constituents by 12-month total return skipping the most recent month, go long the top quintile equal-weight, rebalance monthly."*

2. **Dual momentum (GEM).**
   *"Develop Antonacci's Global Equities Momentum: at month-end, hold SPY if its 12-month return beats both ACWX and T-Bills; otherwise hold ACWX if it beats T-Bills; otherwise hold AGG. Rebalance monthly."*

3. **RSI(2) mean reversion, SPY.**
   *"Develop a Connors RSI(2) mean-reversion strategy on SPY: enter long at the close when RSI(2) < 10 and price is above the 200-day SMA; exit at the close when RSI(2) > 70. Daily bars, no leverage."*

4. **Cointegration pairs trade, gold/silver miners.**
   *"Develop a daily cointegration pairs trade between GDX and SIL: estimate the hedge ratio over a rolling 252-day window, compute the spread z-score, enter long-short at ±2σ, exit at 0σ, hard stop at ±3σ."*

5. **Faber GTAA 5-asset rotation.**
   *"Develop Faber's Global Tactical Asset Allocation: 5-asset universe (SPY, EFA, IEF, GSG, VNQ); at each month-end, hold each asset equal-weight only if its price is above its 10-month SMA, otherwise hold cash for that sleeve."*

## Prerequisites

- Python ≥ 3.12 with `uv`
- Anthropic API key
- GitHub Personal Access Token with `repo` scope (VBT Pro installs from a private repo)
- IB Gateway or TWS for live trading (paper-trading port 7497, live port 7496)

## Safety

The pipeline enforces four guardrails before any live order can be placed:

1. Paper trading is the default; live mode requires an explicit `--live` flag.
2. The IB implementation phase only runs if the backtest produced a clean run within the tester's iteration budget.
3. The debug loop is capped to prevent infinite-retry blow-ups.
4. Live mode prints a warning banner to stdout on every run.

## Instructor

Built by Jason Strimpel — 20+ years in quantitative finance (J.P. Morgan derivatives, BP Trading risk on a $7B book, Rio Tinto analytics on a $60B metals business) and Managing Director / Global Head of AI & Advanced Analytics at a top-tier consulting firm. The same system in `research-agent/` is used in production on Fortune 500 client engagements and on the instructor's own strategies.

See more: [Agentic Quant page (PyQuant News)](https://www.pyquantnews.com/agentic-quant-system)
