# Module 6: Hooks and Observability

Add lifecycle hooks for observability — log every tool call, track agent progress, write complete transcripts.

## What's New

- **SubagentTracker** hooking into PreToolUse and PostToolUse events
- Automatic logging to transcript.txt and tool_calls.jsonl
- Real-time progress tracking: which agent, what tools, how long
- utils/ directory with transcript.py, subagent_tracker.py, message_handler.py

## Agents (8 total)

Same 8 agents as Module 5:

1. **Lead Agent** — Orchestrates pipeline, spawns researchers in parallel
2. **Academic Researcher** — SSRN, arXiv, journals
3. **Web Researcher** — Blogs, forums, QuantConnect
4. **Code Researcher** — GitHub, Kaggle
5. **Research Synthesizer** — Combines findings into strategy spec
6. **Backtest Developer** — Writes VBT Pro code
7. **Backtest Tester** — Validates against benchmarks
8. **Live Code Generator** — Translates to IB_insync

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

Session logs saved to `logs/session_{timestamp}/`

## Output Files

After each session:

**transcript.txt**
```
You: Find a momentum-based trading strategy
[Spawning ACADEMIC-RESEARCHER-1: Search academic papers on momentum]
[ACADEMIC-RESEARCHER-1] -> WebSearch
[Synthesizing 15 papers into unified strategy...]
...
```

**tool_calls.jsonl**
```json
{"event": "tool_call_start", "timestamp": "2024-...", "agent_id": "ACADEMIC-RESEARCHER-1", "tool_name": "WebSearch"}
{"event": "tool_call_complete", "timestamp": "2024-...", "agent_id": "ACADEMIC-RESEARCHER-1", "tool_name": "WebSearch", "success": true}
...
```

## What's Next

Module 7 adds implementation agents for VBT Pro backtest to IB_insync translation.
