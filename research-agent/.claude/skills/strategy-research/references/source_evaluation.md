# Source Evaluation — Reference

How to identify, prioritize, and triage sources when researching a strategy. The goal: spend research time on sources that actually contain implementable, testable claims, and avoid burning cycles on sources that are derivative, advertisement, or wrong.

## Source quality hierarchy

Source trust descends down this list. Always try to climb up — if you find a strategy in a Medium post, find the paper or book it cites and use that.

### Tier 1 — Primary academic and institutional research

**SSRN (papers.ssrn.com)** — the most useful single source for quantitative finance research. Working papers, often free, often citing standard performance metrics. Search: `https://papers.ssrn.com/sol3/results.cfm?txtKey_Words=<terms>`.

**Peer-reviewed journals** — the gold standard for methodology, but often paywalled and slow:
- *Journal of Finance* (JF) — premier general-finance journal
- *Journal of Financial Economics* (JFE) — empirical methods, factor research
- *Review of Financial Studies* (RFS) — high-quality empirical and theoretical
- *Journal of Financial and Quantitative Analysis* (JFQA) — quantitative methods
- *Journal of Portfolio Management* (JPM) — practitioner-leaning, useful for implementation
- *Journal of Empirical Finance* — replications and methodology
- *Quantitative Finance* — math-heavy, useful for stat arb / vol modeling
- *Journal of Investment Management* (JOIM) — practitioner-academic bridge

**Institutional research from quant firms** — when published, often higher signal than academic:
- AQR Insights (aqr.com/Insights) — Asness, Moskowitz, Frazzini, Pedersen
- Two Sigma research (twosigma.com/research) — limited but high quality
- BlackRock / iShares insights — factor-investing focus
- Newfound Research blog — practitioner-academic, strong on dual momentum and tactical asset allocation
- Resolve Asset Management — practitioner takes on academic strategies
- Robeco research — quant equity factor research

**Conference papers** — NBER working papers (nber.org); WFA, AFA, and EFA conference papers (often pre-publication versions of journal articles).

### Tier 2 — Practitioner books with reproducible methodology

Books that include explicit parameters, backtest periods, and ideally code. The bar: could a reader replicate the result without consulting the author?

- **Antonacci**, *Dual Momentum Investing* (2014) — definitive on dual momentum; explicit rules
- **Chan**, *Quantitative Trading* (2008), *Algorithmic Trading* (2013) — practical strategies with code
- **Carver**, *Systematic Trading* (2015), *Leveraged Trading* (2019) — CTA-style trend following with explicit parameter selection
- **Bouchaud, Bonart, Donier, Gould**, *Trades, Quotes and Prices* (2018) — market microstructure
- **Lopez de Prado**, *Advances in Financial Machine Learning* (2018) — ML methodology, heavy on PIT and CV
- **Hull**, *Options, Futures, and Other Derivatives* — derivatives reference
- **Pedersen**, *Efficiently Inefficient* (2015) — institutional strategies with realistic capacity discussion
- **Tulchinsky**, *Finding Alphas* (2015, 2020) — Worldquant-style alpha construction

Books that are more inspiration than method (avoid as primary parameter sources):
- Schwager's *Market Wizards* series — interviews, no methodology
- Tharp, Elder — useful for psychology, not for systematic strategies
- Murphy's *Technical Analysis* — encyclopedic but not testable

### Tier 3 — High-quality practitioner blogs

Sites with consistent track record, named authors, and explicit methodologies:

