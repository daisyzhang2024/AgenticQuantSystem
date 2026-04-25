# Functional Python — Functions, Classes, Dataclasses

When to use which. The default is functions; this reference is the decision tree for the cases where something else might be warranted, plus refactor examples for code that drifted into unnecessary classes.

## The decision tree

```
Need to bundle data + behavior?
├── No → Free function (just write the function)
└── Yes
    ├── Pure data, no behavior?
    │   └── @dataclass (frozen if value type)
    ├── One operation needed?
    │   └── Free function with named arguments
    ├── Multiple ops, but no shared mutable state?
    │   └── Module-as-namespace (functions in a module)
    ├── Need a context (resource lifecycle)?
    │   └── @contextmanager OR class with __enter__/__exit__
    ├── Need to be callable like a function with config?
    │   └── functools.partial OR closure OR class with __call__
    ├── Need genuine identity / mutable state across multiple ops?
    │   └── Class is appropriate
    └── Implementing a standard protocol (iterator, file, etc.)?
        └── Class implementing __iter__ / __next__ / __enter__ etc.
```

## Name smells — these are usually functions

A class whose name ends in any of these is *probably* code that should be functions:

- `Manager` — `OrderManager`, `ConnectionManager`, `CacheManager`
- `Handler` — `ErrorHandler`, `EventHandler`
- `Service` — `DataService`, `BrokerService`
- `Helper` — `MathHelper`, `StringHelper`, `DateHelper`
- `Util` / `Utils` — `StringUtils`, `MathUtils`
- `Processor` — `DataProcessor`, `FillProcessor`
- `Calculator` — `SharpeCalculator`, `RiskCalculator`
- `Builder` (unless implementing the actual Builder pattern) — `QueryBuilder` is OK; `OrderBuilder()` with one `build()` method is not
- `Engine` — `RuleEngine`, `BacktestEngine` (sometimes legitimate, often not)
- `Executor` — `OrderExecutor`, `TaskExecutor`

The test: rename the class to `_thing` (lowercase). Does each method become a sensible free function? If yes, it should never have been a class.

## Refactor pattern 1 — `Calculator` class to functions

```python
# Bad: class as a glorified namespace
class SharpeCalculator:
    def __init__(self, risk_free_rate: float = 0.0, periods: int = 252):
        self.risk_free_rate = risk_free_rate
        self.periods = periods

    def calculate(self, returns: pd.Series) -> float:
        excess = returns - self.risk_free_rate / self.periods
        return excess.mean() / excess.std() * np.sqrt(self.periods)

    def calculate_rolling(self, returns: pd.Series, window: int) -> pd.Series:
        return returns.rolling(window).apply(self.calculate)


# Usage
calc = SharpeCalculator(risk_free_rate=0.04)
sharpe = calc.calculate(returns)
```

```python
# Good: free functions, no state to bundle
TRADING_DAYS_PER_YEAR = 252


def annualized_sharpe(
    returns: pd.Series,
    risk_free_rate: float = 0.0,
    periods: int = TRADING_DAYS_PER_YEAR,
) -> float:
    """Annualized Sharpe ratio."""
    excess = returns - risk_free_rate / periods
    return excess.mean() / excess.std() * np.sqrt(periods)


def rolling_sharpe(
    returns: pd.Series,
    window: int,
    risk_free_rate: float = 0.0,
) -> pd.Series:
    """Rolling annualized Sharpe over a fixed window."""
    return returns.rolling(window).apply(
        lambda r: annualized_sharpe(r, risk_free_rate)
    )


# Usage
sharpe = annualized_sharpe(returns, risk_free_rate=0.04)
```

The class added one ceremony layer (`calc = SharpeCalculator(...)`) and zero capability. The functions compose better, are easier to test, and don't require teaching the reader an object lifecycle.

## Refactor pattern 2 — `Manager` class to module functions

