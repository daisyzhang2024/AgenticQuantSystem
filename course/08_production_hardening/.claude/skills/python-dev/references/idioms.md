# Pythonic Idioms — Patterns and Anti-Patterns

The patterns a senior Python engineer reaches for, with the non-Pythonic alternatives they replace. Use as a reference when refactoring code that "works" but feels clunky.

## Comprehensions

### List comprehension over loop+append

```python
# Pythonic
fills = [t for t in trades if t.filled]
prices = [b.close for b in bars]

# Not Pythonic
fills = []
for t in trades:
    if t.filled:
        fills.append(t)
```

### Dict comprehension over loop+assign

```python
# Pythonic
quote = {b.symbol: b.close for b in bars}
inverse = {v: k for k, v in mapping.items()}

# Not Pythonic
quote = {}
for b in bars:
    quote[b.symbol] = b.close
```

### Set comprehension when uniqueness matters

```python
# Pythonic
symbols = {t.symbol for t in trades}

# Not Pythonic
symbols = set()
for t in trades:
    symbols.add(t.symbol)
```

### Generator expressions for streaming aggregation

```python
# Pythonic — no intermediate list
total = sum(b.volume for b in bars)
all_filled = all(t.filled for t in trades)
any_failed = any(t.failed for t in trades)
max_close = max(b.close for b in bars)

# Wasteful
total = sum([b.volume for b in bars])
```

The brackets create a list in memory; `sum(... for ...)` streams.

### When NOT to comprehend

If the comprehension has nested ifs, multiple branches, or side effects — use a loop:

```python
# Bad — unreadable
result = [
    process(b) if b.volume > 0 else handle_empty(b)
    for b in bars
    if b.timestamp > cutoff
    for _ in range(b.qty)
]

# Good — explicit loop
result = []
for b in bars:
    if b.timestamp <= cutoff:
        continue
    value = process(b) if b.volume > 0 else handle_empty(b)
    result.extend([value] * b.qty)
```

## Iteration

### `enumerate` for index + item

```python
# Pythonic
for i, bar in enumerate(bars):
    print(f"{i}: {bar}")

# Not Pythonic
for i in range(len(bars)):
    print(f"{i}: {bars[i]}")
```

### `zip` for parallel iteration

```python
# Pythonic
for symbol, qty in zip(symbols, quantities):
    place_order(symbol, qty)

# Not Pythonic
for i in range(len(symbols)):
    place_order(symbols[i], quantities[i])
```

`zip(strict=True)` (3.10+) raises if lengths differ — useful when alignment is required:

```python
for symbol, qty in zip(symbols, quantities, strict=True):
    ...
```

### `dict.items()` for key + value

```python
# Pythonic
for symbol, qty in positions.items():
    ...

# Not Pythonic
for symbol in positions:
    qty = positions[symbol]
    ...
```

### `itertools` for batching, chunking, pairing

```python
import itertools

# Pairs of consecutive bars
for prev_bar, curr_bar in itertools.pairwise(bars):
    ...

# Chunks of 100
for chunk in itertools.batched(symbols, 100):  # 3.12+
    process_batch(chunk)

# Group consecutive items by a key
for key, group in itertools.groupby(sorted_trades, key=lambda t: t.symbol):
    ...

# Cartesian product
for symbol, expiry in itertools.product(symbols, expiries):
    ...
```

`itertools.pairwise` (3.10+) is dramatically cleaner than `zip(bars[:-1], bars[1:])`.

## Dictionary patterns

### `dict.get` with default

```python
# Pythonic
broker = config.get("broker", "ib")

# Not Pythonic
if "broker" in config:
    broker = config["broker"]
else:
    broker = "ib"
```

### `dict.setdefault` for compute-on-first-access

```python
# Pythonic
group = trades_by_symbol.setdefault(t.symbol, []).append(t)

# Not Pythonic
if t.symbol not in trades_by_symbol:
    trades_by_symbol[t.symbol] = []
trades_by_symbol[t.symbol].append(t)
```

### `collections.defaultdict` for grouping

```python
from collections import defaultdict

# Pythonic
trades_by_symbol = defaultdict(list)
for t in trades:
    trades_by_symbol[t.symbol].append(t)

# Not Pythonic
trades_by_symbol = {}
for t in trades:
    if t.symbol not in trades_by_symbol:
        trades_by_symbol[t.symbol] = []
    trades_by_symbol[t.symbol].append(t)
```

