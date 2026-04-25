# Query Patterns — Reference

Search query cookbook organized by research intent. Use to find the right sources fast — most research time is wasted on poor queries that return derivative or irrelevant results.

## Mental model

Every research task has 3-5 phases. Each phase has its own query intent:

1. **Identify** — what is this strategy actually called in the literature?
2. **Locate the original** — find the paper, book, or index methodology that introduced it
3. **Triangulate parameters** — find 2-3 sources that confirm or refine the parameters
4. **Find OOS / critique** — has it survived since publication? Has anyone debunked it?
5. **Find code** — open-source implementations to cross-check interpretation

Match queries to the phase. A query that's perfect for phase 5 (code) will fail on phase 1 (identify).

## Phase 1: Identify the canonical name

When the user describes a strategy in their own words, you need to find what the literature calls it.

| User's wording | Try queries |
|---|---|
| "buying winners and selling losers" | `cross-sectional momentum`, `Jegadeesh Titman` |
| "trend following" | `time series momentum`, `TSMOM`, `trend following systematic` |
| "buy strong markets sell weak markets" | `dual momentum Antonacci`, `relative strength absolute` |
| "buy when oversold sell when overbought" | `mean reversion`, `RSI mean reversion`, `Bollinger bands strategy` |
| "two correlated stocks diverge" | `pairs trading cointegration`, `Gatev Goetzmann pairs` |
| "buy cheap stocks" | `value factor`, `Fama French HML`, `book to market` |
| "buy boring stocks" | `low volatility anomaly`, `betting against beta`, `Frazzini Pedersen` |
| "earn premium for selling insurance" | `variance risk premium`, `volatility risk premium`, `short volatility` |
| "buy stocks before they get added to S&P 500" | `index addition effect`, `S&P 500 inclusion premium` |
| "trade after earnings reports" | `post earnings announcement drift`, `PEAD`, `earnings surprise drift` |
| "use ML to predict returns" | `empirical asset pricing machine learning`, `Gu Kelly Xiu` |
| "covered call writing" | `BXM CBOE buy-write`, `covered call index` |
| "sell put options for income" | `cash secured put`, `CBOE PUT index`, `put writing strategy` |
| "carry trade in currencies" | `FX carry trade`, `currency carry premium`, `Lustig Roussanov` |
| "buy futures with backwardation" | `commodity carry`, `futures roll yield`, `Koijen Moskowitz carry` |

Once you have the canonical name, switch to phase 2.

## Phase 2: Locate the original source

The original is usually a paper or a book. Recognizable signs of the original: it's the most-cited source by other writers, predates the others, and proposes the strategy from first principles rather than describing it.

### Find the original paper

| Goal | Query |
|---|---|
| Find SSRN paper | `site:papers.ssrn.com <strategy name>` |
| Find on Google Scholar | `<strategy> filetype:pdf` |
| Find with author known | `<author surname> <year> <strategy>` |
| Find seminal paper | `<strategy> seminal paper original` |
| Find in NBER | `site:nber.org <strategy>` |

### Find the canonical book

| Goal | Query |
|---|---|
| Author known | `<author> <strategy> book` |
| Look for book references | `<strategy> book recommendations quant` |
| Specific book | `<title> by <author> reviews`, then climb to the book itself |

### Find the index methodology (for benchmark indices)

| Index | Query |
|---|---|
| CBOE BXM (covered call) | `CBOE BXM methodology` |
| CBOE PUT (put-write) | `CBOE PUT index methodology` |
| CBOE BXMD | `CBOE BXMD 30-delta methodology` |
| BarclayHedge CTA | `BarclayHedge CTA index methodology` |
| Société Générale CTA | `SG CTA index trend factor methodology` |

These indices have published rules — fastest way to get an unambiguous strategy spec for the overlay/CTA categories.

## Phase 3: Triangulate parameters

Once you have the canonical strategy, find 2-3 additional sources to confirm or refine parameters.

| Goal | Query |
|---|---|
| Find practitioner take | `<strategy> AQR insights`, `<strategy> Newfound research`, `<strategy> Two Sigma` |
| Find replication / extension | `<strategy> replication`, `<strategy> revisited`, `<strategy> updated` |
| Find Quantpedia summary | `quantpedia <strategy>` |
| Find with parameters | `<strategy> lookback`, `<strategy> threshold`, `<strategy> rebalance frequency` |
| Find reference book chapter | `<strategy> Chan algorithmic trading`, `<strategy> Pedersen efficiently inefficient` |

When parameter values disagree across sources, prefer:
1. The original author
2. Updated revisions by the same author
3. Replications in peer-reviewed journals
4. AQR / Two Sigma whitepapers (high methodology bar)

## Phase 4: Find OOS / critique / decay evidence

