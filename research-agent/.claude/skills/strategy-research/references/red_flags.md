# Red Flags & Robustness Checks — Reference

Before delivering a strategy spec, walk through this checklist. Surface every yellow/red flag explicitly in the spec's "Caveats" section. The implementation agent and the user need to know what they're getting into.

A strategy that fails several of these checks is not necessarily unusable — it just needs the failures documented so the user can decide whether to trust the published performance, adjust expectations, or pass on the strategy entirely.

## Backtest period red flags

### Post-hoc period selection

Did the author choose the backtest period after seeing results?

- **Yellow**: paper uses "1990-2019" with no justification — possibly chosen because results look good
- **Red**: paper starts at 1995 to exclude the 1987 crash that would have killed the strategy
- **Green**: paper covers full available history (e.g., "1926-2020 using CRSP from inception")

Check by reading the methodology section. If the author justifies the start date with anything other than "data availability," it's potentially data-mined.

### In-sample / out-of-sample split

Is there an explicit OOS test?

- **Yellow**: results reported on full sample with no holdout
- **Red**: parameter tuning happens on the same data used to report results
- **Green**: paper trains on early period, reports on later period; OR paper is old enough that post-publication years are themselves OOS

For a strategy published in 2010, performance from 2010-present is true OOS — check that separately even if the original paper didn't.

### Single-period reporting

A single Sharpe ratio over 30 years can hide a strategy that worked in 5 years and lost money in the other 25.

- **Yellow**: only aggregate metrics reported
- **Green**: rolling 5-year Sharpe / decade-by-decade tables / drawdown distribution

Always look for periodic decomposition. Lopez de Prado's "Deflated Sharpe Ratio" addresses this rigorously.

## Universe construction red flags

### Survivorship bias

Was the universe defined using current constituents instead of point-in-time?

- **Red**: "We backtest the current S&P 500 from 1990" — biases up by 1-3% annual return
- **Red**: "We use stocks from Yahoo Finance" — Yahoo doesn't include delisted stocks
- **Green**: "We use CRSP point-in-time database including delisted stocks"

For ETFs and futures, survivorship matters less but isn't zero (delisted ETFs, expired futures contracts).

### Look-ahead in universe selection

Did the universe selection use information unavailable at the time?

- **Red**: "We trade the current Russell 2000" — index membership changes annually
- **Red**: "We exclude stocks that later went bankrupt"
- **Green**: "We use the Russell 2000 constituents as of the rebalance date"

### Liquidity filter mismatched to capital scale

If the original used $1B-tradable names and the user has $100K, the spec applies. If the original used penny stocks and the user is institutional, the strategy is not deployable at scale.

- **Yellow**: paper uses microcaps that wouldn't trade $1M without moving the price
- **Green**: paper explicitly discusses capacity (typical AQR papers)

## Look-ahead bias red flags

### Same-bar information leakage

Using bar-t close to make a decision that trades at bar-t close is look-ahead.

- **Red**: signal computed from `close[t]`, trade executed at `close[t]`
- **Green**: signal computed from `close[t-1]`, trade executed at `close[t]`; OR signal at `close[t]`, trade at `open[t+1]`

Always verify which convention the paper uses. Many academic papers are silent on this and the implementation matters enormously. Specify it explicitly in the spec.

### Adjusted price data

Adjusted (split- and dividend-adjusted) prices are *retroactively* adjusted as new corporate actions occur. Using today's adjusted history to build features is look-ahead.

- **Red**: building a momentum signal on Yahoo Finance "Adj Close" — this includes future dividends
- **Yellow**: using Bloomberg's `PX_LAST_BACKADJ` field — same problem
- **Green**: using point-in-time price + corporate action database; or using CRSP unadjusted with adjustments computed forward

For most retail strategies on liquid US equities the impact is small; for dividend-aristocrat strategies it's enormous.

### Non-PIT fundamentals

Fundamental data (earnings, balance sheet) is often restated. Using restated values to backtest is look-ahead.

- **Red**: Compustat without `RDQ` (report date) timestamps, or using the most recent revision
- **Green**: Compustat point-in-time / Sharadar SF1 PIT mode / Capital IQ point-in-time database

For value strategies, factor strategies, and PEAD, this is a primary source of look-ahead.

### Reporting lag ignored

Even with PIT data, fundamentals aren't tradeable for 60-90 days after the period end (10-Q delay).

- **Red**: portfolio rebalances on June 30 using Q2 financials reported August 15
- **Green**: rebalances on August 15+ using only data published by then

## Transaction cost red flags

### Zero or unrealistic cost assumptions

- **Red**: "We assume zero transaction costs" — defensible only for very low-turnover strategies
- **Yellow**: "We assume 10bp round-trip" — reasonable for institutional, optimistic for retail
- **Green**: cost model varies by spread, market impact (sqrt rule), and capital deployed

Realistic retail cost assumptions:
- Liquid US equity: 1-3bp per side commission, 1-5bp spread cost = ~5-15bp round-trip
- Liquid ETF: similar
- Liquid futures: $1-3 per contract per side
- US single-name options: $0.65/contract + 5-15c bid-ask
- Less liquid: easily 50-200bp round-trip

A strategy with reported Sharpe 1.5 at zero cost can become Sharpe 0.5 at realistic retail cost. Always note the cost gap.

### Slippage ignored

Limit orders may not fill; market orders pay the spread plus impact. Strategies with frequent rebalancing or trading at market open are especially vulnerable.

