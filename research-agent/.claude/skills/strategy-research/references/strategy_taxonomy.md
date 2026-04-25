# Strategy Taxonomy — Reference

Detailed catalog of canonical strategy types. For each: the canonical sources, typical parameters, expected performance, implementation pattern, and common pitfalls. Use to classify a research request and to know which sources to search first.

Performance ranges are *typical* values for the strategy class as reported in the original literature, before transaction costs and at institutional scale. Retail performance is generally 30-60% lower after frictions.

---

## Momentum

### Time-Series Momentum (TSMOM)

The asset's own past return predicts its future return. "Is the asset trending up?"

- **Canonical source**: Moskowitz, Ooi, Pedersen (2012), "Time Series Momentum," *Journal of Financial Economics* 104(2). Extended in Hurst, Ooi, Pedersen (2013), "Demystifying Managed Futures."
- **Typical params**: 12-month lookback (or 1/3/6/12 average); long if past return > 0, short if < 0; vol-targeted position size
- **Expected performance**: Sharpe 0.6-1.0 across 50+ asset futures universe; significantly lower for single-asset
- **Implementation pattern**: signal-based (vbt `from_signals`) for single asset; target weights for multi-asset
- **Pitfalls**: post-2010 underperformance widely documented; works best across futures (low vol, leveraged); falls apart on illiquid universes

### Cross-Sectional Momentum

Rank assets by past return, long top, short bottom (or long-only top quintile).

- **Canonical source**: Jegadeesh, Titman (1993), "Returns to Buying Winners and Selling Losers," *Journal of Finance* 48(1). Re-examined in Asness, Moskowitz, Pedersen (2013), "Value and Momentum Everywhere."
- **Typical params**: 12-1 lookback (skip most recent month to avoid short-term reversal); monthly rebalance; top/bottom decile or quintile
- **Expected performance**: 8-12% annual long/short return premium; Sharpe 0.4-0.7 after costs
- **Implementation pattern**: target weights (vbt `from_orders` with `targetpercent`)
- **Pitfalls**: severe drawdowns during reversals (2009, 2016, 2020); requires a large enough universe (>50) for ranks to be meaningful; turnover costs are significant

### Dual Momentum

Combine TSMOM (absolute filter) with cross-sectional (relative ranking).

- **Canonical source**: Antonacci (2014), *Dual Momentum Investing.* See also Antonacci (2017), "Risk Premia Harvesting Through Dual Momentum," SSRN 2042750.
- **Typical params**: 12-month total return; rotate among small set of assets (US equity, intl equity, bonds); monthly check
- **Expected performance**: ~14% CAGR, Sharpe ~0.85, max DD ~22% over 1974-2013 in original formulation
- **Implementation pattern**: signal-based for simple 2-asset rotation; target weights for multi-asset
- **Pitfalls**: small universe means concentration risk; results are sensitive to rebalance timing (month-end ≠ random day); post-publication performance attenuated

### Residual Momentum

Momentum on residuals after factor decomposition (less correlated to overall momentum factor).

- **Canonical source**: Blitz, Huij, Martens (2011), "Residual Momentum," *Journal of Empirical Finance* 18(3).
- **Typical params**: 36-month rolling regression on Fama-French factors, then 12-1 momentum on residuals
- **Expected performance**: Sharpe ~0.7, lower drawdowns than vanilla momentum
- **Implementation pattern**: target weights with custom signal (residual computation outside vbt, weights into vbt)
- **Pitfalls**: requires PIT factor returns; computationally heavier; post-publication research shows weaker effect

---

## Mean Reversion

### Pairs Trading (Cointegration-Based)

Long one asset, short another, trade the spread when it deviates from its mean.

- **Canonical source**: Gatev, Goetzmann, Rouwenhorst (2006), "Pairs Trading: Performance of a Relative-Value Arbitrage Rule," *Review of Financial Studies* 19(3). Vidyamurthy (2004), *Pairs Trading: Quantitative Methods and Analysis.*
- **Typical params**: 12-month formation period; pick pairs by minimum sum of squared deviations of normalized prices; trade open at 2σ divergence, close at convergence; hold up to 6 months
- **Expected performance**: Sharpe 0.5-1.0 in early decades; declined post-2003 to near zero (Do & Faff 2010)
- **Implementation pattern**: signal-based on the spread (compute spread, generate entries/exits, vbt `from_signals` with two contracts)
- **Pitfalls**: heavily decayed since publication; transaction costs eat the edge; requires short borrow availability; structural breaks (M&A, delisting) destroy pairs

### Statistical Arbitrage (PCA Residuals)

Decompose returns into systematic + idiosyncratic, mean-revert the idiosyncratic.

