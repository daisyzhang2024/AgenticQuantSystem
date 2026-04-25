# Contracts — Deep Reference

Read this when constructing non-trivial contracts: dual-listed equities, futures rolls, options chains, multi-leg combos, or contract-resolution failures.

## Constructor signatures

All specialized contracts subclass `Contract` and accept positional + keyword args. The full base class:

```python
Contract(
    conId: int = 0,                     # IB's unique ID; populated by qualifyContracts
    symbol: str = "",
    secType: str = "",                  # STK, OPT, FUT, CASH, IND, FOP, CFD, BAG, ...
    lastTradeDateOrContractMonth: str = "",  # YYYYMMDD or YYYYMM
    strike: float = 0.0,
    right: str = "",                    # P/PUT/C/CALL or empty
    multiplier: str = "",
    exchange: str = "",
    primaryExchange: str = "",
    currency: str = "",
    localSymbol: str = "",
    tradingClass: str = "",
    includeExpired: bool = False,
    secIdType: str = "",                # ISIN, CUSIP, etc.
    secId: str = "",
    description: str = "",
    issuerId: str = "",
    comboLegsDescrip: str = "",
    comboLegs: list = ...,
    deltaNeutralContract: ... = None,
)
```

### Stock

```python
Stock(symbol, exchange="SMART", currency="USD", **kwargs)
Stock("AAPL", "SMART", "USD")
Stock("MSFT", "SMART", "USD", primaryExchange="NASDAQ")    # required for NASDAQ dual-listed
Stock("HSBA", "LSE", "GBP")
Stock("9988", "SEHK", "HKD")                               # Alibaba HK
```

For US ETFs and stocks, `exchange="SMART"` is the standard — IB routes intelligently. `primaryExchange` is the listing exchange and is required when "SMART" alone is ambiguous (most NASDAQ names).

### Forex

```python
Forex(pair, exchange="IDEALPRO", symbol="", currency="", **kwargs)
Forex("EURUSD")              # symbol="EUR", currency="USD"
Forex("USDJPY")
Forex("GBPCHF")
```

The `pair` shortcut splits into 3-char base/quote. For non-3-char or exotic pairs use `Forex(symbol="EUR", currency="USD")` explicitly.

### Future

```python
Future(symbol, lastTradeDateOrContractMonth, exchange, multiplier="",
       currency="USD", localSymbol="", **kwargs)

Future("ES", "20251219", "CME")                # E-mini S&P, Dec 2025
Future("NQ", "202512", "CME")                  # E-mini Nasdaq, Dec 2025 (month form)
Future("CL", "20251120", "NYMEX")              # WTI Crude
Future("ZN", "20251219", "CBOT")               # 10Y Treasury Note
```

`lastTradeDateOrContractMonth`:
- `YYYYMMDD` — exact last trading date
- `YYYYMM` — contract month (IB resolves to the standard expiry)

### ContFuture

Continuous front-month future (rolls automatically):

```python
ContFuture("ES", "CME")
ContFuture("CL", "NYMEX")
```

Use for backtesting and historical analysis where you want a continuous price series. **Do not use ContFuture for live trading** — orders submitted against `CONTFUT` are rejected; you must place orders on a specific expiry.

Pattern: pull historical data from `ContFuture`, place live orders on the qualified `Future` for the current front month.

### Option

```python
Option(symbol, lastTradeDateOrContractMonth, strike, right, exchange="SMART",
       multiplier="100", currency="USD", **kwargs)

Option("SPY", "20251219", 500, "C", "SMART")    # SPY Dec 19 2025 $500 Call
Option("AAPL", "20251121", 200, "P", "SMART")   # AAPL Nov 21 2025 $200 Put
```

`right`: `"C"` or `"CALL"` for calls, `"P"` or `"PUT"` for puts.

For futures options, use `FuturesOption` instead with a `multiplier` matching the underlying future.

### Options chain

To get all available strikes/expirations for an underlying:

```python
underlying = Stock("SPY", "SMART", "USD")
ib.qualifyContracts(underlying)

chains = ib.reqSecDefOptParams(
    underlyingSymbol=underlying.symbol,
    futFopExchange="",                          # blank for stock options
    underlyingSecType=underlying.secType,
    underlyingConId=underlying.conId,
)

# chains is a list (one per exchange). For SPY, take SMART:
chain = next(c for c in chains if c.exchange == "SMART")
print(chain.expirations)        # list of "YYYYMMDD" strings
print(chain.strikes)             # list of floats
print(chain.tradingClass)
print(chain.multiplier)
```