- **Newfound Research** (blog.thinknewfound.com) — Corey Hoffstein; tactical asset allocation, momentum
- **Robot Wealth** (robotwealth.com) — practitioner code and walkthroughs
- **EconomPic** (econompicdata.blogspot.com) — Jake Engelhardt; factor and ETF research
- **Philosophical Economics** (philosophicaleconomics.com) — sporadic but exceptional analysis
- **Flirting with Models** (Hoffstein) — tactical/factor research
- **Quantpedia** (quantpedia.com) — encyclopedic strategy database with citations; subscription for deep details
- **AlphaArchitect** (alphaarchitect.com) — Wesley Gray's quant research
- **Two Centuries Investments** — historical/long-horizon perspective
- **OSAM (O'Shaughnessy Asset Management) research** — value/factor research with PIT data
- **Verdad Capital** — value-oriented quant research
- **Allocate Smartly** — tactical asset allocation strategy database

### Tier 4 — Open-source implementations with backtest results

GitHub repositories useful for cross-checking interpretation. Quality signals:
- Stars >100 (has been vetted by enough eyes)
- Recent commits (<1 year) — actively maintained
- Working examples (notebooks that run end-to-end)
- Clear README with strategy description and references back to a paper

Useful repos by strategy:
- **vectorbt and vectorbt-pro examples** (polakowo/vectorbt) — high quality, modern API
- **Zipline-Reloaded examples** (stefan-jansen/zipline-reloaded) — broker-realistic backtests
- **bt** (pmorissette/bt) — portfolio-level backtests
- **QuantConnect community** (quantconnect.com/forum) — institutional-grade backtests with realistic costs
- **PyPortfolioOpt** (robertmartin8/PyPortfolioOpt) — portfolio optimization implementations
- **Riskfolio-Lib** (dcajasn/Riskfolio-Lib) — risk-based portfolio construction

### Tier 5 — Use only with skepticism

- Medium articles (mostly derivative; useful only if they cite a Tier 1-2 source)
- Seeking Alpha — opinion-heavy, methodology-light
- YouTube tutorials — useful for ib_insync mechanics, not for strategy parameters
- Reddit r/algotrading, r/quant — anecdotes, occasional gems but high noise
- Random GitHub repos with no documentation
- Blog posts with no author name

### Tier 6 — Red-flag sources (avoid)

- Sites selling courses with backtest screenshots — invariably overfit and hand-picked
- "I made $X trading strategy Y" — survivorship bias by definition
- Backtest results without a stated period
- Strategies promoted by influencers without code or paper
- "Holy grail" / "guaranteed" / specific numerical promises in marketing copy
- Forex robot vendors

## Source matching by strategy class

When researching a specific strategy class, start with the highest-signal sources for that class:

| Strategy class | Best primary sources |
|---|---|
| Cross-sectional momentum | Jegadeesh-Titman 1993; Asness-Moskowitz-Pedersen 2013 (AQR); SSRN search "cross-sectional momentum" |
| Time-series momentum | Moskowitz-Ooi-Pedersen 2012; Hurst-Ooi-Pedersen 2017 (AQR) |
| Dual momentum | Antonacci 2014 book; Antonacci 2017 SSRN paper; Newfound Research |
| Pairs / stat arb | Gatev-Goetzmann-Rouwenhorst 2006; Avellaneda-Lee 2010; Vidyamurthy 2004 book |
| Factor (FF, AQR) | Fama-French papers (Ken French data library); AQR Insights; Frazzini-Pedersen |
| FX carry | Lustig-Roussanov-Verdelhan 2011; Burnside et al; Pedersen book |
| Futures / multi-asset carry | Koijen-Moskowitz-Pedersen-Vrugt 2018; AQR carry papers |
| Variance risk premium | Carr-Wu 2009; Israelov & co (AQR); Bondarenko |
| Vol selling | CBOE BXM/PUT methodology docs; Israelov-Klein 2016; Israelov-Tummala 2017 |
| Vol targeting | Moreira-Muir 2017; AQR vol targeting papers |
| Options overlay | CBOE indices methodology; Whaley papers; Israelov; Asset Consulting Group studies |
| Trend following / CTA | Hurst-Ooi-Pedersen 2017; Carver 2015 book; Société Générale CTA index data |
| PEAD | Bernard-Thomas 1989; Chordia-Shivakumar 2006 |
| ML-driven | Gu-Kelly-Xiu 2020; Lopez de Prado 2018 book |
| Mean-reversion oscillator (RSI/Bollinger) | Connors *High Probability ETF Trading*; original Wilder/Bollinger books — but extreme caution for overfitting |

## Triage process for an unfamiliar source

When you find a candidate source, evaluate in this order (stop at the first failure):

1. **Is the period stated?** No backtest period = unusable. Dismiss.
2. **Is the universe stated point-in-time?** "S&P 500" without specifying as-of date = survivorship-biased. Adjust expectations.
3. **Are transaction costs stated?** Zero costs assumed = adjust performance down 30-50% for retail.
4. **Is the parameter selection method stated?** "We use 10-day RSI" with no rationale = likely overfit. Dismiss as primary source.
5. **Are out-of-sample / post-publication results discussed?** No discussion = high decay risk.
6. **Is the data source stated?** "From Bloomberg" is fine; "from a CSV" without ticker list is a red flag.
7. **Is the code available or methodology reproducible?** Black-box claims are unverifiable.

A source that passes all 7 → Tier 1 or 2 quality, use as primary.
A source that passes 4-6 → Tier 3, use to triangulate.
A source that passes 0-3 → Tier 5-6, mention only to flag the strategy is widely discussed in low-quality form.

## Citation conventions for the spec

In the output spec's "Sources" section, prefer this format:

```
1. Antonacci, G. (2014). Dual Momentum Investing. McGraw-Hill. [original; primary]
2. Antonacci, G. (2017). "Risk Premia Harvesting Through Dual Momentum." SSRN: 2042750. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2042750
3. Hoffstein, C. (2018). "Dual Momentum's Vulnerability." Newfound Research. https://blog.thinknewfound.com/2018/06/...  [post-publication critique]
4. https://github.com/example/dual-momentum — Python implementation, 1.2k stars, last commit 2024-08 [code reference]
```

Annotate role: `[original]`, `[primary academic]`, `[derivative]`, `[critique]`, `[code reference]`. Implementation agents need to know which source is authoritative for each parameter.

## When sources contradict

- The original author beats every derivative.
- A peer-reviewed journal beats a working paper from the same author (peer review usually catches errors).
- Recent OOS replications beat the original in-sample claim.
- Multiple independent replications outweigh a single original claim.
- Paid databases (Quantpedia, Allocate Smartly) summarize but don't override the source.

When you can't decide, cite both and flag the disagreement in "Caveats" — let the implementation agent or user resolve it.
