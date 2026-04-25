# Analysis & Metrics — Deep Reference

Read this when extracting performance metrics, working with trade/order records, building custom metrics, or doing any post-backtest analysis.

## Top-line: pf.stats()

```python
print(pf.stats())
```

Default output for a single-column portfolio:

```
Start                              2020-01-02 00:00:00
End                                2024-12-31 00:00:00
Period                              1257 days 00:00:00
Start Value                                    100000.0
End Value                                  152340.12345
Total Return [%]                                  52.34
Benchmark Return [%]                              48.21
Max Gross Exposure [%]                           100.00
Total Fees Paid                                 1234.56
Max Drawdown [%]                                  18.42
Max Drawdown Duration                  187 days 00:00:00
Total Trades                                         42
Total Closed Trades                                  41
Total Open Trades                                     1
Open Trade PnL                                  234.56
Win Rate [%]                                      57.14
Best Trade [%]                                    12.34
Worst Trade [%]                                   -8.21
Avg Winning Trade [%]                              4.32
Avg Losing Trade [%]                              -2.18
Avg Winning Trade Duration               14 days 00:00:00
Avg Losing Trade Duration                 8 days 00:00:00
Profit Factor                                     1.89
Expectancy                                       12.34
Sharpe Ratio                                      1.42
Calmar Ratio                                      0.95
Omega Ratio                                       1.23
Sortino Ratio                                     2.01
```

Customize:

```python
pf.stats(
    metrics=["total_return", "sharpe_ratio", "max_drawdown"],   # subset
    settings={"freq": "1D", "year_freq": "252 days"},
    agg_func=None,            # for multi-column, return per-column instead of mean
)
```

For multi-column portfolios, `pf.stats()` aggregates with mean by default. To get per-column stats:

```python
all_stats = pf.stats(agg_func=None)   # DataFrame: rows=metrics, columns=portfolio columns
```

## Individual metrics

All return scalars for single-column, Series for multi-column:

```python
pf.total_return()
pf.annualized_return()
pf.annualized_volatility()
pf.sharpe_ratio(risk_free=0.0)
pf.sortino_ratio(required_return=0.0)
pf.calmar_ratio()
pf.omega_ratio()
pf.max_drawdown()
pf.tail_ratio()
pf.value_at_risk(cutoff=0.05)
pf.conditional_value_at_risk(cutoff=0.05)

# Trade-level
pf.trades.win_rate()
pf.trades.profit_factor()
pf.trades.expectancy()
pf.trades.sqn()                    # System Quality Number
pf.trades.avg_pnl()
pf.trades.best_trade()
pf.trades.worst_trade()
pf.trades.avg_duration()
```

Pass a benchmark for relative metrics:

```python
pf = vbt.Portfolio.from_signals(
    close, entries, exits,
    bm_close=spy_close,           # benchmark close
    freq="1D",
)
pf.alpha()
pf.beta()
pf.information_ratio()
```

## Time series

```python
equity = pf.value()                # portfolio value over time
returns = pf.returns()             # bar-by-bar returns
cumret = pf.cumulative_returns()
cash = pf.cash()
positions = pf.position()          # current units held
exposure = pf.gross_exposure()     # capital deployed / equity
```

For multi-column portfolios these are 2D DataFrames; for grouped portfolios they're aggregated to the group level.

## Records — raw event data

VBT exposes every order, trade, and position as a record array. Convert to DataFrame for inspection:

```python
orders_df = pf.orders.records_readable
trades_df = pf.trades.records_readable
positions_df = pf.positions.records_readable
```

`orders_df` columns: `Order Id`, `Column`, `Index` (timestamp), `Size`, `Price`, `Fees`, `Side`.

`trades_df` columns: `Trade Id`, `Column`, `Size`, `Entry Index`, `Avg Entry Price`, `Entry Fees`, `Exit Index`, `Avg Exit Price`, `Exit Fees`, `PnL`, `Return`, `Direction`, `Status` (Open/Closed), `Position Id`.

A "trade" in VBT is a closed round-trip; a "position" is a continuous holding period (which may contain multiple trades if you accumulate).

## Filtering trades

```python
# Winners only
winners = pf.trades.winning
print(winners.records_readable)
print(winners.pnl.mean())

# Losers
losers = pf.trades.losing

# Long only
longs = pf.trades.long
shorts = pf.trades.short

# Filter by date
recent = pf.trades.records_readable.query("`Exit Index` > '2024-01-01'")
```

`pf.trades.winning` etc. return new Trades objects with all the same methods — `pf.trades.winning.profit_factor()` is valid.

## Drawdowns

```python
dd = pf.drawdowns
print(dd.stats())
print(dd.records_readable)         # every drawdown period

# Plot underwater curve
dd.plot().show()

# Duration analysis
dd.avg_drawdown()
dd.max_drawdown()
dd.avg_recovery_duration()
```

Drawdown records columns: `Start Index`, `Valley Index`, `End Index`, `Drawdown` (depth), `Duration`, `Recovery Duration`.

## Plotting

```python
pf.plot().show()                                 # combined: equity, dd, trade markers
pf.plot(subplots=["cum_returns", "drawdowns", "trades"]).show()
pf.plot_cum_returns().show()
pf.plot_underwater().show()
pf.trades.plot().show()
pf.trades.plot_pnl().show()
pf.orders.plot().show()
pf.drawdowns.plot().show()
```

All plots return Plotly figures — chain `.update_layout(...)` to customize.

## Custom metrics

Add a metric to `pf.stats()` output:

```python
custom_metrics = {
    "ulcer_index": dict(
        title="Ulcer Index",
        calc_func=lambda pf: np.sqrt(np.mean(pf.drawdowns.drawdown.values ** 2)),
    ),
    "skew": dict(
        title="Return Skew",
        calc_func=lambda pf: pf.returns().skew(),
    ),
}
print(pf.stats(metrics=[*pf.stats().index, *custom_metrics.keys()],
               settings={"metrics": custom_metrics}))
```

## QuantStats integration

If `quantstats` is installed:

```python
qs = pf.qs                         # QuantStats adapter
qs.html_report(output="report.html")
qs.full_report()
qs.metrics_report()
```

Produces the standard QS tearsheet.

## Saving a portfolio

```python
pf.save("results/my_pf.pickle")
pf2 = vbt.Portfolio.load("results/my_pf.pickle")
```

Pickled portfolios preserve all records, params, and reproducibility info. Useful for caching expensive backtests.

## Returns accessor (without a Portfolio)

If you have a returns Series and just want VBT's metric machinery:

```python
returns = pd.Series(...)
ra = returns.vbt.returns(freq="1D")
ra.sharpe_ratio()
ra.max_drawdown()
ra.stats()
```

The same accessor exists on DataFrames — `df.vbt.returns(...)` for multi-strategy comparisons.
