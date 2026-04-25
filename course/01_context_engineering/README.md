# Module 1: Context Engineering

Add project context (CLAUDE.md) to the 4-agent pipeline so agents produce correct VBT Pro code on the first try.

## What You'll Build

The same 4-agent system from Module 0, enhanced with:
- **CLAUDE.md** — Project conventions, file structure, code style injected into the lead agent prompt
- **load_claude_md()** — Helper function that reads and injects project context at runtime

## What Changed from Module 0

- Added `CLAUDE.md` with VBT Pro conventions, imports, and file layout
- `agent.py` loads `CLAUDE.md` and appends it to the lead agent's system prompt inside `<project_context>` tags
- The lead agent prompt now references project context for VBT Pro conventions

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

Module 2 adds skills (reusable domain knowledge documents) that give agents deep expertise in VBT Pro and strategy research.
