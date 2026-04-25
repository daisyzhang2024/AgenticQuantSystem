# Portfolio.from_orders — Deep Reference

Read this when implementing custom sizing, target-weight rebalancing, momentum-ranked portfolios, or any flow where order sizes are computed directly rather than derived from boolean signals.

## Order conventions

Each cell of the `size` array tells VBT what to do at that bar:

| Value | Meaning |
|---|---|
| Positive number | Buy |
| Negative number | Sell |
| `0` | Skip (no action) |
| `np.nan` | Skip (no action) |
| `np.inf` | Buy with all available cash |
| `-np.inf` | Sell entire position |

`size_type` controls how the number is interpreted:

| `size_type` | Number means |
|---|---|
| `"amount"` (default) | Units / shares / contracts |
| `"value"` | Dollar amount of the trade |
| `"percent"` | Fraction of available cash (0.1 = 10%) |
| `"targetpercent"` | Target portfolio weight (0.25 = 25% of equity) |
| `"targetvalue"` | Target dollar position size |
| `"targetamount"` | Target unit position size |

## Order types

```python
pf = vbt.Portfolio.from_orders(
    close=close,
    size=order_size,
    order_type="limit",          # "market" (default) or "limit"
    limit_delta=0.001,           # 10 bps below close for buys (above for sells)
    limit_tif=5,                 # time-in-force in bars; -1 = GTC
    fees=0.001,
    freq="1D",
)
```

Limit orders may not fill — track `pf.orders.count()` against expected order count to see fill rate. Useful for realistic backtests where you wouldn't get the close price.

## Target weights — patterns

### Equal weight, monthly rebalance

```python
n = len(close.columns)
weights = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
month_starts = close.resample("MS").first().index
weights.loc[weights.index.intersection(month_starts)] = 1.0 / n
```

### Momentum-ranked top N

```python
# 12-1 momentum: last 12 months excluding the most recent month
mom = close.pct_change(periods=252).shift(21)

# Each rebalance: top 5 by momentum get equal weight
weights = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
month_starts = close.resample("MS").first().index
month_starts = month_starts[month_starts.isin(close.index)]

for ts in month_starts:
    if ts not in mom.index:
        continue
    rank = mom.loc[ts].rank(ascending=False)
    top_n = rank <= 5
    weights.loc[ts] = np.where(top_n, 1.0 / 5, 0.0)
```

### Threshold-based weights

```python
# Hold equal weight in any asset above its 200-day MA, cash otherwise
sma_200 = close.rolling(200).mean()
above = close > sma_200

weights = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
month_starts = close.resample("MS").first().index
month_starts = month_starts[month_starts.isin(close.index)]
for ts in month_starts:
    valid = above.loc[ts]
    if valid.sum() == 0:
        weights.loc[ts] = 0.0          # all cash
    else:
        weights.loc[ts] = np.where(valid, 1.0 / valid.sum(), 0.0)
```

In all three patterns, `weights` is sparse (NaN on non-rebalance days) so VBT only acts on rebalance dates and holds positions in between.

## Call sequencing

`call_seq` controls the order in which VBT processes columns within a bar — critical for cash-sharing groups during rebalancing.

| `call_seq` | Behavior |
|---|---|
| `"default"` | Process columns in order |
| `"reversed"` | Reverse column order |
| `"random"` | Random order (with `seed`) |
| `"auto"` | **Sells before buys** — required for rebalancing |

For target-weight rebalancing, always pass `call_seq="auto"`. Without it, the buys try to execute before the sells have freed up cash, and orders get rejected.

## Cash deposits & withdrawals

For DCA, monthly contributions, or external cash flows:

```python
# Add $1000 on the first of each month
deposits = pd.Series(0.0, index=close.index)
month_starts = close.resample("MS").first().index
month_starts = month_starts[month_starts.isin(close.index)]
deposits.loc[month_starts] = 1000.0

pf = vbt.Portfolio.from_orders(
    close=close,
    size=order_size,
    cash_deposits=deposits,
    init_cash=0,
    freq="1D",
)
```

`cash_deposits` accepts a Series (same for all columns) or DataFrame (per-column).

`cash_earnings` works similarly for dividends or yield (earnings stay in cash unless reinvested).

## Validation patterns

After running an order-based backtest, sanity-check fills:

```python
print(f"Order count: {pf.orders.count().sum()}")
print(f"Expected:    {(order_size != 0).sum().sum()}")  # for amount/value-typed sizes

# For target-weight rebalancing — check actual weights ≈ targets at rebalance dates
actual_weights = pf.allocations()         # weight per asset over time
print(actual_weights.loc[month_starts])
```

A material gap between expected and actual orders indicates rejected orders — usually cash shortage or `min_size`/`max_size` constraints. Inspect `pf.logs.records_readable` (with `log=True` set on the Portfolio call) for rejection reasons.

## Granularity and fractional shares

By default VBT allows fractional shares. To disallow:

```python
pf = vbt.Portfolio.from_orders(
    ...,
    size_granularity=1.0,        # round all order sizes to whole units
)
```

`size_granularity=0.01` rounds to two decimals (useful for crypto), `1.0` for equities/futures with whole-unit constraints.