- **Canonical source**: Avellaneda, Lee (2010), "Statistical Arbitrage in the U.S. Equities Market," *Quantitative Finance* 10(7).
- **Typical params**: 60-day rolling PCA, top 15 PCs as factors, mean-revert 1-day or hourly residuals; OU-process modeling of residuals; short holding period (hours to a few days)
- **Expected performance**: Sharpe 1.5-3.0 at institutional scale, near zero at retail (after frictions)
- **Implementation pattern**: order-based or target weights (custom factor model outside vbt, weights into vbt)
- **Pitfalls**: requires institutional infrastructure (low-latency execution, deep borrow); strategy decay accelerated post-2008

### Single-Asset Oscillator (RSI / Bollinger / Z-score)

Trade individual asset against its own recent range.

- **Canonical sources**: Wilder (1978), *New Concepts in Technical Trading Systems* (RSI). Bollinger (2001), *Bollinger on Bollinger Bands.*
- **Typical params**: RSI(2) with thresholds 10/90 (Connors); Bollinger 20-day, 2σ; Z-score on 20-day rolling mean/std
- **Expected performance**: highly variable; many published results don't survive OOS or transaction costs
- **Implementation pattern**: signal-based (vbt `from_signals`)
- **Pitfalls**: massive overfitting risk; works in mean-reverting regimes (e.g., post-2009 SPY) and fails catastrophically in trending regimes; published systems rarely include realistic stops

---

## Factor Investing

### Fama-French Factors (Value, Size, Profitability, Investment)

Long-short portfolios sorted on accounting-based characteristics.

- **Canonical source**: Fama, French (1992, 1993, 2015). See also AQR's "Value and Momentum Everywhere" (Asness, Moskowitz, Pedersen 2013).
- **Typical params**: book/market for value; market cap for size; gross profitability for quality; asset growth for investment; long top quintile, short bottom quintile; annual rebalance for fundamentals-based factors
- **Expected performance**: 3-7% annual factor premium; Sharpe 0.3-0.5 each; combinations (HML×MOM, etc.) higher
- **Implementation pattern**: target weights or allocation
- **Pitfalls**: requires PIT fundamentals (most retail data is restated); value factor in particular has been debated as decayed/dead post-2007; live performance significantly lower than backtested

### Betting Against Beta

Long low-beta stocks, short high-beta stocks, levered to be beta-neutral.

- **Canonical source**: Frazzini, Pedersen (2014), "Betting Against Beta," *Journal of Financial Economics* 111(1).
- **Typical params**: 1-year rolling beta to market; long bottom-half beta, short top-half; weight by inverse beta; lever long side ~1.5x, short side ~0.7x
- **Expected performance**: Sharpe ~0.7 over 1926-2012; consistent across asset classes
- **Implementation pattern**: target weights
- **Pitfalls**: requires sustained leverage and short selling capacity; financing costs eat the spread for retail; underperformed in 2020 high-beta rally

---

## Carry

### FX Carry

Long high-interest-rate currencies, short low-interest-rate currencies.

- **Canonical sources**: Lustig, Roussanov, Verdelhan (2011), "Common Risk Factors in Currency Markets," *Review of Financial Studies* 24(11). Burnside, Eichenbaum, Rebelo (2011).
- **Typical params**: rank G10 currencies by 1M LIBOR (or forward differential); long top tercile, short bottom; monthly rebalance
- **Expected performance**: Sharpe 0.4-0.8 over 1980-2010; volatile drawdowns during risk-off events
- **Implementation pattern**: target weights
- **Pitfalls**: "carry crashes" (2008, 2015 CHF unpegging) cause 15-30% drawdowns in days; requires forward markets or roll mechanics

### Futures Carry (Roll Yield)

Long futures with positive roll yield (backwardation), short with negative (contango).

- **Canonical source**: Koijen, Moskowitz, Pedersen, Vrugt (2018), "Carry," *Journal of Financial Economics* 127(2).
- **Typical params**: rank futures by carry signal (slope of front contracts); long top quartile, short bottom; monthly rebalance; vol-target
- **Expected performance**: Sharpe 0.6-1.0 across multi-asset futures universe
- **Implementation pattern**: target weights
- **Pitfalls**: carry signal needs careful contract handling (maturity, expiry, roll dates); high turnover

### Variance Risk Premium (VRP)

Sell options, harvest the premium for bearing realized vol risk.