The chain returns expirations and strikes separately — the cartesian product is huge but most combinations exist. To get tradable contracts, build `Option` objects and qualify them in batches:

```python
expiry = "20251219"
candidates = [Option("SPY", expiry, k, "C", "SMART") for k in chain.strikes if 480 <= k <= 520]
ib.qualifyContracts(*candidates)
candidates = [c for c in candidates if c.conId]   # drop unqualified
```

### Crypto

```python
Crypto("BTC", "PAXOS", "USD")
Crypto("ETH", "PAXOS", "USD")
```

IB offers crypto via Paxos. The exchange must be `"PAXOS"`. Crypto contracts only support `whatToShow="MIDPOINT"` for historical data (no `TRADES`).

### Other types

- `CFD("IBUS30", exchange="SMART", currency="USD")` — Contract for Difference
- `Index("SPX", "CBOE", "USD")` — Index (e.g., for option underlyings)
- `Bond(secIdType="ISIN", secId="US03076KAA60", exchange="SMART", currency="USD")` — Bond by ISIN/CUSIP
- `Commodity("XAUUSD", "SMART", "USD")` — Commodity (gold)
- `MutualFund(symbol="VFINX", currency="USD", exchange="FUNDSERV")` — Mutual fund
- `Warrant(...)` — Warrant
- `Bag(symbol, currency, exchange, comboLegs=[...])` — Combo/spread

## Qualification — the critical step

`ib.qualifyContracts(*contracts)` is blocking, mutates contracts in place, and returns the list of those successfully qualified. It populates `conId`, `tradingClass`, `multiplier`, etc. by calling `reqContractDetails` under the hood.

```python
contracts = [Stock(s, "SMART", "USD") for s in ["AAPL", "MSFT", "GOOG"]]
qualified = ib.qualifyContracts(*contracts)
print(len(qualified), "of", len(contracts), "qualified")

# Unqualified contracts retain conId=0 and won't work for orders/data requests
for c in contracts:
    assert c.conId, f"Failed to qualify {c}"
```

Failure modes:
- **Unknown contract** (errorCode 200): symbol/exchange/currency combo doesn't match anything. Check capitalization, exchange code, currency.
- **Ambiguous contract** (multiple matches): `qualifyContracts` logs a warning and returns the contract unmodified. Add `primaryExchange` or `secId`/`localSymbol` to disambiguate.

## Contract details — full instrument metadata

```python
details = ib.reqContractDetails(contract)        # returns List[ContractDetails]
for d in details:
    print(d.contract.localSymbol, d.minTick, d.priceMagnifier, d.tradingHours)
```

`ContractDetails` includes tick size, trading hours, time zone, valid order types, market rule IDs, and more. Useful for building defensive code that respects exchange-specific constraints (e.g., minimum tick size when constructing limit prices).

## Multi-leg combos (Bag)

For spreads, calendars, butterflies, etc., construct a `Bag` with `ComboLeg` legs. Each leg references a `conId` (so qualify component contracts first):

```python
from ib_insync import Bag, ComboLeg

# Vertical call spread on SPY
long_leg = Option("SPY", "20251219", 500, "C", "SMART")
short_leg = Option("SPY", "20251219", 510, "C", "SMART")
ib.qualifyContracts(long_leg, short_leg)

bag = Bag(
    symbol="SPY",
    exchange="SMART",
    currency="USD",
    comboLegs=[
        ComboLeg(conId=long_leg.conId, ratio=1, action="BUY", exchange="SMART"),
        ComboLeg(conId=short_leg.conId, ratio=1, action="SELL", exchange="SMART"),
    ],
)
# Place a limit order for the net debit
order = LimitOrder("BUY", 1, lmtPrice=2.50)
trade = ib.placeOrder(bag, order)
```

Bag orders are net-priced — `lmtPrice` is the net debit/credit, not per-leg.

## Searching for contracts

```python
descriptions = ib.reqMatchingSymbols("APP")     # search by partial symbol or name
for d in descriptions:
    print(d.contract.symbol, d.contract.secType, d.contract.primaryExchange)
```

Returns up to ~20 matches. Useful for ticker lookup tools.
