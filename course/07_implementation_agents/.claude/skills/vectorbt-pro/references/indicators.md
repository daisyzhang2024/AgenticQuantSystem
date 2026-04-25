# Indicators — Deep Reference

Read this when computing custom indicators, parameterizing TA-Lib indicators, or chaining indicators with parameter sweeps.

## Built-in indicators

Discoverable via `vbt.IndicatorFactory.list_indicators()`. Common ones:

```python
vbt.MA.run(close, window=20)                          # Moving average (.ma output)
vbt.MSTD.run(close, window=20)                        # Rolling std (.mstd)
vbt.RSI.run(close, window=14)                         # RSI (.rsi)
vbt.BBANDS.run(close, window=20, alpha=2)             # Bollinger (.upper, .middle, .lower)
vbt.MACD.run(close, fast=12, slow=26, signal=9)       # (.macd, .signal, .hist)
vbt.ATR.run(high, low, close, window=14)              # ATR (.atr, .tr)
vbt.STOCH.run(high, low, close, k=14, d=3)            # Stochastic (.percent_k, .percent_d)
vbt.OBV.run(close, volume)                            # OBV (.obv)
vbt.OLS.run(x, y, window=20)                          # Rolling OLS regression
```

Every `.run()` returns an indicator object. Outputs are accessed as attributes (`.ma`, `.rsi`, etc.).

Built-in indicators are jitted and accept `vbt.Param` natively for grid search.

## TA-Lib indicators

If TA-Lib is installed, every TA-Lib function is available:

```python
rsi = vbt.talib("RSI").run(close, timeperiod=14).real
adx = vbt.talib("ADX").run(high, low, close, timeperiod=14).real
ichimoku = vbt.talib("ICHIMOKU").run(...)            # multiple outputs
```

To list all: `vbt.talib_func_names()`.

Output attribute name is the lowercase TA-Lib output name (`.real`, `.upperband`, etc.).

## IndicatorFactory — custom indicators

The factory wraps a function into an indicator that supports parameterization, broadcasting, and caching.

### Pattern A: from a Python function

```python
def my_signal_apply(close, window, threshold):
    sma = close.rolling(window).mean()
    return (close - sma) / sma > threshold

MySignal = vbt.IF(
    class_name="MySignal",
    short_name="mysig",
    input_names=["close"],
    param_names=["window", "threshold"],
    output_names=["signal"],
).with_apply_func(my_signal_apply, takes_1d=False)

ind = MySignal.run(close, window=[10, 20, 50], threshold=[0.01, 0.02])
ind.signal     # boolean array; columns are (window, threshold) MultiIndex
```

### Pattern B: jitted (faster on large grids)

```python
@vbt.njit
def my_signal_nb(close_1d, window, threshold):
    out = np.full(close_1d.shape[0], False)
    for i in range(window, close_1d.shape[0]):
        sma = np.mean(close_1d[i-window:i])
        out[i] = (close_1d[i] - sma) / sma > threshold
    return out

MySignal = vbt.IF(
    class_name="MySignal",
    input_names=["close"],
    param_names=["window", "threshold"],
    output_names=["signal"],
).with_apply_func(my_signal_nb, takes_1d=True)
```

`takes_1d=True` tells VBT to call the function once per column with 1d arrays. `takes_1d=False` (default) passes the full 2d array.

### Pattern C: from an expression

```python
RSI_OB = vbt.IF.from_expr(
    "RSI(close, window) > overbought",
    short_name="rsi_ob",
)
ind = RSI_OB.run(close, window=14, overbought=70)
```

Concise for one-liners; compiles to a numba kernel.

## Parameter combinatorics with vbt.Param

```python
# Cartesian product (default)
ma = vbt.MA.run(close, window=vbt.Param([10, 20, 50]))   # 3 columns per asset

# Two parameters — full grid
fast = vbt.MA.run(close, window=vbt.Param([5, 10, 20]))
slow = vbt.MA.run(close, window=vbt.Param([50, 100, 200]))
# crossed_above broadcasts: 3 × 3 = 9 combos per asset

# Conditional grids — fast must be < slow
fast = vbt.MA.run(close, window=vbt.Param([5, 10, 20, 50], condition="x < slow_window"))
slow = vbt.MA.run(close, window=vbt.Param([20, 50, 100, 200], name="slow_window"))

# Random subset of grid
windows = vbt.Param([5, 10, 20, 50, 100, 200], random_subset=4, seed=42)

# Zip mode (one-to-one, no cartesian)
ma = vbt.MA.run(close,
    window=vbt.Param([10, 20], product=False),
    wtype=vbt.Param(["simple", "exp"], product=False))
# Produces 2 columns (10/simple, 20/exp), not 4
```

## Crossing helpers

```python
fast.vbt.crossed_above(slow)         # True at the bar where fast crosses up
fast.vbt.crossed_below(slow)         # True at the bar where fast crosses down
```

These return boolean arrays aligned to the input shape — feed directly into `entries`/`exits`.

## Combining indicators with `&`, `|`

Boolean arrays compose naturally:

```python
entries = (rsi < 30) & (close > sma_50) & macd.macd.vbt.crossed_above(macd.signal)
exits   = (rsi > 70) | close.vbt.crossed_below(sma_200)
```

When components have different parameter grids, broadcasting expands automatically — so `(rsi_grid < 30) & (sma_grid_signal)` yields the cartesian product of both grids.

## Caching

VBT caches indicator outputs by argument hash. When sweeping the same parameters across many backtest runs (e.g., walk-forward), the same indicator computation isn't repeated. Disable with `vbt.settings["caching"]["disable"] = True` if memory is tight.