- **Canonical sources**: Carr, Wu (2009), "Variance Risk Premiums," *Review of Financial Studies* 22(3). Bondarenko (2014).
- **Typical params**: short variance swaps, or short ATM straddles delta-hedged; monthly cycle
- **Expected performance**: Sharpe 0.7-1.3 in calm regimes; large drawdowns during vol spikes (2008, 2020)
- **Implementation pattern**: signal-based for systematic; or directly via options overlay
- **Pitfalls**: tail risk is enormous; "picking up nickels in front of a steamroller" problem; capacity-limited

---

## Volatility

### Vol Targeting

Scale position size inversely to realized vol.

- **Canonical sources**: Moreira, Muir (2017), "Volatility-Managed Portfolios," *Journal of Finance* 72(4).
- **Typical params**: 20-day or 60-day realized vol; target 10-15% annualized portfolio vol; daily rebalance
- **Expected performance**: improves Sharpe of underlying strategy by 10-30%; reduces tail drawdowns
- **Implementation pattern**: this is a *modifier* applied to another strategy's signals, not a standalone strategy
- **Pitfalls**: increases turnover; vol forecasts are themselves noisy; some research disputes the live-trading benefit

### Vol Selling (Short Vol)

Systematically short volatility through options or VIX products.

- **Canonical sources**: practitioner literature; CBOE BXM/PUT methodology papers; Israelov & Klein (2016).
- **Typical params**: monthly short ATM strangles delta-hedged; or short VIX futures rolled monthly
- **Expected performance**: Sharpe 0.7-1.5 in calm regimes; catastrophic drawdowns (XIV crash Feb 2018: -90% in one day)
- **Implementation pattern**: order-based (specific options trades) or signal-based with vol regime filter
- **Pitfalls**: ruin risk; positively skewed returns are an illusion of small samples

---

## Options Overlay

These strategies sit on top of an existing equity position to modify its return profile. Highly relevant for retail and HNW portfolio enhancement.

### Covered Call (CBOE BXM)

Long underlying + short ATM call expiring monthly.

- **Canonical reference**: CBOE BXM index (1986-present); Whaley (2002); Hill, Balasubramanian, Gregory, Tierens (2006).
- **Typical params**: short 1-month ATM call against 100% of long position; roll monthly at expiration; cash-settled or physical
- **Expected performance**: ~1-2% per year less than buy-and-hold long-term, but significantly lower volatility (~30% reduction); BXM since 1986: ~9% CAGR vs S&P ~10%
- **Implementation pattern**: order-based with custom options overlay; or signal-based on equity sleeve plus monthly options rebalance
- **Pitfalls**: caps upside (key drawdown failure mode in strong rallies); concept seems benign but theta-decay assumptions are subtle

### Collar (Long stock + long put + short call)

Buy underlying, buy OTM put, sell OTM call (financing the put).

- **Canonical reference**: Szado, Schneeweis (2009), "Loosening Your Collar."
- **Typical params**: 5% OTM put, 5-10% OTM call, 1-month or 3-month tenor; cost = put cost − call premium (often near zero)
- **Expected performance**: dramatically reduced drawdown vs underlying; total return 60-80% of buy-and-hold
- **Implementation pattern**: order-based (3 legs simultaneously); or compose as bracket-like structure in ib_insync
- **Pitfalls**: tenor / strike selection drives almost all the variation; static rules (e.g., 5/5 collar) are often suboptimal vs dynamic adjustment

### Put-Write (CBOE PUT)

Cash-secured short put.

- **Canonical reference**: CBOE PUT index methodology; Israelov, Tummala (2017).
- **Typical params**: short 1-month ATM put fully cash-secured; roll monthly
- **Expected performance**: BXM-like risk profile but slightly higher returns (~10% CAGR since 1986); equivalent payoff to covered call by put-call parity
- **Implementation pattern**: order-based
- **Pitfalls**: tail risk during sharp declines; broker margin mechanics differ from cash-secured

### Protective Put

Long underlying + long put. The simplest "insurance."

- **Canonical reference**: textbook hedging literature.
- **Typical params**: 5-10% OTM puts, 3-month tenor, rolled at 1 month before expiry
- **Expected performance**: significantly underperforms buy-and-hold long-term due to put cost drag; reduces tail risk
- **Implementation pattern**: order-based
- **Pitfalls**: economically expensive; many studies find protective puts destroy long-term return; better as tactical hedge than systematic overlay

---

## Event-Driven

### Post-Earnings Announcement Drift (PEAD)

Stocks that surprise positively (negatively) on earnings continue drifting up (down) for ~60 days.

- **Canonical sources**: Bernard, Thomas (1989), "Post-Earnings-Announcement Drift," *Journal of Accounting Research* 27. Updated by Chordia, Shivakumar (2006).
- **Typical params**: rank stocks by Standardized Unexpected Earnings (SUE); long top decile, short bottom; hold 60 days; rebalance daily as new earnings arrive
- **Expected performance**: 8-12% annual long/short return historically; decayed to 2-4% post-2005
- **Implementation pattern**: target weights with event-triggered position changes
- **Pitfalls**: requires earnings surprise data (consensus vs actual, with PIT timestamps); transaction costs are heavy due to constant rebalancing