```python
# Bad: every operation needs a manager instance
class OrderManager:
    def __init__(self, ib: IB):
        self.ib = ib

    def place_market(self, contract: Contract, qty: int) -> Trade:
        return self.ib.placeOrder(contract, MarketOrder("BUY", qty))

    def place_limit(self, contract: Contract, qty: int, price: float) -> Trade:
        return self.ib.placeOrder(contract, LimitOrder("BUY", qty, price))

    def cancel_all(self) -> None:
        for trade in self.ib.openTrades():
            self.ib.cancelOrder(trade.order)


# Usage
mgr = OrderManager(ib)
trade = mgr.place_market(contract, 100)
```

```python
# Good: free functions taking ib as a parameter
def place_market(ib: IB, contract: Contract, qty: int, action: str = "BUY") -> Trade:
    """Place a market order."""
    return ib.placeOrder(contract, MarketOrder(action, qty))


def place_limit(
    ib: IB, contract: Contract, qty: int, price: float, action: str = "BUY"
) -> Trade:
    """Place a limit order."""
    return ib.placeOrder(contract, LimitOrder(action, qty, price))


def cancel_all(ib: IB) -> None:
    """Cancel every open order on the connection."""
    for trade in ib.openTrades():
        ib.cancelOrder(trade.order)


# Usage
trade = place_market(ib, contract, 100)
```

The `ib` parameter is now explicit — easier to test (pass a mock), easier to reason about, no hidden state.

## Refactor pattern 3 — `@dataclass` instead of `class`

```python
# Bad: __init__, __repr__, __eq__ written by hand
class Trade:
    def __init__(self, symbol: str, quantity: int, price: float, timestamp: dt.datetime):
        self.symbol = symbol
        self.quantity = quantity
        self.price = price
        self.timestamp = timestamp

    def __repr__(self):
        return f"Trade({self.symbol}, {self.quantity}, {self.price}, {self.timestamp})"

    def __eq__(self, other):
        if not isinstance(other, Trade):
            return False
        return (
            self.symbol == other.symbol
            and self.quantity == other.quantity
            and self.price == other.price
            and self.timestamp == other.timestamp
        )
```

```python
# Good: @dataclass writes all of that for you
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Trade:
    symbol: str
    quantity: int
    price: float
    timestamp: dt.datetime
```

`frozen=True` makes it immutable and hashable. `slots=True` reduces memory overhead — important when you have millions of these.

## Refactor pattern 4 — Closure instead of class with config

When a function needs configuration that doesn't change between calls:

```python
# Bad: class with one operational method
class PriceFormatter:
    def __init__(self, currency: str = "USD", decimals: int = 2):
        self.currency = currency
        self.decimals = decimals

    def format(self, price: float) -> str:
        return f"{self.currency} {price:.{self.decimals}f}"


fmt = PriceFormatter("EUR", 4)
print(fmt.format(123.456789))
```

```python
# Good: closure
from typing import Callable


def make_price_formatter(
    currency: str = "USD", decimals: int = 2
) -> Callable[[float], str]:
    """Build a price formatter with locked currency and precision."""

    def format_price(price: float) -> str:
        return f"{currency} {price:.{decimals}f}"

    return format_price


fmt = make_price_formatter("EUR", 4)
print(fmt(123.456789))
```

Or `functools.partial` for the same pattern with even less code:

```python
from functools import partial


def format_price(price: float, currency: str = "USD", decimals: int = 2) -> str:
    return f"{currency} {price:.{decimals}f}"


fmt = partial(format_price, currency="EUR", decimals=4)
print(fmt(123.456789))
```

## Refactor pattern 5 — `@contextmanager` instead of class with `__enter__/__exit__`

```python
# Bad: class for a one-shot resource lifecycle
class IBConnection:
    def __init__(self, host: str, port: int, client_id: int):
        self.host = host
        self.port = port
        self.client_id = client_id
        self.ib: IB | None = None

    def __enter__(self) -> IB:
        self.ib = IB()
        self.ib.connect(self.host, self.port, self.client_id)
        return self.ib

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.ib:
            self.ib.disconnect()


with IBConnection("127.0.0.1", 7497, 1) as ib:
    bars = ib.reqHistoricalData(...)
```

