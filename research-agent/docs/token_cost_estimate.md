# Research-Agent Token Consumption & Cost Estimate

## Scope

Single end-to-end pipeline run of `research_agent/agent.py` from one user prompt
(e.g., "Develop an intraday statistical arbitrage strategy between uranium mining stocks")
to final IB live-trading script. Pipeline stages and model assignments come from
`research_agent/agent.py`; per-stage behavior comes from `research_agent/prompts/*.md`;
empirical tool-call counts come from `logs/session_20260511_162116/tool_calls.jsonl`
and artifact sizes from `research_agent/files/{strategy_name}/`.

## Pipeline and model assignment (per agent.py)

| # | Stage | Subagent | Model | Reason for model choice |
|---|-------|----------|-------|--------|
| 1a | Research | academic-researcher | sonnet | Throughput on web search |
| 1b | Research | web-researcher | sonnet | Throughput on web search |
| 1c | Research | code-researcher | sonnet | Throughput on web search |
| 2 | Synthesize | research-synthesizer | opus | Reasoning across 3 reports |
| 3 | Plan backtest | backtest-planner | opus | Design decisions, API mapping |
| 4 | Develop backtest | backtest-developer | sonnet | Mechanical code-gen |
| 5 | Test backtest | backtest-tester | opus | Multi-iter debug, judgment |
| 6 | Plan IB | implementation-planner | sonnet | Faithful translation, no design |
| 7 | Implement IB | strategy-implementer | sonnet | Mechanical code-gen |
| — | Orchestrator | lead-agent | sonnet | Dispatch only, Task tool exclusively |

Researchers 1a/1b/1c run in parallel (one Task response, 3 calls). Everything
downstream is sequential. The lead agent itself does no research, code, or
writing; it only delegates.

## Estimation method

Each subagent's API cost is driven by four quantities:

- `sys_in` — system prompt (subagent prompt file + SDK base scaffolding ~1500 tok)
- `tool_in_per_loop` — tool-call inputs the model emits (queries, file paths)
- `tool_result_per_loop` — tool-call outputs returned to the model (search snippets,
  file contents, run logs, skill files)
- `loops` — number of LLM turns inside the subagent. Each turn replays the full
  prior context, so input tokens **compound** with loop count.

Tokens-per-char ratios: 4 ch/tok for English prose, ~3.5 ch/tok for code and
markdown tables. Artifact sizes (chars) measured across three completed runs
(`etf_sector_momentum_strategy`, `rsi_sector_rotation`, `uranium_mining_stat_arb`)
and divided by 3.5–4 to convert to output tokens.

Empirical tool counts from `session_20260511_162116`:

| Subagent | Tool calls observed |
|----------|---------------------|
| academic-researcher | 14 (9 search + 3 fetch + 1 task + 1 write) |
| web-researcher | 3 (mostly bot-walled) |
| code-researcher | 10 (5 search + 4 fetch + 1 write) |
| research-synthesizer | 4 (3 read + 1 write) |
| backtest-planner | 5 (3 read + 1 skill + 1 write) |
| backtest-developer | 4 (1 read + 2 skill + 1 write) |
| backtest-tester | 10 (3 read + 6 bash + 1 write) |
| implementation-planner | 5 (3 read + 1 skill + 1 write) |
| strategy-implementer | 3 (2 read + 1 write) |

Pricing (per 1M tokens, USD):

| Model | Input | Output |
|-------|------:|------:|
| Sonnet 4.x | $3.00 | $15.00 |
| Opus 4.x | $15.00 | $75.00 |

Cache reads and batch discounts not applied. This represents the on-demand
list-price cost.

## Central estimate (per-agent breakdown, single run)

| Agent | Model | Loops | Input tokens | Output tokens | Cost |
|-------|-------|------:|-------------:|--------------:|------:|
| academic-researcher | sonnet | 10 | 135,600 | 2,885 | $0.45 |
| web-researcher | sonnet | 7 | 69,020 | 3,000 | $0.25 |
| code-researcher | sonnet | 10 | 147,800 | 2,014 | $0.47 |
| research-synthesizer | opus | 4 | 27,960 | 4,685 | $0.77 |
| backtest-planner | opus | 5 | 49,950 | 5,257 | $1.14 |
| backtest-developer | sonnet | 4 | 40,224 | 1,542 | $0.14 |
| backtest-tester | opus | 10 | 223,600 | 2,497 | $3.54 |
| implementation-planner | sonnet | 5 | 49,500 | 8,314 | $0.27 |
| strategy-implementer | sonnet | 3 | 20,760 | 3,657 | $0.12 |
| lead-agent (orchestrator) | sonnet | 10 | 60,600 | 4,000 | $0.24 |
| **TOTAL** | | | **825,000** | **37,900** | **$7.41** |

Sonnet share: 523k input + 25k output = **$1.95**.
Opus share: 302k input + 12k output = **$5.46**.

Opus drives 74% of total cost on 37% of input tokens — concentrated in
`backtest-tester` and `backtest-planner`. `backtest-tester` alone is **$3.54
per run (48% of total)** because it iterates Bash → tail-log → fix → re-run up
to six times, each loop appending a ~6k-token log tail to compounding context.

## Sensitivity bands

| Scenario | Trigger | Input tokens | Output tokens | Cost/run |
|----------|---------|-------------:|--------------:|--------:|
| Low | Backtest runs clean on first try, researchers stop at 3 sources, no bot-walls | 577,500 | 30,300 | **$5.32** |
| Central | Average behavior observed in session logs | 825,000 | 37,900 | **$7.41** |
| High | Tester hits 6-run cap, every researcher exhausts caps, one re-plan | 1,320,000 | 49,200 | **$11.46** |

## Cost-reduction levers

1. **Prompt caching** on subagent system prompts (each subagent's prompt is
   3–7k chars and replayed every loop). At list-price ratios this would cut
   Opus costs ~30–40% — the largest single saving.
2. **Demote `backtest-tester` to sonnet with opus fallback** when first run errors
   out twice. Would drop tester cost ~70% in clean-run cases.
3. **Cap researcher loops at 3 WebSearch calls** instead of 5. Empirically
   web-researcher already stops at 3; tightening the cap across all three
   researchers saves ~$0.30/run.
4. **Skip skill reloads in `backtest-developer`** when planner output already
   names the API surface. Saves ~5k input tokens.

## Caveats and confidence

- Tool-call results (web snippets, log tails) are estimated, not measured. A
  WebSearch return can range 500–4000 tokens; log tails 2k–8k tokens. These
  drive most of the variance.
- The 6-run tester budget is a hard cap. If a strategy is poorly specified and
  the script never runs cleanly, total cost stays close to the High band but
  no IB code is produced.
- Estimates do not include cached-token discounts, which the Anthropic API
  applies automatically when system prompts are reused in close succession.
  Real costs in production runs typically come in 15–25% below list price.

## Slide-ready summary (one-line each)

- **Pipeline**: 9 specialist subagents + 1 orchestrator, 6 sonnet + 3 opus.
- **Tokens per run**: ~825k input, ~38k output (central case).
- **Cost per run**: **~$7.41**, range $5.32 (best case) to $11.46 (worst case).
- **Opus drives 74% of cost** on 37% of tokens — concentrated in backtest-tester ($3.54) and backtest-planner ($1.14).
- **Biggest lever**: prompt caching + demoting backtest-tester to sonnet would cut cost by ~50%.