### Index Addition / Deletion

Trade ahead of S&P 500 (or similar) index inclusions/exclusions.

- **Canonical source**: Shleifer (1986); Chen, Noronha, Singal (2004).
- **Typical params**: long stocks added to index 5-10 days before effective date, exit on day-after; short deletions
- **Expected performance**: 5-8% on the addition leg historically; declined post-2010 as more arbitrageurs enter
- **Implementation pattern**: order-based (specific event-triggered trades)
- **Pitfalls**: capacity-constrained; smaller indexes (Russell rebalance) more profitable but harder to access

---

## Trend Following (CTA)

Multi-asset trend systems trading futures.

- **Canonical sources**: Hurst, Ooi, Pedersen (2017), "A Century of Evidence on Trend-Following Investing." Carver (2015), *Systematic Trading.*
- **Typical params**: ensemble of 1-month, 3-month, 12-month time-series momentum signals; vol-targeted; ~50-100 contract universe (equity index, bond, FX, commodity futures); rebalance daily
- **Expected performance**: Sharpe 0.6-0.9 long-term; "crisis alpha" — positive returns in equity drawdowns (2008, 2022)
- **Implementation pattern**: target weights with multi-signal aggregation
- **Pitfalls**: drawdowns last 3-5+ years (2010-2018 underperformance); requires futures broker access and significant capital; very hard to retail-replicate

---

## ML-Driven Strategies

### Random Forest / Gradient Boosting Signal

Feature-engineered ML on price/volume/fundamentals.

- **Canonical sources**: Gu, Kelly, Xiu (2020), "Empirical Asset Pricing via Machine Learning," *Review of Financial Studies* 33(5).
- **Typical params**: 100+ engineered features; rolling training window 5-10 years; predict 1-month ahead returns; long top decile, short bottom
- **Expected performance**: Sharpe 1.5-3.0 in published research; severe degradation OOS and post-publication
- **Implementation pattern**: target weights (ML predictions outside vbt, weights into vbt)
- **Pitfalls**: heavy overfitting risk; data snooping is endemic; published research often uses non-PIT features; live performance ≪ paper performance

### Deep Learning (LSTM, Transformer)

Neural network sequence models on price data.

- **Canonical sources**: heavy practitioner literature; few peer-reviewed papers with reproducible methodology.
- **Typical params**: 60-day input window; predict next-day return or sign; train on 5+ years
- **Expected performance**: highly variable; few published claims survive OOS or out-of-author replication
- **Implementation pattern**: signal-based with externally-trained model
- **Pitfalls**: extreme overfitting risk; non-stationarity of financial time series breaks most academic ML assumptions; computationally expensive for marginal benefit

### Reinforcement Learning

Train policy on simulated trading environment.

- **Canonical sources**: practitioner literature; few rigorous benchmarks exist.
- **Typical params**: state = recent prices + indicators; action = position size or buy/hold/sell; reward = PnL or Sharpe
- **Expected performance**: published claims highly dubious; replication near-impossible
- **Implementation pattern**: signal-based or order-based with externally-trained policy
- **Pitfalls**: simulation-to-real gap is enormous; reward hacking; capacity unknown without live data

---

## Quick reference — strategy class to implementation pattern

| Strategy class | Default vbt pattern | Notes |
|---|---|---|
| Time-series momentum (single asset) | from_signals | Boolean entry/exit |
| Cross-sectional momentum | target weights (from_orders + targetpercent) | Discrete weights at rebalance |
| Dual momentum (small universe) | from_signals or target weights | Depends on universe size |
| Pairs trading | from_signals on spread | Two-leg construction |
| Statistical arbitrage (PCA) | target weights | Custom factor model upstream |
| RSI / Bollinger oscillator | from_signals | Single asset boolean signal |
| Factor investing | target weights or allocation | Many names, optimizer-friendly |
| BAB | target weights | Long-short with leverage |
| FX/futures carry | target weights | Multi-asset rebalance |
| VRP / vol selling | order-based (options-specific) | ib_insync for live |
| Vol targeting | modifier on another strategy | Apply to size_type or weights |
| Covered call / collar / put-write | order-based with options overlay | Custom rebalance logic |
| PEAD | target weights with event triggers | Earnings calendar required |
| CTA / trend following | target weights with multi-signal | Many assets, vol-target |
| ML-driven | target weights or signal-based | ML output feeds into pattern |
