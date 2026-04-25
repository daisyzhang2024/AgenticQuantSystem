# Portfolio.from_signals — Deep Reference

Read this when the task involves stops beyond a single SL/TP, signal conflicts, custom signal functions, or order types beyond market.

## Stop configuration

### Stop types

| Param | Description |
|---|---|
| `sl_stop` | Hard stop loss as fraction of entry price |
| `tsl_stop` | Trailing stop loss — moves up with favorable price |
| `tsl_th` | Activation threshold for `tsl_stop` (won't trail until reached) |
| `tp_stop` | Take profit as fraction of entry price |
| `td_stop` | Time stop — exit after N bars |
| `dt_stop` | Datetime stop — exit at a specific date/time |

### `delta_format`

Controls how stop values are interpreted:

- `"percent"` (default) — `0.05` means 5% from entry
- `"absolute"` — `0.05` means $0.05 from entry
- `"target"` — value is the absolute target price (rare)

### `stop_exit_price`

- `"stop"` (default) — fill at the stop level itself (realistic for limit-stop orders)
- `"close"` — fill at the bar's close price (gappy, more pessimistic)

### Stop ladders

Pass an array for multi-tier stops:

```python
pf = vbt.Portfolio.from_signals(
    close, entries, exits,
    sl_stop=np.array([[0.02, 0.05, 0.10]]),   # 3 stop levels
    stop_ladder="uniform",                     # "uniform" or "weighted"
    freq="1D",
)
```

Ladder modes:
- `"disabled"` — single stop (default)
- `"uniform"` — split position equally across levels
- `"weighted"` — supply weights via separate array

### Stop conflict modes

When stops collide with signals or each other:

- `upon_stop_update` — `"override"` (default), `"keep"`, `"override_nan"`
- `upon_adj_stop_conflict` / `upon_opp_stop_conflict` — how SL/TP interact when both could trigger

## Signal conflict resolution

When `entries[t] = True` and `exits[t] = True` simultaneously:

- `upon_long_conflict` — `"ignore"` (default), `"entry"`, `"exit"`, `"adjacent"`, `"opposite"`
- `upon_short_conflict` — same options for shorts
- `upon_dir_conflict` — when direction signals disagree (`"both"` mode)
- `upon_opposite_entry` — `"reversereduce"` (default closes & opens opposite), `"reverse"`, `"close"`, `"closereduce"`, `"ignore"`

`"reversereduce"` is what most "signal flip" strategies want — exit current and enter opposite in one bar.

## Order types

```python
pf = vbt.Portfolio.from_signals(
    close, entries, exits,
    order_type="limit",          # "market" (default), "limit"
    limit_delta=0.001,           # 10 bps below entry signal price
    limit_tif=5,                 # time-in-force in bars; -1 = GTC
    limit_expiry=...,            # absolute datetime expiry
    limit_reverse=False,
)
```

Limit orders introduce realism — they may not fill. Track `pf.orders.count()` vs entry signal count to see fill rate.

## Custom signal functions (signal_func_nb)

For strategies where entries/exits depend on portfolio state (current position, cash, equity), boolean arrays aren't enough. Pass a numba-jitted signal function:

```python
@vbt.njit
def signal_func_nb(c, fast_ma, slow_ma):
    # c is SignalContext: c.i (bar), c.col (column), c.last_position[c.col]
    is_long = c.last_position[c.col] > 0
    cross_up = fast_ma[c.i, c.col] > slow_ma[c.i, c.col] and \
               fast_ma[c.i-1, c.col] <= slow_ma[c.i-1, c.col]
    cross_dn = fast_ma[c.i, c.col] < slow_ma[c.i, c.col] and \
               fast_ma[c.i-1, c.col] >= slow_ma[c.i-1, c.col]
    return cross_up and not is_long, cross_dn and is_long, False, False
    # returns: long_entry, long_exit, short_entry, short_exit

pf = vbt.Portfolio.from_signals(
    close=close,
    signal_func_nb=signal_func_nb,
    signal_args=(fast_ma.values, slow_ma.values),
    freq="1D",
)
```

Use this only when state-dependent. For pure indicator crossovers, boolean arrays are simpler and faster.

## Position sizing variants

```python
# Volatility-targeted sizing
target_vol = 0.10
realized_vol = close.pct_change().rolling(20).std() * np.sqrt(252)
size = (target_vol / realized_vol).clip(0, 1)
pf = vbt.Portfolio.from_signals(
    close, entries, exits,
    size=size,
    size_type="percent",
    freq="1D",
)

# Fixed dollar risk per trade (size based on stop distance)
risk_per_trade = 1000  # dollars
stop_distance = close * 0.02  # 2% stop
size_units = risk_per_trade / stop_distance
pf = vbt.Portfolio.from_signals(
    close, entries, exits,
    size=size_units,
    size_type="amount",
    sl_stop=0.02,
    freq="1D",
)
```

## Leverage

```python
pf = vbt.Portfolio.from_signals(
    close, entries, exits,
    leverage=2.0,
    leverage_mode="lazy",        # "lazy" (default) or "eager"
    init_cash=100_000,
    freq="1D",
)
```

`"lazy"` uses leverage only when needed (when free cash insufficient). `"eager"` always uses leverage up to the cap.

## Logging

```python
pf = vbt.Portfolio.from_signals(close, entries, exits, log=True, freq="1D")
print(pf.logs.records_readable)   # every order attempt with reject reasons
```

Useful for debugging — shows why orders were rejected (insufficient cash, partial fills, stop hits).
