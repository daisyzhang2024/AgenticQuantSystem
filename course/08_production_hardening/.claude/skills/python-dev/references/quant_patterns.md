# Quant Patterns — pandas, numpy, and Performance

Idioms specific to data and trading work. The themes: vectorize over loops, chain methods, respect the index, prefer immutable transformations, watch for look-ahead.

## Vectorize over loops

The single biggest perf and readability win in numeric Python.

```python
# Bad: row-by-row loop, ~100x slower
returns = []
for i in range(1, len(prices)):
    returns.append(prices.iloc[i] / prices.iloc[i - 1] - 1)
df["returns"] = [None] + returns

# Good: vectorized, idiomatic, fast
df["returns"] = df["close"].pct_change()
```

```python
# Bad
signals = []
for i in range(len(df)):
    if df["close"].iloc[i] > df["sma"].iloc[i] and df["volume"].iloc[i] > 1e6:
        signals.append(1)
    else:
        signals.append(0)

# Good
df["signal"] = ((df["close"] > df["sma"]) & (df["volume"] > 1e6)).astype(int)
```

If you find yourself writing `for i in range(len(df)):`, stop. There's almost always a vectorized form.

## Method chaining

DataFrame transformations compose well; chain them with `.pipe()` for functions that take a DataFrame, or directly for built-in methods.

```python
# Pythonic — reads top-to-bottom as a transformation pipeline
result = (
    df
    .dropna(subset=["close", "volume"])
    .assign(returns=lambda d: d["close"].pct_change())
    .query("volume > 1e6")
    .groupby("symbol")
    .agg(
        mean_return=("returns", "mean"),
        sharpe=("returns", lambda r: r.mean() / r.std() * np.sqrt(252)),
        n_bars=("returns", "count"),
    )
    .sort_values("sharpe", ascending=False)
)

# Not Pythonic — intermediate variables for each step
df = df.dropna(subset=["close", "volume"])
df["returns"] = df["close"].pct_change()
df = df[df["volume"] > 1e6]
grouped = df.groupby("symbol")
result = grouped.agg(...)
```

The chained form is easier to read, requires no naming of intermediate state, and is easier to comment-out for debugging.

Use `.pipe()` for custom transformations:

```python
def add_signals(df: pd.DataFrame, lookback: int = 20) -> pd.DataFrame:
    return df.assign(
        sma=lambda d: d["close"].rolling(lookback).mean(),
        signal=lambda d: (d["close"] > d["sma"]).astype(int),
    )


result = (
    raw_df
    .pipe(clean_data)
    .pipe(add_signals, lookback=50)
    .pipe(compute_returns)
)
```

## Index alignment — the silent bug

Pandas auto-aligns by index when you operate on Series. This is powerful but produces silent NaN bugs when indexes don't match.

```python
# Bug: spy and qqq have different indexes
spread = spy["close"] - qqq["close"]
# Most rows are NaN because the dates don't align


# Fix: align explicitly
aligned = pd.concat([spy["close"], qqq["close"]], axis=1, join="inner")
spread = aligned.iloc[:, 0] - aligned.iloc[:, 1]


# Or use .reindex when you want explicit control
qqq_aligned = qqq.reindex(spy.index)
spread = spy["close"] - qqq_aligned["close"]
```

When debugging mysterious NaNs in arithmetic, check `(left.index == right.index).all()` first.

## Avoid look-ahead bias

The number-one bug in quant code. Whenever a signal at bar `t` is used to make a decision applied at bar `t`, you've used information you wouldn't have had in real time.

### Pattern 1: explicit shift

```python
# Bad — uses today's close to trade at today's close
df["signal"] = (df["close"] > df["close"].rolling(20).mean()).astype(int)
df["return"] = df["signal"] * df["close"].pct_change()


# Good — signal at t-1 applied to t's return
df["signal"] = (df["close"] > df["close"].rolling(20).mean()).astype(int)
df["return"] = df["signal"].shift(1) * df["close"].pct_change()
```

### Pattern 2: use prior bar's data for current decision