- **Red**: strategy assumes execution at midpoint or at bar close
- **Green**: strategy assumes worse-of (sells at bid, buys at ask) plus impact model

### Borrow costs ignored (long-short)

Short-selling costs vary from 0.25%/year (easy borrows) to 50%+/year (hard-to-borrow). Long-short equity strategies often ignore this.

- **Red**: 130/30 strategy assumes free shorting
- **Yellow**: assumes 50bp/year average borrow cost
- **Green**: borrow cost varies by name with hard-to-borrow flagged

## Post-publication decay

Most published anomalies decay after publication as arbitrageurs trade them. Check whether the strategy has been re-tested OOS:

- **McLean, Pontiff (2016)** showed average factor decay of ~50% post-publication
- **Hou, Xue, Zhang (2020)** failed to replicate the majority of 452 published anomalies

For any pre-2010 strategy, ask:
- Has anyone published an OOS extension?
- What's the post-publication Sharpe?
- If post-publication is materially worse, lead the spec with that.

Common decay patterns:
- Cross-sectional momentum: still alive but lower Sharpe (0.4 vs original 0.8)
- Pairs trading: largely dead in liquid US equities since 2003
- PEAD: decayed but not dead
- BAB: decayed in equities, alive in other asset classes
- Value (HML): heavily debated; may be cyclical rather than permanently impaired

## Capacity and crowding

A strategy that works at $10M may not work at $1B (or even $100M). Conversely, a strategy that works at $100M may be impossible to run at $10K because the universe is too thin.

- **Yellow**: paper doesn't discuss capacity
- **Red**: strategy trades 100s of names at high turnover — likely capacity-constrained at small scale
- **Green**: paper estimates capacity (e.g., AQR's "Trading Costs" 2018)

For the user's specific capital scale, ask: can they actually fill the trades at the prices the paper assumed?

## Statistical red flags

### Multiple testing / data snooping

If the author tested 100 lookback windows and reported the best one, the reported Sharpe is inflated.

- **Red**: parameters chosen by grid search with no holdout; "we tested many parameters and 12-month worked best"
- **Yellow**: parameters chosen by economic intuition without explicit search
- **Green**: parameters chosen ex ante from prior literature (e.g., "we use 12-1 as in Jegadeesh-Titman 1993")

Lopez de Prado's "Probability of Backtest Overfitting" and "Deflated Sharpe Ratio" formalize this.

### t-stat hacking

A reported t-stat of 2.0 looks significant, but if the author tested 20 strategies and reported the one that hit 2.0, the true type-I error rate is much higher. Harvey-Liu-Zhu (2016) suggests requiring t-stat >3 for new factors.

### Sharpe ratio vs return distribution

Sharpe ratio assumes normal-ish returns. Strategies with negative skew (vol selling, short gamma) or heavy tails (carry trades) can show high Sharpe in calm regimes and catastrophic returns in stress.

- **Red**: short-vol strategy reports Sharpe 2.0 over 2010-2017 — almost certainly hides 2018 XIV-style risk
- **Green**: paper shows returns distribution, max single-day loss, tail metrics

## Implementation feasibility checks

### Data feasibility

Can the user actually obtain the required data?
- Free: Yahoo Finance, FRED, Quandl, CBOE indices for benchmarking
- Cheap (<$100/mo): Polygon.io, Tiingo, Alpha Vantage, IEX Cloud
- Mid ($100-1000/mo): Sharadar, Norgate Data, EOD Historical Data, Quandl premium
- Expensive ($1k+): Bloomberg, Refinitiv, Compustat, OptionMetrics, ICE
- Specialty: PIT fundamentals, news sentiment, alt data — usually $5-50K/year

Flag if the strategy requires data the user can't access.

### Execution feasibility

- Can the user trade the universe at their broker?
- Do they have margin / shorting privileges?
- Does the strategy assume futures access? Options? International?
- Borrow availability for shorts?

### Rebalance frequency feasibility

- Daily rebalance with 100 names = 25,000 trades/year — commission and tax-prohibitive for retail
- Monthly rebalance is the typical sweet spot for retail
- Anything intraday requires real-time data and execution infrastructure

## Red flag → action mapping

| Red flag | What to do |
|---|---|
| Post-hoc period | Adjust expected Sharpe down 30-50%; recommend OOS validation |
| Survivorship bias | Adjust expected return down 1-3%/year |
| Look-ahead (price) | Specify shift convention explicitly in spec; rerun in mind |
| Look-ahead (fundamentals) | Recommend PIT data source; flag as critical |
| Zero costs | Add realistic cost estimate to spec; reduce expected Sharpe accordingly |
| Multiple testing | Apply deflated Sharpe heuristic (divide by 1.3-1.5); recommend OOS test |
| Post-publication decay | Lead spec with post-publication results, not original |
| Capacity issue | Flag the user's capital scale; recommend smaller-universe variant |
| Data infeasibility | Flag prominently in spec; suggest alternative strategy if user can't access data |

## When to recommend NOT pursuing the strategy

Be willing to deliver a "this strategy is not recommended" verdict when:

- All tier-1 sources show post-publication decay to near-zero
- The data requirements exceed what the user can access
- The capacity is mismatched to the user's capital scale by 100x or more
- The strategy depends on a single unrepeated published result with multiple red flags
- Realistic transaction costs eat the entire reported edge

A research agent that occasionally says "don't trade this" is more useful than one that always finds something to recommend.