### `collections.Counter` for counting

```python
from collections import Counter

# Pythonic
fill_counts = Counter(t.symbol for t in trades if t.filled)
top_5 = fill_counts.most_common(5)
```

### Dict merge (3.9+)

```python
# Pythonic
merged = base | overrides
config |= overrides  # in-place

# Not Pythonic
merged = {**base, **overrides}
merged = dict(base)
merged.update(overrides)
```

## Truthiness

### Empty collections are falsy

```python
# Pythonic
if not bars:
    return
if positions:
    rebalance(positions)

# Not Pythonic
if len(bars) == 0:
    return
if len(positions) > 0:
    rebalance(positions)
```

### `is None` for None checks

```python
# Pythonic
if config is None:
    config = default_config()
if value is not None:
    process(value)

# Not Pythonic — fails when value is 0, "", or empty list
if not config:
    config = default_config()
if value:
    process(value)
```

The `is None` form is required when the value could legitimately be falsy but non-None (`0`, `""`, `[]`).

## Pattern matching (3.10+)

### Dispatch on shape

```python
# Pythonic
match event:
    case {"type": "fill", "qty": qty, "price": price}:
        record_fill(qty, price)
    case {"type": "cancel", "reason": reason}:
        log_cancel(reason)
    case {"type": "error", **rest}:
        log_error(rest)
    case _:
        raise ValueError(f"unknown event: {event}")
```

### Dispatch on type

```python
# Pythonic
match order:
    case MarketOrder():
        place_market(order)
    case LimitOrder(lmtPrice=price) if price > 0:
        place_limit(order)
    case StopOrder():
        place_stop(order)
    case _:
        raise NotImplementedError(type(order).__name__)
```

Use `match` instead of long `if/elif/else` chains on type, kind, or shape.

## Functional building blocks

### `functools.partial` for fixed-argument functions

```python
from functools import partial

# Pythonic
to_decimal = partial(round, ndigits=2)
prices = [to_decimal(p) for p in raw_prices]

# More verbose
def to_decimal(p: float) -> float:
    return round(p, 2)
```

### `functools.cache` and `functools.lru_cache` for memoization

```python
from functools import cache, lru_cache


@cache  # 3.9+; equivalent to lru_cache(maxsize=None)
def trading_calendar(year: int) -> list[dt.date]: ...


@lru_cache(maxsize=128)
def expensive_lookup(key: str) -> Result: ...
```

`@cache` for purely-deterministic functions; `@lru_cache(maxsize=N)` when memory is a concern.

### `operator` module for callables

```python
from operator import attrgetter, itemgetter

# Pythonic
trades.sort(key=attrgetter("timestamp"))
quotes.sort(key=itemgetter("price"))

# Less idiomatic
trades.sort(key=lambda t: t.timestamp)
quotes.sort(key=lambda q: q["price"])
```

## Context managers

### `with` for any resource

```python
# Pythonic
with open(path) as f:
    data = f.read()

with sqlite3.connect("trades.db") as conn:
    conn.execute("INSERT INTO ...")

with ib_connect(host, port) as ib:
    bars = ib.reqHistoricalData(...)
```

### `contextlib.contextmanager` for custom managers

```python
from contextlib import contextmanager
from typing import Iterator


@contextmanager
def temporary_log_level(level: int) -> Iterator[None]:
    """Temporarily lower the root logger level for a block."""
    original = logging.root.level
    logging.root.setLevel(level)
    try:
        yield
    finally:
        logging.root.setLevel(original)


with temporary_log_level(logging.DEBUG):
    run_analysis()
```

### `contextlib.suppress` for "ignore this specific error"

```python
from contextlib import suppress

# Pythonic
with suppress(FileNotFoundError):
    Path("cache.json").unlink()

# Equivalent but noisier
try:
    Path("cache.json").unlink()
except FileNotFoundError:
    pass
```

### `ExitStack` for dynamic resource composition

```python
from contextlib import ExitStack

# Pythonic — open N files, all cleaned up
with ExitStack() as stack:
    files = [stack.enter_context(open(p)) for p in paths]
    for f in files:
        process(f)
```

## EAFP vs LBYL

Easier to Ask Forgiveness than Permission. Default to `try/except` over `if check`:

```python
# Pythonic
try:
    return cache[key]
except KeyError:
    cache[key] = compute(key)
    return cache[key]

# LBYL — Look Before You Leap; race-condition-prone, slower
if key in cache:
    return cache[key]
else:
    cache[key] = compute(key)
    return cache[key]
```

EAFP wins because:

- It's faster when the common case succeeds (one lookup, not two)
- It avoids race conditions (file exists between check and use)
- It composes with the language's exception system

LBYL is appropriate only when:

- The check is much cheaper than the operation
- The exception path would be very expensive
- The common case is failure

## Slicing

### Negative indexing

```python
# Pythonic
last = bars[-1]
last_three = bars[-3:]
without_last = bars[:-1]

# Not Pythonic
last = bars[len(bars) - 1]
last_three = bars[len(bars) - 3 : len(bars)]
```

### Slice with step

```python
# Every other bar
every_other = bars[::2]

# Reverse
reversed_bars = bars[::-1]

# Last 100 in original order
last_100 = bars[-100:]
```

## Argument unpacking

### `*args` and `**kwargs` for forwarding

```python
def with_logging(func: Callable, *args, **kwargs):
    log.info(f"calling {func.__name__}")
    return func(*args, **kwargs)
```

### Keyword-only arguments

```python
# Force callers to name the boolean — readable at the call site
def place_order(
    contract: Contract,
    qty: int,
    *,
    transmit: bool = True,
    outside_rth: bool = False,
) -> Trade: ...


# Caller MUST write transmit=False, not just False
trade = place_order(contract, 100, transmit=False)
```

The `*` separator is one of the highest-leverage Python features for readable APIs.

## String operations

### `str.startswith` / `str.endswith` accept tuples

```python
# Pythonic
if path.endswith((".csv", ".tsv", ".txt")):
    parse_text(path)

# Not Pythonic
if path.endswith(".csv") or path.endswith(".tsv") or path.endswith(".txt"):
    parse_text(path)
```

### `str.removeprefix` / `str.removesuffix` (3.9+)

```python
# Pythonic
clean = filename.removesuffix(".gz").removesuffix(".csv")

# Brittle
if filename.endswith(".csv.gz"):
    clean = filename[:-7]
```

### `f"{x=}"` debug specifier (3.8+)

```python
log.debug(f"{trade=}")
# Outputs: trade=Trade(symbol='SPY', quantity=100, price=580.5)
```

Useful for debug logging — prints the variable name AND value.

## Numerical / scientific

### `divmod` for quotient + remainder

```python
hours, minutes = divmod(total_minutes, 60)
```

### `math.isclose` for float comparison

```python
import math

# Pythonic
if math.isclose(a, b, rel_tol=1e-9):
    ...

# Bug-prone
if a == b:
    ...

# Better than == but cumbersome
if abs(a - b) < 1e-9:
    ...
```

### `statistics` for simple stats without numpy

```python
import statistics

mean = statistics.mean(values)
stdev = statistics.stdev(values)  # sample stdev
median = statistics.median(values)
```

For data work, prefer numpy/pandas — but for simple stats in non-numerical code, `statistics` avoids the numpy dependency.

## Anti-pattern reference

| Anti-pattern | Pythonic replacement |
|---|---|
| `for i in range(len(x)):` | `for i, item in enumerate(x):` |
| `if len(x) == 0:` | `if not x:` |
| `if x == None:` | `if x is None:` |
| `if type(x) == int:` | `if isinstance(x, int):` |
| `for k in d.keys():` | `for k in d:` |
| `d.has_key(k)` | `k in d` |
| `map(lambda x: x*2, items)` | `[x * 2 for x in items]` |
| `filter(lambda x: x > 0, items)` | `[x for x in items if x > 0]` |
| `reduce(operator.add, items)` | `sum(items)` |
| `"%s %s" % (a, b)` | `f"{a} {b}"` |
| `os.path.join(a, b, c)` | `Path(a) / b / c` |
| `dict([(k, v) for k, v in pairs])` | `dict(pairs)` |
| `[x for x in items]` (no transform) | `list(items)` |
| `list(map(str, items))` | `[str(x) for x in items]` |
| `sorted(x, reverse=True)[0]` | `max(x)` |
| `lambda x: x` | `operator.itemgetter(0)` or just delete |