```python
# Bad
df["sma"] = df["close"].rolling(20).mean()
df["signal"] = df["close"] > df["sma"]

# Good — sma is computed using data through t-1, decision applied at t
df["sma"] = df["close"].shift(1).rolling(20).mean()
df["signal"] = df["close"] > df["sma"]
```

The first version is fine in some research contexts (the SMA at t includes close[t], and you trade at close[t]), but it depends on the broader convention. State the convention explicitly in a comment.

### Pattern 3: check timestamps after merging

```python
# After joining fundamentals to prices, ensure fundamental data is older than the bar
merged = merged.assign(
    earnings_age_days=(merged.index - merged["earnings_date"]).dt.days
)
assert (merged["earnings_age_days"] >= 60).all(), "look-ahead in fundamentals merge"
```

## Rolling windows

```python
# Simple rolling mean
df["sma_20"] = df["close"].rolling(20).mean()

# Rolling z-score
df["zscore"] = (
    (df["close"] - df["close"].rolling(60).mean())
    / df["close"].rolling(60).std()
)

# Rolling correlation between two series
df["correlation"] = df["spy"].rolling(60).corr(df["qqq"])

# Rolling apply — slow but flexible
df["custom"] = df["close"].rolling(20).apply(my_function, raw=True)
```

`raw=True` passes a numpy array instead of a Series to the apply callable — much faster.

For complex window logic, prefer `numba.jit` or `vectorbt`'s vectorized window functions over `.rolling().apply()`.

## Resampling

```python
# Daily to monthly
monthly = daily["close"].resample("ME").last()  # ME = month-end (3.0+)
monthly_returns = daily["returns"].resample("ME").apply(
    lambda r: (1 + r).prod() - 1
)

# Or use .agg with a dict for multiple aggregations
monthly = daily.resample("ME").agg(
    open=("open", "first"),
    high=("high", "max"),
    low=("low", "min"),
    close=("close", "last"),
    volume=("volume", "sum"),
)
```

Note: `M` is deprecated in favor of `ME` in pandas 3.0+. Similarly `Y` → `YE`, `Q` → `QE`. Use the modern aliases.

## groupby patterns

```python
# Aggregations
stats = trades.groupby("symbol").agg(
    n_trades=("price", "count"),
    avg_price=("price", "mean"),
    total_qty=("qty", "sum"),
)

# Transform — output same length as input, not aggregated
trades["pct_of_total_qty"] = (
    trades["qty"] / trades.groupby("symbol")["qty"].transform("sum")
)

# Apply a function per group, returning a DataFrame per group
def first_n_fills(group: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    return group.nsmallest(n, "timestamp")


first_fills = trades.groupby("symbol", group_keys=False).apply(first_n_fills, n=5)
```

`group_keys=False` prevents pandas from adding the group key as an extra index level.

## Multi-level columns and reshaping

```python
# Long format — one row per (symbol, date)
long = pd.DataFrame({"symbol": ["A", "A", "B"], "date": [...], "close": [...]})

# Wide format — symbols as columns
wide = long.pivot(index="date", columns="symbol", values="close")

# Wide back to long
long_again = wide.stack().rename("close").reset_index()


# When you have OHLCV per symbol, MultiIndex columns are clean
wide_ohlcv = long.pivot(index="date", columns="symbol", values=["open", "high", "low", "close"])
# Access: wide_ohlcv["close"]["AAPL"]
# Or:     wide_ohlcv.loc[:, ("close", "AAPL")]
```

## Numeric work — numpy idioms

### `np.where` for conditional assignment

```python
# Pythonic
df["signal"] = np.where(df["close"] > df["sma"], 1, -1)

# Not Pythonic
df["signal"] = df.apply(
    lambda row: 1 if row["close"] > row["sma"] else -1, axis=1
)
```

### `np.select` for multi-branch

```python
conditions = [
    df["close"] > df["sma"] * 1.05,
    df["close"] < df["sma"] * 0.95,
]
choices = [1, -1]
df["signal"] = np.select(conditions, choices, default=0)
```

