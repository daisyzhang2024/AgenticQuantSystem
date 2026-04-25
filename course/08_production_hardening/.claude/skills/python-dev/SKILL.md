---
name: python-dev
description: Write clean, idiomatic, professional Python code. Use whenever the task involves writing or modifying Python — scripts, modules, libraries, data pipelines, trading strategies, notebooks, or any code where the output language is Python. Enforces a specific style: Black formatting, PEP 8 compliance, modern Python (3.10+) typing, single-line docstrings by default, comments only for non-obvious functional or domain logic (never narrating what the code already shows), functional style with minimal classes, and explicitly non-defensive coding (trust inputs at internal boundaries, validate only at system edges). Triggers on requests like "write a Python function/script/module to do X", "refactor this Python code", "implement Y in Python", or any code task targeting Python. Aligns with Black, ruff, mypy strict mode, and the Zen of Python. Do NOT use for non-Python languages or for build/deployment tasks that are mostly tooling configuration.
---

# Python Development

This skill is opinionated. The Python it produces should pass `black`, `ruff`, and `mypy --strict` without further changes, and should look like it was written by a senior engineer who values reading clarity over cleverness or premature flexibility.

## Default mental model

Most LLM-written Python is over-engineered: too many classes, too much defensive validation, comments that narrate obvious code, "what if" branches that will never fire. This skill pushes the opposite direction.

When in doubt, prefer:

- A function over a class
- A flat call over a nested abstraction
- Trusting the input over validating it
- Letting errors propagate over catching them
- Domain-meaningful comments over construct-narrating comments
- Concrete code over speculative flexibility

The Zen of Python (`import this`) is the north star. The lines most violated by LLM-written Python:

> **Errors should never pass silently. Unless explicitly silenced.** — over-broad `except Exception`
> **Flat is better than nested.** — premature class hierarchies and deep `if` trees
> **Simple is better than complex.** — clever one-liners that obscure intent
> **Special cases aren't special enough to break the rules.** — pages of `if isinstance(...)` defending against type mismatches
> **There should be one-- and preferably only one --obvious way to do it.** — five different ways to read a CSV in the same module

## Formatting — Black

All code passes through Black. Line length 88, double quotes, trailing commas in multi-line collections.

```python
config = {
    "name": "strategy",
    "version": "1.0",
    "enabled": True,
}


def fetch_bars(
    symbol: str,
    start: dt.date,
    end: dt.date,
    bar_size: str = "1d",
) -> pd.DataFrame: ...
```

Don't manually format — write code that Black would produce. Two blank lines between top-level definitions, one between methods.

## Imports

Three groups, separated by a blank line: stdlib, third-party, local. Alphabetized within each group. Never `from x import *` in modules.

```python
import datetime as dt
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from myproject.config import settings
from myproject.data import load_bars
```

Use `import x` for namespace clarity; `from x import y` for things you call frequently. Standard aliases only: `np`, `pd`, `plt`, `dt`. Don't invent new aliases.

Lazy imports (inside a function) only when the dependency is heavy and conditionally needed (`tensorflow`, `torch`) or to break a circular import.

## Naming

- Variables, functions, modules: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Classes (when used): `PascalCase`
- Module-private: `_leading_underscore`
- `__double_underscore` only when needed for name mangling in subclasses

Names are descriptive. Industry-standard short names are fine in their normal context: `df`, `sr`, `ax`, `i`, `j`, `k`. Beyond those, spell things out:

```python
# Bad
def calc_sr(rt, rf=0):
    return rt.mean() / rt.std() * np.sqrt(252)

# Good
def annualized_sharpe(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Annualized Sharpe ratio assuming 252 trading days."""
    excess = returns - risk_free_rate / 252
    return excess.mean() / excess.std() * np.sqrt(252)
```

## Functions over classes

Default to functions. A class earns its place only when **all** of these hold:

1. State and operations on that state are bundled
2. There are 2+ operations sharing the state
3. Alternatives (closures, dataclasses, modules) would be worse

What rarely needs to be a class:

- "Calculator", "Manager", "Helper", "Service" — name smells, almost always functions
- Single-method classes — write the function
- Pure data containers — use `@dataclass`
- One-shot transformations — use a function
- Anything where you'd write `c = MyClass(); c.run(args)` — just write `run(args)`

What benefits from a class:

- Genuinely stateful machines — order book, connection pool, iterator with mutable cursor
- Implementations of standard interfaces — `__iter__`, `__enter__`, `__call__`
- Object identity that needs to track changes over time

For data + types, `@dataclass`:

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Bar:
    timestamp: dt.datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
