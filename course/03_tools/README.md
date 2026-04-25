# Module 3: Tool Scoping

Scope what each agent can do by configuring restricted tool sets per agent.

## What's New

- Each agent gets ONLY the tools it needs
- Research agent: WebSearch + WebFetch + Write + Skill (no Bash, no Read)
- Backtest agent: Read + Write + Bash + Skill (no WebSearch)
- Live code agent: Read + Write (no Bash, no WebSearch, no Skill)
- Lead agent: Task only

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

Module 4 adds a validation agent that catches the bugs that cost money.