### Boolean masks instead of `.loc[df["x"] > 0]` chains

```python
# Pythonic
mask = (df["volume"] > 0) & (df["close"] > 0)
filtered = df[mask]

# Or use .query for simple expressions
filtered = df.query("volume > 0 and close > 0")
```

`.query` is good for static expressions; explicit masks are better when the condition is computed.

### Avoid `.iterrows` and `.itertuples`

`iterrows` is slow and copies. `itertuples` is faster but still slow. Vectorize.

```python
# Bad
returns = []
for row in df.itertuples():
    returns.append(row.close / row.prev_close - 1)
df["returns"] = returns

# Good
df["returns"] = df["close"] / df["prev_close"] - 1
```

If you genuinely need row-wise iteration (rare), prefer `df.to_numpy()` and iterate over the array.

## Performance tiers

For numeric work, the hierarchy of speed (slowest to fastest):

1. `df.iterrows()` — slow, copies each row
2. `df.itertuples()` — slow but no copy
3. `df.apply(axis=1)` — slow
4. `df["col"].apply(...)` — moderate
5. `df.assign(...)` with vectorized ops — fast
6. Pure numpy — faster
7. `numba.jit` on numpy arrays — fastest pure-Python option
8. C extensions / cython — fastest

Most problems should land at level 5 or 6. Level 7 (numba) is for tight loops over large arrays where vectorization isn't possible.

## Polars as a faster alternative

For datasets that are too slow in pandas, `polars` is 5-30x faster with a similar API:

```python
import polars as pl

result = (
    pl.read_parquet("trades.parquet")
    .filter(pl.col("volume") > 0)
    .with_columns(returns=pl.col("close").pct_change())
    .group_by("symbol")
    .agg([
        pl.col("returns").mean().alias("mean_return"),
        pl.col("returns").std().alias("std_return"),
    ])
    .sort("mean_return", descending=True)
)
```

Polars uses a lazy execution model (`pl.scan_parquet` instead of `pl.read_parquet`) for query optimization.

Don't mix pandas and polars in the same module unless there's a specific reason. Pick one.

## Memory and dtypes

### Downcast numeric types when memory matters

```python
# Memory: int64 (8 bytes) → int8 (1 byte)
df["signal"] = df["signal"].astype("int8")

# Memory: float64 (8 bytes) → float32 (4 bytes)
df["close"] = df["close"].astype("float32")
```

Only when you have millions of rows and memory is a real constraint. For small datasets, default int64/float64 is fine.

### Categorical for low-cardinality strings

```python
# Memory savings when symbol repeats many times
df["symbol"] = df["symbol"].astype("category")
```

### Use `parse_dates` to avoid post-load conversion

```python
# Good
df = pd.read_csv("trades.csv", parse_dates=["timestamp"])

# Wasteful
df = pd.read_csv("trades.csv")
df["timestamp"] = pd.to_datetime(df["timestamp"])
```

## Common gotchas

| Issue | Fix |
|---|---|
| Chained assignment `df[df.x > 0]["y"] = 1` doesn't work | Use `df.loc[df["x"] > 0, "y"] = 1` |
| `df.copy()` on a slice to avoid `SettingWithCopyWarning` | Be explicit: `subset = df[mask].copy()` |
| `pd.merge` defaults to inner join | Specify `how="left"` or `"right"` explicitly |
| Index after `groupby` is the group key, not 0..N | `.reset_index()` or `as_index=False` |
| `df.dropna()` drops any row with ANY NaN | Pass `subset=["col1", "col2"]` to be specific |
| `df.fillna(0)` masks problems silently | Investigate the NaN source before filling |
| Strings compared to NaN: `s.str.contains(...).fillna(False)` | Required because `NaN.contains(x)` is NaN, not False |
| Time-zone naive vs aware mixing | `df.index.tz_localize("UTC")` or `tz_convert("US/Eastern")` |
| `iloc` vs `loc` confusion | `iloc` is positional integer; `loc` is label |
