---
name: strategy-research
description: Research trading strategies and produce structured specifications that implementation agents can turn into runnable code. Use whenever the task is to investigate a strategy — translate a vague request into a concrete spec, find authoritative sources (papers, books, code repos, established blogs), extract entry/exit rules and parameters, evaluate evidence quality, surface overfitting risks, and produce an output that downstream agents (vectorbt-pro, ib_insync, etc.) consume directly. Trigger on requests like "research a momentum strategy", "find a mean reversion approach for crypto", "what are good options overlay strategies", "look into pairs trading for ETFs", or any handoff where someone describes a strategy intent that needs to be turned into a researched, implementation-ready spec. Do NOT use for backtesting or live trading itself — that's the implementation agents' job, fed by this skill's output.
---

# Strategy Research

This skill produces an implementation-ready specification of a trading strategy from a research request. The spec is the handoff to downstream agents (typically `vectorbt-pro` for backtesting, `ib_insync` for live execution) — anything ambiguous or missing here becomes a bug in their code.

## Where this fits in the pipeline

```
User request           Research agent         Strategy Spec       Implementation agent
─────────────          ──────────────         ─────────────       ────────────────────
"I want a              (this skill)            structured           (vectorbt-pro
momentum               disambiguate            markdown             or ib_insync)
strategy on            search                  document with        produces runnable
US equities"           evaluate                params, data         backtest or live
                       triangulate             needs, perf          trading code
                       robustness check        benchmarks
```

The research agent's job is to:

1. Resolve ambiguity in the request (which momentum? what universe? what frequency?)
2. Find authoritative sources for the resolved strategy
3. Extract concrete parameters and decision rules
4. Surface caveats, known failure modes, and overfitting risks
5. Produce a structured spec the implementation agent can compile into code

The research agent does NOT write backtest code, run backtests, or place orders. It produces a written specification.

## The flow

For every research request, follow this order. Skip a step only when it's already resolved.

### Step 1 — Disambiguate before searching

User requests are usually ambiguous in 4-6 dimensions:

| Dimension | Examples |
|---|---|
| Universe | US equities, ETFs, FX majors, futures, crypto, options on a single name |
| Timeframe | tick, intraday (1m/5m/1h), daily, weekly |
| Direction | long-only, short-only, long/short, market-neutral |
| Capital scale | retail (<$100K), institutional ($10M+) — affects friction sensitivity |
| Holding period | hours, days, weeks, months |
| Strategy specificity | "momentum" can be cross-sectional, time-series, dual, residual, intraday |

Resolve only what's blocking. If the user says "12-1 momentum on the S&P 500", most dimensions are pinned — research. If they say "I want something profitable", you must ask. See "When to ask vs. research" below.

### Step 2 — Identify the strategy class

Classify the resolved request into a canonical type (see `references/strategy_taxonomy.md` for the full catalog):

- **Momentum**: time-series, cross-sectional, dual, residual
- **Mean reversion**: pairs/cointegration, statistical arbitrage, single-asset oscillator
- **Factor**: value, quality, low-vol, profitability, investment
- **Carry**: FX, futures, options (variance risk premium)
- **Volatility**: vol targeting, vol selling, vol carry
- **Options overlay**: covered call, collar, put-write, protective put, ratio spread
- **Event-driven**: earnings drift (PEAD), index rebalance, M&A arb
- **Trend following**: CTA-style multi-timeframe trend
- **ML-driven**: feature-engineered signals, deep learning, RL

Knowing the class determines:
- Which authoritative sources to search (Antonacci for dual momentum, AQR for factors, Gatev for pairs)
- What benchmark performance to expect (e.g., factor strategies → 0.3-0.7 Sharpe; CTAs → 0.5-1.0 Sharpe)
- Which implementation pattern fits (see "Implementation handoff" below)

### Step 3 — Search authoritative sources first

Source quality descends down this list — always try to find a higher-tier source before settling for a lower one:

1. **Primary academic**: SSRN working papers, peer-reviewed journals (JF, JFE, RFS, JFQA), institutional research from quant firms (AQR, Two Sigma, Renaissance — when published)
2. **Practitioner books with reproducible methodology**: Chan, Carver, Bouchaud, Lopez de Prado, Antonacci, Hull
3. **Reputable practitioner blogs**: AQR Insights, Two Sigma Factor Lens, Newfound Research, EconomPic, Robot Wealth, Quantpedia
4. **Open-source implementations with backtest results**: GitHub repos with stars (>100), recent commits (<1 year), and runnable examples
5. **Tutorials, Medium, YouTube**: useful for implementation hints, NEVER as the primary parameter source

Always try to find the *original* source. Most blog posts and YouTube videos cite a paper or book — go to that paper or book and use its parameters.

See `references/source_evaluation.md` for source-by-strategy matching and a list of specific high-quality venues per strategy type.

### Step 4 — Triangulate parameters across sources

Strategies are described with slight variations across sources (lookback windows, thresholds, rebalance frequency). Build a parameter table from at least 2-3 sources, then pick:

1. The original author's parameters as the base case
2. Any post-publication updates from the original author
3. Note disagreements explicitly in the spec — don't quietly compromise

Disagreement is itself information: a strategy whose published parameters survive being re-tested by 5 independent practitioners is far more robust than one with one citation.

### Step 5 — Run the robustness checklist

Before delivering the spec, walk through `references/red_flags.md`:

- Backtest period chosen post-hoc (data-mined favorable window)?
- In-sample / out-of-sample split stated?
- Universe avoids survivorship bias (uses point-in-time constituents)?
- Look-ahead leaks (reporting lags ignored, future-adjusted prices, fundamental data without PIT)?
- Strategy published >5 years ago and re-validated since?
- Transaction costs realistic for the user's capital scale?
- Crowded trade indicators (well-known + heavily discussed → likely arbitraged out)?

Surface every yellow/red flag in the spec. The implementation agent and the user need to know.

### Step 6 — Produce the output spec

Use the canonical schema in the next section. This is the contract with the implementation agent.

## Output spec — canonical schema

This template is mandatory. Every field needs a value or an explicit `unknown` / `not specified` / `n/a`. The implementation agent reads this mechanically.

```markdown
# Strategy Spec: <name>

## Summary
<2-3 sentence plain-English description: what the strategy does and why it's expected to work (the economic intuition, not just the math)>

## Classification
- **Type**: <momentum / mean reversion / factor / etc.>
- **Direction**: <long-only / short-only / long/short / market-neutral>
- **Holding period**: <intraday / days / weeks / months>
- **Implementation pattern**: <signal-based / order-based / target weights / allocation>

## Universe
- **Asset class**: <US equities / FX majors / crypto / etc.>
- **Specific tickers or filter rule**: <e.g., S&P 500 constituents at each rebalance, or top 100 US ETFs by ADV>
- **Selection date / rebalance frequency**: <if dynamic universe>
- **Exclusions**: <e.g., financials, leveraged ETFs, sub-$5 stocks, ADRs>

## Data requirements
- **Frequency**: <1m / 5m / 1h / 1d / 1w>
- **Fields**: <OHLCV / OHLC + adjusted close / fundamentals / options chain / borrow rates>
- **History needed for warm-up**: <e.g., 252 trading days for 12-month lookback>
- **Special data**: <PIT fundamentals, alt data, options IV surface, vendor APIs, etc.>
- **Data source notes**: <where the original used data from, what's free vs. paid>

## Entry / signal logic
<Pseudocode or precise English. Must be unambiguous — the implementation agent should be able to translate this directly to vectorbt-pro signals or to a custom optimize_func.>

```
example pseudocode:
for each rebalance date t:
    rank universe by past 12-1 month total return
    top quintile = long
    bottom quintile = short (or cash if long-only)
    equal weight within sleeve
    hold until next rebalance
```

## Exit / sizing logic
- **Position sizing**: <equal weight / vol target / Kelly / fixed dollar / fractional Kelly>
- **Stops**: <hard stop at X% / trailing / time-based / none>
- **Take profit**: <target / none>
- **Rebalance frequency**: <daily / weekly / monthly / event-driven>

## Parameters
| Parameter | Value | Source justification |
|---|---|---|
| Lookback | 252 days | Antonacci 2014 |
| Skip period | 21 days | Jegadeesh-Titman 1993 standard |
| Top-N | 5 | Antonacci 2014 (top quintile of 12-asset universe = top 2-3) |

## Performance benchmark (from sources)
| Metric | Reported | Period | Source |
|---|---|---|---|
| CAGR | 14.5% | 1974–2013 | Antonacci 2014 |
| Sharpe | 0.82 | 1974–2013 | Antonacci 2014 |
| Max drawdown | -22% | 1974–2013 | Antonacci 2014 |
| Hit rate | 58% monthly | 1974–2013 | Antonacci 2014 |

## Caveats and known issues
- <e.g., "Performance decayed substantially post-2010, see Asness 2017">
- <e.g., "Original used non-PIT fundamentals — implementation must use PIT to avoid look-ahead">
- <e.g., "Transaction cost sensitivity: original assumed 0bp, realistic retail is 5-10bp/side">
- <e.g., "Strategy is widely known and discussed (>1000 GitHub repos) — likely partially arbitraged">

## Sources
1. Antonacci, G. (2014). *Dual Momentum Investing.* McGraw-Hill. [original]
2. Antonacci, G. (2017). "Risk Premia Harvesting Through Dual Momentum." *Journal of Management & Entrepreneurship.* SSRN: 2042750
3. Faber, M. (2015). "Global Asset Allocation." [derivative, validates parameters]
4. <github.com/...> — Python implementation, 1.2k stars, last commit 2024-08

## Implementation handoff
- **Recommended pattern**: target weights (vectorbt-pro `from_orders` with `size_type="targetpercent"`)
- **Why this pattern**: discrete weights at monthly rebalance, multiple assets, targetpercent matches naturally
- **Key implementation gotchas**:
  - Use `entries.shift(1)` or `from_ago=1` to avoid look-ahead from same-bar close
  - Set `call_seq="auto"` to handle sells-before-buys on rebalance days
  - Compute the ranking using `close.shift(1)` to avoid using bar-t info to trade at bar-t close
- **Suggested benchmark to beat**: 60/40 SPY/AGG over the same period

## Confidence
HIGH / MEDIUM / LOW — <one-sentence justification>

Confidence rubric:
- HIGH: original paper found and read; ≥3 independent sources confirm parameters; OOS validation post-publication; no major red flags
- MEDIUM: 1-2 sources; original source unclear or paywalled; some red flags but explained
- LOW: derivative sources only; conflicting parameters; multiple unresolved red flags
```