```

`frozen=True` for value types (immutable, hashable). `slots=True` for memory savings on large collections. See `references/functional_python.md` for the full functions-vs-classes decision tree with refactor examples.

## Docstrings — single-line by default

```python
def annualized_sharpe(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Annualized Sharpe ratio assuming 252 trading days."""
    excess = returns - risk_free_rate / 252
    return excess.mean() / excess.std() * np.sqrt(252)
```

Multi-line only when the function:

- Has non-obvious return semantics (e.g., NaN treatment, units)
- Has parameters that constrain inputs ("must be sorted", "no NaNs")
- Has side effects beyond return value
- Is part of a public API documented for external consumers

Multi-line example, NumPy style:

```python
def rolling_beta(
    returns: pd.Series, market: pd.Series, window: int = 60
) -> pd.Series:
    """Rolling OLS beta of returns against market.

    Computes beta over a fixed window via cov / var. Both series must be
    aligned on the same index; mismatched bars yield NaN.

    Parameters
    ----------
    returns : pd.Series
        Asset return series, daily frequency.
    market : pd.Series
        Market return series, same index as `returns`.
    window : int, default 60
        Rolling window in bars.

    Returns
    -------
    pd.Series
        Rolling beta, NaN for the first `window - 1` observations.
    """
    cov = returns.rolling(window).cov(market)
    var = market.rolling(window).var()
    return cov / var
```

Skip docstrings entirely on trivial private helpers — type hints carry the meaning:

```python
def _is_business_day(date: dt.date) -> bool:
    return date.weekday() < 5
```

## Comments — only for non-obvious meaning

A comment must explain something the code itself cannot. Specifically:

- WHY a particular value was chosen (domain knowledge)
- WHY a non-obvious approach was taken (alternatives considered)
- What a workaround addresses (with a bug/issue reference if applicable)
- Warnings about non-obvious behavior

Never:

- Restate what the code does
- Narrate sequential steps ("Step 1: ...")
- Explain syntax
- Decorate sections with banners (`# === HELPERS ===`)

Bad — these all need to be deleted:

```python
# Loop through bars
for bar in bars:
    # Add bar to list
    result.append(bar)

# Calculate the mean of returns
mean = returns.mean()

# Check if price is positive
if price > 0:
    ...
```

Good — proper sentence case, full stops, explains domain or non-obvious decision:

```python
# Use 252 trading days for annualization (US equity convention; 250 for some ETFs).
annualized_vol = daily_std * np.sqrt(252)

# Skip the most recent month to avoid short-term reversal contamination
# (Jegadeesh-Titman 1993 momentum convention).
lookback_return = prices.pct_change(periods=12).shift(1)

# IB returns -1 for unavailable forex volume; treat as missing rather than zero.
df["volume"] = df["volume"].replace(-1, np.nan)

# Sort before drop_duplicates — pandas keeps the first occurrence by default;
# we want the latest fill per symbol.
df = df.sort_values("timestamp").drop_duplicates(subset="symbol", keep="last")
```

The test for a comment: if the underlying code line was deleted, would the comment still convey something useful? If not, drop it.

Block comments above the relevant lines are the default. Inline comments only when a single line needs a single short note.

## Type hints — modern (3.10+) syntax

Native generics, `|` for unions, `T | None` over `Optional[T]`:

```python
def load_bars(
    symbol: str,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> pd.DataFrame: ...


def aggregate(bars: list[Bar], by: str = "symbol") -> dict[str, list[Bar]]: ...
```

Avoid `from typing import List, Dict, Tuple, Optional` — use built-ins (`list`, `dict`, `tuple`) and `|`. Reach into `typing` only for things without built-in equivalents: `Callable`, `Iterator`, `Generator`, `Protocol`, `TypeVar`, `Final`, `ClassVar`.

When a return type is hard to express precisely (numpy ndarray with multiple shapes, multi-schema DataFrames), prefer the imprecise type that's still useful:

```python
def returns_matrix(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change()
```

Don't fight the type system with overload gymnastics for non-library code. Type hints are a documentation tool first; soundness second.

## Non-defensive coding — what it means in practice

Default: trust inputs at internal boundaries; validate only at system edges.

System edges = anywhere data crosses a trust boundary:

- User input (CLI args, web forms, config files)
- Network responses (broker APIs, web requests)
- File I/O (parsing CSVs, reading JSON)
- Process boundaries (subprocess output)

Internal boundaries = your own code calling your own code. No validation here.

```python
# Validation at the edge — appropriate.
def load_config(path: Path) -> Config:
    raw = json.loads(path.read_text())
    if "broker" not in raw:
        raise ValueError(f"Config missing 'broker' field: {path}")
    return Config(**raw)


# Internal — no validation, just types.
def annualized_sharpe(returns: pd.Series, risk_free_rate: float = 0.0) -> float:
    """Annualized Sharpe ratio assuming 252 trading days."""
    excess = returns - risk_free_rate / 252
    return excess.mean() / excess.std() * np.sqrt(252)
```

The over-defensive version of `annualized_sharpe` — **do not write code like this**:

```python
def annualized_sharpe(returns, risk_free_rate=0.0):
    if returns is None:
        raise ValueError("returns cannot be None")
    if not isinstance(returns, pd.Series):
        raise TypeError("returns must be a pandas Series")
    if len(returns) == 0:
        raise ValueError("returns cannot be empty")
    if returns.isnull().all():
        raise ValueError("returns cannot be all NaN")
    if not isinstance(risk_free_rate, (int, float)):
        raise TypeError("risk_free_rate must be numeric")
    if risk_free_rate < 0:
        raise ValueError("risk_free_rate cannot be negative")

    excess = returns - risk_free_rate / 252
    if excess.std() == 0:
        return 0.0
    return excess.mean() / excess.std() * np.sqrt(252)
```

Every check is wasted code. Type hints handle the type contract. If the caller passes the wrong type, the operation fails on the next line — that's fine, the traceback is informative. If returns is empty, `mean()` returns NaN — that's the right answer.

Genuine internal validation cases:

- Pre-conditions not expressible in types (sorted order, no NaN, length match)
- Invariants that, if violated, would corrupt rather than crash (use `assert` — gets stripped with `-O`)
- Edge functions in a library that other people will call (validate gracefully)

For invariants, prefer `assert`:

```python
def merge_aligned(left: pd.DataFrame, right: pd.DataFrame) -> pd.DataFrame:
    """Element-wise merge of two DataFrames; assumes index alignment."""
    assert left.index.equals(right.index), "indexes must be identical"
    return left.combine_first(right)
```

## Error handling

Default: let errors propagate.

Catch only exceptions you can handle. The handler must do something meaningful — not just log and continue with bad state.

```python
# Good — recovery strategy that addresses the specific failure.
try:
    bars = ib.reqHistoricalData(contract, ...)
except RequestError as e:
    if e.code == 162:
        ib.sleep(5)
        bars = ib.reqHistoricalData(contract, ...)
    else:
        raise


# Good — failure expected at this boundary.
try:
    config = load_config(config_path)
except FileNotFoundError:
    config = default_config()


# Bad — except too broad, action is meaningless.
try:
    do_thing()
except Exception as e:
    print(f"error: {e}")
    # ... and then continues as if nothing happened
```

Never catch bare `except:` or `except Exception:` outside the very top level (a CLI entry point that wants to log and exit cleanly is the rare exception).

Don't translate exceptions ("re-raising as my custom error") unless the new type adds information the caller can act on.

`finally` for cleanup. Prefer context managers (`with`) for resources.

## File I/O — pathlib

```python
from pathlib import Path

# Good
data_dir = Path("data")
csv_path = data_dir / "trades" / "2024.csv"
csv_path.write_text(df.to_csv())

# Avoid
import os
csv_path = os.path.join("data", "trades", "2024.csv")
with open(csv_path, "w") as f:
    f.write(df.to_csv())
```

Useful methods: `.exists()`, `.is_file()`, `.is_dir()`, `.glob()`, `.iterdir()`, `.read_text()`, `.write_text()`, `.read_bytes()`, `.write_bytes()`, `.with_suffix()`, `.parent`, `.name`, `.stem`.

## Strings — f-strings only

```python
# Good
log.info(f"loaded {len(bars)} bars for {symbol}")
path = Path(f"data/{symbol}_{date:%Y%m%d}.csv")

# Never
log.info("loaded {} bars for {}".format(len(bars), symbol))
log.info("loaded %d bars for %s" % (len(bars), symbol))
```

For logging, lazy `%` formatting is acceptable when the message is expensive AND likely filtered out by log level. In practice, f-strings are fine for >99% of code.

## Logging — never `print` in modules

Modules use `logging`. Scripts and notebooks may use `print` when output IS the purpose.

```python
import logging

log = logging.getLogger(__name__)


def fetch_bars(symbol: str, start: dt.date, end: dt.date) -> pd.DataFrame:
    log.info("fetching %s bars from %s to %s", symbol, start, end)
    ...
```

Logging configuration belongs in entry points (`if __name__ == "__main__":` block, CLI runner, app factory), never inside library modules.

## Pythonic idioms — quick reference

**Comprehensions over loops** when transforming:

```python
# Good
filled = [b for b in bars if b.volume > 0]
prices = {b.symbol: b.close for b in bars}

# Avoid
filled = []
for b in bars:
    if b.volume > 0:
        filled.append(b)
```

**Generator expressions** when consuming a stream:

```python
total_volume = sum(b.volume for b in bars)
```

**`dict.get` with default** over presence-then-fetch:

```python
# Good
broker = config.get("broker", "ib")

# Avoid
broker = config["broker"] if "broker" in config else "ib"
```

**Unpacking and pattern matching** (3.10+):

```python
# Unpacking
first, *rest = bars
symbol, qty, price = trade

# Pattern matching for dispatch
match event.kind:
    case "fill":
        on_fill(event)
    case "cancel":
        on_cancel(event)
    case _:
        log.warning("unknown event kind: %s", event.kind)
```

**EAFP over LBYL** (easier to ask forgiveness):

```python
# Good
try:
    return cache[key]
except KeyError:
    cache[key] = compute(key)
    return cache[key]

# Avoid
if key in cache:
    return cache[key]
else:
    cache[key] = compute(key)
    return cache[key]
```

**Walrus operator** only when it actually saves a line:

```python
# Good
while chunk := stream.read(4096):
    process(chunk)

# Bad — overuse
if (n := len(bars)) > 100:
    log.info(f"got {n} bars")
```

**Context managers** for any resource that needs cleanup:

```python
with open(path) as f:
    data = f.read()

with ib_connect(host, port) as ib:
    bars = ib.reqHistoricalData(...)
```

See `references/idioms.md` for the full Pythonic-vs-non-Pythonic catalog.

## Constants and configuration

Module-level uppercase for constants:

```python
TRADING_DAYS_PER_YEAR = 252
DEFAULT_TIMEOUT_SECONDS = 30
SUPPORTED_EXCHANGES = ("NYSE", "NASDAQ", "ARCA")
```

Configuration that varies by environment goes in env vars, surfaced through a single config object:

```python
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    broker_host: str = os.getenv("BROKER_HOST", "127.0.0.1")
    broker_port: int = int(os.getenv("BROKER_PORT", "7497"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
```

Don't sprinkle `os.getenv` calls throughout the codebase.

## Anti-patterns to refuse

| Anti-pattern | Why bad | Replace with |
|---|---|---|
| `try/except Exception: pass` | Silences everything | Catch specific or let propagate |
| `if x is not None and x != "" and len(x) > 0:` | Defensive overkill | `if x:` (truthy) or trust the input |
| `class FooManager:` with one method | Class abuse | Free function `manage_foo()` |
| `from x import *` | Pollutes namespace | Explicit imports |
| `print(...)` for debugging in modules | Survives into production | `log.debug(...)` |
| `eval()`, `exec()` on dynamic input | Security/maintenance disaster | Lookup dict, `ast.literal_eval` |
| Mutable default args (`def f(x=[]):`) | State leaks across calls | `def f(x: list \| None = None): x = x or []` |
| `getattr(obj, "x", None)` for static attrs | Type confusion | Use type hints, access directly |
| Empty `__init__.py` re-exporting everything | Implicit API | Explicit `__all__` or no re-exports |
| Single-letter names beyond i/j/k | Unreadable | Descriptive names |
| `# Get the data` above `data = get_data()` | Comment noise | Delete |
| `if isinstance(x, str): ... elif isinstance(x, int): ...` | Type dispatch | Polymorphism, `match`, or separate functions |
| `Class.staticmethod()` instead of free function | Class as namespace | Module is the namespace |

## Quick decision rules

When writing new Python code, default to:

- **Function, not class** unless you have a clear reason
- **Single-line docstring** unless you need to document constraints
- **No comment** unless you're adding domain knowledge
- **Type hints on all signatures** (parameters and return)
- **Let it raise** unless you have a specific recovery
- **`pathlib`** over `os.path`
- **f-strings** over `.format` or `%`
- **`logging`** over `print` in modules
- **Comprehensions** for transformations
- **Constants UPPER_SNAKE_CASE** at module top

## Reference files

- `references/functional_python.md` — functions-vs-classes-vs-dataclasses decision tree with worked refactoring examples
- `references/idioms.md` — Pythonic patterns catalog: comprehensions, iteration, dict, functools, itertools, pattern matching, context managers
- `references/quant_patterns.md` — pandas/numpy patterns specific to data and trading work: vectorization, method chaining, alignment, rolling windows, performance
- `references/testing.md` — pytest patterns matched to the kind of code this skill produces: parametrize, fixtures, mocking external APIs, what NOT to test
