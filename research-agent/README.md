# Trading Strategy Development Agent

> **Not financial advice.** Nothing in this repository is investment, legal, tax, or other professional advice. For the full disclaimer, see [docs/DISCLAIMER.md](docs/DISCLAIMER.md).

> **Private course materials.** This repository is licensed for enrolled students only — sharing, publication, and reuse are not permitted. See [LICENSE.md](LICENSE.md) for the full terms.

A multi-agent system that develops trading strategies from research to live implementation using the Claude Agent SDK.

## Set up the Environment Variables

Rename `.env.example` to `.env` and add your Anthropic API key:

```bash
ANTHROPIC_API_KEY=your_api_key
```

## VectorBT Pro Setup

This project uses [VectorBT Pro](https://vectorbt.pro) for backtesting — a vectorized engine that runs array-based simulations across full price histories. No event loops, no bar-by-bar iteration.

### GitHub Authentication

VBT Pro installs from a private GitHub repository. You need a GitHub Personal Access Token:

1. Go to [github.com/settings/tokens](https://github.com/settings/tokens)
2. Click **Generate new token (classic)**
3. Select the `repo` scope
4. Copy the token

Add it to your `.env` file:

```
GITHUB_TOKEN=ghp_your_token_here
```

Then install and run:

```bash
uv sync
uv run python research_agent/agent.py
```

Then describe your strategy:

> "Develop an intraday statistical arbitrage strategy between uranium mining stocks."

## How It Works

The system orchestrates a 7-phase pipeline:

1. **Research** - 3 parallel researchers search academic papers, web resources, and code repositories
2. **Synthesize** - Combines findings into a unified document with recommended parameters and reference benchmarks (`4_synthesis.md`)
3. **Plan Backtest** - Creates VBT Pro implementation plan; the planner picks the methodology per strategy
4. **Develop Backtest** - Writes VBT Pro backtest code using the plan's Final Parameters
5. **Test Backtest** - Executes the backtest, fixes runtime errors, reports `pf.stats()` + benchmark `pf_bench.stats()`, and flags drastic deviations from synthesis benchmarks (capped iteration budget)
6. **Plan IB** - Creates IB_insync translation plan using the backtest report's Final Parameters
7. **Implement IB** - Writes production-ready live trading code with those parameters

## Slash Commands

| Command | Description |
|---------|-------------|
| `/develop-strategy <description>` | Run full pipeline from research to IB implementation |
| `/research-strategy <description>` | Research only (stops after synthesis) |
| `/plan-backtest <strategy>` | Create VBT Pro implementation plan |
| `/develop-backtest <strategy>` | Write VBT Pro backtest code |
| `/test-backtest <strategy>` | Execute and validate backtest |
| `/plan-ib <strategy>` | Create IB_insync translation plan |
| `/implement-ib <strategy>` | Write IB_insync live trading code |

## Output Structure

All strategy files are organized under `research_agent/files/{strategy_name}/`:

```
research_agent/files/
└── momentum_factor_strategy/
    ├── 1_academic.md
    ├── 2_web.md
    ├── 3_code.md
    ├── 4_synthesis.md
    ├── 5_backtest_plan.md
    ├── 6_backtest_report.md
    ├── 7_ib_plan.md
    └── implementations/
        ├── momentum_factor_strategy_backtest.py
        └── momentum_factor_strategy_ib.py
```

## Running the IB Strategy

```bash
# Paper trading (default) - port 7497
uv run python research_agent/files/{strategy_name}/implementations/{strategy_name}_ib.py

# Live trading (real money) - port 7496
uv run python research_agent/files/{strategy_name}/implementations/{strategy_name}_ib.py --live
```

**WARNING**: Live mode trades real money. Always test in paper mode first.

## Installation Options

```bash
uv sync                    # Base
uv sync --extra backtest   # + VectorBT Pro
uv sync --extra live       # + IB_insync
uv sync --extra dev        # + Black, isort
uv sync --extra all        # Everything
```

## Safety Features

1. **Paper trading is always the default** - Live trading requires explicit `--live` flag
2. **Backtest must run cleanly** - IB implementation only proceeds if the backtest script produced a clean run within the tester's budget
3. **Capped debug iteration budget** - Prevents infinite loops during testing
4. **Live-mode warning banner** - Printed to stdout when running with `--live`