Critical for any strategy published before ~2015. Most published anomalies decay.

| Goal | Query |
|---|---|
| Find post-publication decay studies | `<strategy> post publication decay`, `<strategy> alpha decay` |
| Find replication failures | `<strategy> failed replication`, `<strategy> not replicate` |
| Find author response to critiques | `<author> response <critic>`, `<author> defense <strategy>` |
| Find live performance | `<strategy> live trading performance`, `<strategy> 2018 2019 2020 2021 2022 2023` |
| Find general decay surveys | `McLean Pontiff publication anomaly decay`, `Hou Xue Zhang replicating anomalies` |
| Find specific year's results | `<strategy> performance 2022`, `<strategy> recent returns` |

When researching factor strategies specifically:
- `factor zoo Cochrane` — context on the proliferation of factors
- `Harvey Liu Zhu and the cross section` — multiple-testing critique
- `Hou Xue Zhang replicating anomalies` — large-scale replication study

## Phase 5: Find code and implementations

Code lets you cross-check interpretation. The implementation must be runnable and the strategy logic must match the paper.

### Find Python implementations

| Goal | Query |
|---|---|
| GitHub repos | `site:github.com <strategy> python` |
| With vectorbt | `vectorbt <strategy>`, `vbt <strategy>` |
| With Zipline | `zipline <strategy> github` |
| With QuantConnect | `quantconnect <strategy>` |
| Educational walkthrough | `<strategy> Python tutorial backtest` |
| Specific library | `<strategy> backtrader`, `<strategy> bt portfolio` |

### Find QuantConnect community algos

QuantConnect's community has many strategies with realistic backtests:
- Search: `site:quantconnect.com <strategy>`
- Or browse: `quantconnect community strategies <type>`

### Find notebook walkthroughs

| Source | Query |
|---|---|
| Kaggle | `site:kaggle.com <strategy>` |
| Quantopian archive | `quantopian <strategy>` (archived but still indexed) |
| Medium with code | `<strategy> medium python github` |
| Towards Data Science | `site:towardsdatascience.com <strategy>` |

## Domain-specific search venues

For specific data sources / venues, go directly:

| Venue | URL pattern | Use |
|---|---|---|
| SSRN | `https://papers.ssrn.com/sol3/results.cfm?txtKey_Words=<terms>` | Working papers |
| Google Scholar | `scholar.google.com/scholar?q=<terms>` | Cross-references with citations |
| arXiv (q-fin) | `arxiv.org/list/q-fin/recent` | ML-quant research |
| NBER | `nber.org/papers` | Academic working papers |
| FRED | `fred.stlouisfed.org` | Free macro/financial data |
| Ken French data | `mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html` | FF factor returns |
| AQR Datasets | `aqr.com/Insights/Datasets` | Free institutional datasets |
| CBOE Indices | `cboe.com/us/indices` | Index methodology PDFs |
| Quantpedia | `quantpedia.com/strategies` | Strategy database (subscription for details) |

## Search hygiene

### Use specific terms over generic ones

- ✗ `momentum strategy backtest` (millions of low-quality hits)
- ✓ `Jegadeesh Titman 1993 momentum cross-sectional` (immediately to the source)

### Date-bound when checking decay

- ✓ `dual momentum performance 2020..2024` (post-publication only)

### Use site: for trusted sources

- ✓ `site:aqr.com momentum`
- ✓ `site:papers.ssrn.com pairs trading`
- ✓ `site:newfound research dual momentum`

### Use filetype: for papers

- ✓ `<strategy> filetype:pdf` — finds the paper PDFs directly

### Avoid these query antipatterns

- "Best <strategy> 2024" — invariably YouTube/SEO trash
- "How to make money with <strategy>" — courseware/scam tier
- "<strategy> guaranteed profits" — fraud-tier
- Generic "trading strategy backtest" without specificity

## Putting it together — example research query plan

User request: "Research a 12-1 momentum strategy for US equities."

Phase 1 (identify) — already specified. Skip to phase 2.

Phase 2 (original):
- `Jegadeesh Titman 1993 momentum returns`
- Find the JF paper, read it.

Phase 3 (triangulate):
- `Asness Moskowitz Pedersen value momentum everywhere` — AQR's extension
- `cross-sectional momentum 12-1 lookback skip month` — confirms 12-1 convention
- `quantpedia cross-sectional momentum equities` — practitioner summary

Phase 4 (decay):
- `Asness 2014 momentum decay`
- `momentum factor performance 2018 2019 2020 2021 2022`
- `momentum crash 2009 2016 2020` — known stress periods

Phase 5 (code):
- `site:github.com cross-sectional momentum python`
- `vectorbt momentum ranking implementation`

After phase 5, you have: original paper + 2-3 confirmations + post-publication evidence + reference implementation. Build the spec.