## Implementation pattern mapping

When you fill in "Implementation pattern" in the spec, use these mappings to vectorbt-pro's four patterns:

| Strategy class | vbt pattern | Why |
|---|---|---|
| MA crossover, RSI threshold, breakout, dual momentum filter | from_signals | Boolean entry/exit fits naturally |
| Dollar-cost averaging, custom sizing, event-driven | from_orders | Direct order control |
| Top-N momentum, equal-weight rebalance, factor portfolios | target weights | Discrete weights at rebalance dates |
| Mean-variance, risk parity, HRP, Black-Litterman | allocation (PortfolioOptimizer) | Continuous optimizer-driven weights |

For live execution (ib_insync), recommend:
- **Discretionary entry/exit logic** → bracket orders (entry limit + TP + SL wired with correct transmit flags)
- **Portfolio rebalancing** → target-weight rebalance computed offline, sent as `targetpercent` orders or as a sequence of market/limit orders with `call_seq="auto"`
- **Event-driven, low-frequency** → event handlers on `pendingTickersEvent` or `barUpdateEvent` with deferred order placement

## When to ask vs. research broadly

**Ask the user when:**
- The universe is genuinely undefined ("trade something profitable")
- The capital scale changes the answer dramatically (retail vs. institutional)
- Multiple plausible strategies match the request equally well AND the user's preference would materially change the answer
- Required data isn't accessible without budget commitment (paid alt data, options chain providers)
- The user references a specific paper/book by name that you can't locate

**Don't ask when:**
- The strategy is well-defined enough to research and present
- You can produce 2-3 alternative specs and let the user pick
- The user's intent is clear from context (existing portfolio, capital base, prior chats)

When in doubt, lean toward delivering a draft spec with explicit assumptions stated up front, rather than asking question after question. Implementation agents can iterate; users get tired of being interviewed.

If you do ask, ask one focused question at a time, and offer 2-4 specific options rather than open-ended prompts.

## Synthesis when sources conflict

When sources report different numbers for the same parameter or metric:

- **Original author beats derivative writers**. If Antonacci says 12-1 lookback and a Medium post says 10-1, use 12-1.
- **Recent OOS results beat in-sample results**. If a 1993 paper reports Sharpe 1.2 and a 2018 replication shows 0.4 OOS, report both, lead with the OOS.
- **Realistic friction beats academic friction**. If a paper assumes zero costs and a practitioner re-test uses 10bp, surface the practitioner result for the user's actual capital scale.
- **Multiple replications outweigh a single original claim**. A strategy with one impressive paper and three failed replications is reportable as low-confidence.

Never silently average conflicting numbers. Report the disagreement explicitly.

## Common research mistakes to avoid

1. **Stopping at the first plausible-looking blog post.** Always try to climb the source hierarchy.
2. **Citing performance numbers without the period.** "Sharpe of 1.5" without "1990-2010, US equities only" is meaningless.
3. **Treating in-sample and out-of-sample numbers as comparable.** They're not. Label which is which.
4. **Glossing over implementation details that change the result.** Whether you rank using `close[t]` or `close[t-1]` can flip a strategy's Sharpe sign.
5. **Reporting strategy as "robust" because the original author backtested 40 years.** Many 1990s papers used 1970-1990 data; what matters is post-publication performance.
6. **Ignoring transaction costs because the source did.** Always note the cost assumption and flag if unrealistic.
7. **Failing to specify universe construction time.** "S&P 500" today vs. point-in-time matters enormously.
8. **Recommending strategies the user can't actually trade.** A retail user with $10K shouldn't be handed a market-neutral L/S strategy with 100 names and 0.5% turnover.

## Reference files

- `references/strategy_taxonomy.md` — detailed catalog of strategy types, canonical sources per type, expected performance ranges, implementation pattern mappings
- `references/source_evaluation.md` — source quality hierarchy, named authoritative venues per strategy class, red-flag publishers
- `references/red_flags.md` — full robustness checklist, overfitting smell tests, look-ahead detection, survivorship bias indicators, capacity constraints
- `references/query_patterns.md` — search query cookbook organized by strategy class and research intent (find original source, find code, find OOS results, find critiques)