```python
# Good: @contextmanager from contextlib
from contextlib import contextmanager
from typing import Iterator


@contextmanager
def ib_connect(host: str, port: int, client_id: int) -> Iterator[IB]:
    """Connect to TWS/Gateway with automatic disconnect on exit."""
    ib = IB()
    ib.connect(host, port, client_id)
    try:
        yield ib
    finally:
        ib.disconnect()


with ib_connect("127.0.0.1", 7497, 1) as ib:
    bars = ib.reqHistoricalData(...)
```

Half the code, identical behavior, zero ceremony.

## When a class is genuinely the right choice

These are the cases that DO warrant a class. Each shares: real mutable state across multiple operations, with operations meaningful only in the context of that state.

### Stateful machine — order book

```python
@dataclass
class OrderBook:
    """Limit order book maintaining bid and ask sides."""

    bids: list[tuple[float, int]] = field(default_factory=list)
    asks: list[tuple[float, int]] = field(default_factory=list)

    def add(self, side: str, price: float, qty: int) -> None:
        target = self.bids if side == "BUY" else self.asks
        target.append((price, qty))
        target.sort(reverse=(side == "BUY"))

    def best_bid(self) -> tuple[float, int] | None:
        return self.bids[0] if self.bids else None

    def best_ask(self) -> tuple[float, int] | None:
        return self.asks[0] if self.asks else None

    def spread(self) -> float | None:
        if not self.bids or not self.asks:
            return None
        return self.asks[0][0] - self.bids[0][0]
```

The class earns its keep: state (`bids`, `asks`) shared across multiple operations, each meaningful only against the current book.

### Standard protocol implementation — custom iterator

```python
class BarStream:
    """Iterator over historical bars yielding (bar, days_remaining) tuples."""

    def __init__(self, bars: list[Bar]):
        self.bars = bars
        self._index = 0

    def __iter__(self) -> "BarStream":
        return self

    def __next__(self) -> tuple[Bar, int]:
        if self._index >= len(self.bars):
            raise StopIteration
        bar = self.bars[self._index]
        remaining = len(self.bars) - self._index - 1
        self._index += 1
        return bar, remaining
```

A custom iterator is one of the legitimate places for stateful classes. (Often a generator function would be cleaner — see below.)

### Generator function as alternative to iterator class

When the iterator just walks a sequence, a generator function is cleaner:

```python
def bar_stream(bars: list[Bar]) -> Iterator[tuple[Bar, int]]:
    """Yield (bar, days_remaining) over the bar list."""
    total = len(bars)
    for i, bar in enumerate(bars):
        yield bar, total - i - 1
```

Same external behavior, no class.

## Module-as-namespace pattern

Modules in Python ARE namespaces. Don't recreate that with a class:

```python
# Bad
class StringUtils:
    @staticmethod
    def strip_accents(s: str) -> str: ...

    @staticmethod
    def to_snake_case(s: str) -> str: ...
```

```python
# Good — strings.py module
def strip_accents(s: str) -> str: ...


def to_snake_case(s: str) -> str: ...


# Usage
from myproject import strings

strings.to_snake_case("FooBar")
```

The module IS the namespace. `StringUtils.to_snake_case` and `strings.to_snake_case` look identical; the class form just adds boilerplate.

## Summary checklist

Before writing `class Foo:`, ask:

- [ ] Is there mutable state?
- [ ] Are there 2+ operations sharing that state?
- [ ] Would a closure / dataclass / module / context manager be worse?
- [ ] Does the name avoid the smell list (Manager, Helper, Service, Util, Calculator, ...)?

If any answer is "no" → use a function or one of the lighter alternatives.
