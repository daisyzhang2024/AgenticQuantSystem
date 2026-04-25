# Data Fetching — Deep Reference

Read this when working with historical data pagination, real-time streaming, market depth, tick-by-tick, fundamentals, scanners, or any non-trivial data request.

## Historical data — full parameter reference

```python
bars = ib.reqHistoricalData(
    contract,
    endDateTime,                # "" = now, or datetime, or "yyyyMMdd HH:mm:ss [tz]"
    durationStr,                # "60 S", "30 D", "13 W", "6 M", "10 Y"
    barSizeSetting,             # see allowed values
    whatToShow,                 # see whatToShow values
    useRTH,                     # bool: True = regular hours only
    formatDate=1,               # 1 = string in TWS local tz, 2 = UTC tz-aware datetime
    keepUpToDate=False,         # True = subscribe to live updates after history fills
    chartOptions=[],            # advanced; usually empty
    timeout=60,                 # seconds; 0 = wait indefinitely
)
```

### Allowed bar sizes

`1 secs`, `5 secs`, `10 secs`, `15 secs`, `30 secs`,
`1 min`, `2 mins`, `3 mins`, `5 mins`, `10 mins`, `15 mins`, `20 mins`, `30 mins`,
`1 hour`, `2 hours`, `3 hours`, `4 hours`, `8 hours`,
`1 day`, `1 week`, `1 month`.

Note: `mins` (plural) for everything except `1 min` (singular). IB rejects `1 mins` and `1 min`s alike.

### Allowed durationStr units

| Suffix | Unit |
|---|---|
| `S` | Seconds |
| `D` | Days |
| `W` | Weeks |
| `M` | Months |
| `Y` | Years |

Examples: `"60 S"`, `"7200 S"` (2h), `"1 D"`, `"30 D"`, `"4 W"`, `"6 M"`, `"5 Y"`.

### whatToShow values

| Value | Meaning | Notes |
|---|---|---|
| `TRADES` | Trade prints with volume | Most common for stocks/futures |
| `MIDPOINT` | Midpoint of bid/ask | No volume; required for forex |
| `BID` | Bid prices | |
| `ASK` | Ask prices | |
| `BID_ASK` | Time-weighted bid/ask | |
| `ADJUSTED_LAST` | Split- and dividend-adjusted | Stocks only |
| `HISTORICAL_VOLATILITY` | IV history | Options only |
| `OPTION_IMPLIED_VOLATILITY` | IV from option prices | Options only |
| `YIELD_BID` / `YIELD_ASK` / `YIELD_BID_ASK` / `YIELD_LAST` | Bond yields | Bonds only |
| `FEE_RATE` / `REBATE_RATE` | Securities lending data | Specific instruments |

For `SCHEDULE`, use `ib.reqHistoricalSchedule()` instead.

### Pagination — fetching long histories

IB caps a single request at the broker-imposed maximum (e.g., ~30 days for 1-min bars). For longer histories, walk `endDateTime` backward:

```python
import datetime as dt

contract = Stock("SPY", "SMART", "USD")
ib.qualifyContracts(contract)

all_bars = []
end_dt = ""                          # start from now
target_start = dt.datetime(2020, 1, 1)

while True:
    bars = ib.reqHistoricalData(
        contract,
        endDateTime=end_dt,
        durationStr="30 D",
        barSizeSetting="1 min",
        whatToShow="TRADES",
        useRTH=True,
        formatDate=2,                # UTC tz-aware
    )
    if not bars:
        break

    all_bars = list(bars) + all_bars   # prepend (bars come back chronological)

    earliest = bars[0].date
    if earliest <= target_start:
        break

    end_dt = earliest                  # next loop ends just before earliest
    ib.sleep(1)                        # rate limit: 6 historical reqs per 2s

import pandas as pd
df = util.df(all_bars)
df = df.drop_duplicates(subset="date").sort_values("date").reset_index(drop=True)
```

Rate limits (approximate, undocumented):
- ~6 historical data requests per 2-second window per contract
- ~60 simultaneous historical subscriptions per connection

Hitting the limit triggers errorCode 162 ("Historical Market Data Service error"). Sleep and retry.

### Earliest available date

```python
earliest = ib.reqHeadTimeStamp(contract, whatToShow="TRADES", useRTH=True, formatDate=2)
print(f"SPY data goes back to {earliest}")
```

Useful for bounded pagination loops — stop when `bars[0].date <= earliest`.

### keepUpToDate — historical + live

```python
bars = ib.reqHistoricalData(
    contract, endDateTime="", durationStr="1 D",
    barSizeSetting="1 min", whatToShow="TRADES", useRTH=False,
    keepUpToDate=True,
)

def on_bar_update(bars, has_new_bar):
    if has_new_bar:
        print(f"new bar: {bars[-1]}")
    else:
        print(f"updated bar: {bars[-1]}")

bars.updateEvent += on_bar_update
ib.run()                                # block forever; or use ib.sleep loop
```

`endDateTime` must be `""` when `keepUpToDate=True`.

To stop: `ib.cancelHistoricalData(bars)`.

## Live market data (reqMktData)

```python
ticker = ib.reqMktData(
    contract,
    genericTickList="",          # e.g., "100,101,104,106,165,221,225,233,236,258,293,294,295,318,375,411,456,588"
    snapshot=False,              # True = one-time snapshot (still returns Ticker)
    regulatorySnapshot=False,    # NBBO snapshot (may incur fee)
    mktDataOptions=[],
)
```

### Generic tick list

Comma-separated integer codes. The most useful:

| Code | Populates |
|---|---|
| 100 | `putVolume`, `callVolume` (options) |
| 101 | `putOpenInterest`, `callOpenInterest` |
| 104 | `histVolatility` |
| 106 | `impliedVolatility` |
| 165 | 13/26/52-week high/low, `avVolume` |
| 221 | `markPrice` |
| 225 | `auctionVolume`, `auctionPrice`, `auctionImbalance` |
| 233 | RTVolume: `last`, `lastSize`, `rtVolume`, `rtTime`, `vwap` |
| 236 | `shortableShares` |
| 258 | `fundamentalRatios` |
| 293 | `tradeCount` |
| 294 | `tradeRate` |
| 295 | `volumeRate` |
| 375 | `rtTradeVolume` |
| 411 | `rtHistVolatility` |
| 456 | `dividends` |
| 588 | `futuresOpenInterest` |

Example — fetch RTVolume and shortable shares:

```python
ticker = ib.reqMktData(contract, "233,236", False, False)
ib.sleep(2)
print(f"RT volume: {ticker.rtVolume}, shortable: {ticker.shortableShares}")
```

### Market data type

```python
ib.reqMarketDataType(1)      # 1 = Live (requires subscription)
ib.reqMarketDataType(2)      # 2 = Frozen (last value before close)
ib.reqMarketDataType(3)      # 3 = Delayed (15-min delay; free for US equities)
ib.reqMarketDataType(4)      # 4 = Delayed-Frozen
```

For development without a paid subscription, set `ib.reqMarketDataType(3)` once after connecting. Delayed ticks have separate field names (`delayedBid`, `delayedAsk`, etc.) but `marketPrice()` falls back through them automatically.

### Cancelling

```python
ib.cancelMktData(contract)       # MUST pass the same contract object used to subscribe
```

The library matches by `id(contract)`, so a new `Stock("SPY", ...)` instance won't match a prior subscription.

## Tick-by-tick data

For every print (much higher data rate than `reqMktData`):

```python
ticker = ib.reqTickByTickData(
    contract,
    tickType="Last",            # "Last", "AllLast", "BidAsk", "MidPoint"
    numberOfTicks=0,            # 0 = unlimited stream
    ignoreSize=False,           # True = ignore ticks that only update size
)

def on_tick(tick):
    print(tick)

ticker.tickByTickEvent += on_tick
```

`tickByTickEvent` fires once per tick. `ticker.tickByTicks` accumulates the recent buffer.

## Real-time bars (5-second)

```python
bars = ib.reqRealTimeBars(
    contract,
    barSize=5,                  # MUST be 5 (only supported value)
    whatToShow="TRADES",
    useRTH=False,
)

def on_bar(bars, has_new_bar):
    print(f"5s bar: {bars[-1]}")

bars.updateEvent += on_bar
```

Cancel: `ib.cancelRealTimeBars(bars)`.

## Market depth (Level 2)

```python
ticker = ib.reqMktDepth(
    contract,
    numRows=5,                  # depth on each side; 5 max for most exchanges
    isSmartDepth=False,         # True = consolidated across exchanges
)
ib.sleep(2)
for level in ticker.domBids:
    print(f"BID {level.price} x {level.size}")
for level in ticker.domAsks:
    print(f"ASK {level.price} x {level.size}")
```

Depth requires a market data subscription that includes Level 2.

Cancel: `ib.cancelMktDepth(contract, isSmartDepth=False)`.

## Historical ticks

For tick-resolution historical data (one second time resolution):

```python
ticks = ib.reqHistoricalTicks(
    contract,
    startDateTime="20251220 09:30:00 US/Eastern",
    endDateTime="",              # one of start/end is blank
    numberOfTicks=1000,          # 1000 max per request
    whatToShow="Trades",         # "Bid_Ask", "Midpoint", "Trades"
    useRth=True,
)
```

## Fundamentals

```python
xml = ib.reqFundamentalData(
    contract,
    reportType="ReportSnapshot",   # see options
)
```

`reportType` values:
- `ReportSnapshot` — company overview
- `ReportsFinSummary` — financial summary
- `ReportsOwnership` — ownership
- `ReportsFinStatements` — full financial statements
- `RESC` — analyst estimates
- `CalendarReport` — corporate calendar (earnings, dividends)

Returns XML string — parse with the project's preferred XML library.

## Scanner

```python
from ib_insync import ScannerSubscription

# Discover available scan codes/locations
xml = ib.reqScannerParameters()
# (parse XML or use known scan codes)

sub = ScannerSubscription(
    instrument="STK",
    locationCode="STK.US.MAJOR",
    scanCode="TOP_PERC_GAIN",        # or HOT_BY_VOLUME, HIGH_OPEN_GAP, etc.
    abovePrice=5.0,
    aboveVolume=1_000_000,
    numberOfRows=20,
)

results = ib.reqScannerData(sub)
for row in results:
    print(row.rank, row.contractDetails.contract.symbol)
```

For live-updating scans use `ib.reqScannerSubscription(sub)` and subscribe to `dataList.updateEvent`.

## News

```python
# Subscribe to news bulletins (TWS-wide)
ib.reqNewsBulletins(allMessages=True)
ib.newsBulletinEvent += lambda b: print(b.message)

# Get available news providers
providers = ib.reqNewsProviders()        # [NewsProvider(code='BZ', name='Benzinga'), ...]

# Subscribe to news for a specific contract
contract = Stock("AAPL", "SMART", "USD")
ib.qualifyContracts(contract)
ticker = ib.reqMktData(contract, "mdoff,292", False, False)
ticker.tickNewsEvent += lambda news: print(news.headline)

# Historical news headlines
news = ib.reqHistoricalNews(
    conId=contract.conId,
    providerCodes="BZ+FLY+DJ-N+DJ-RT",
    startDateTime="2025-12-01",
    endDateTime="2025-12-25",
    totalResults=100,
)
for article in news.historicalNews:
    print(article.time, article.headline)
```

## Common errors and recovery

| Code | Meaning | Action |
|---|---|---|
| 162 | Historical data service error / rate limit | Sleep 5s, retry |
| 165 | Historical market data farm connection | Wait for reconnect (1102 fires) |
| 200 | No security definition | Bad contract — check symbol/exchange |
| 354 | Requested market data is not subscribed | Set `reqMarketDataType(3)` for delayed |
| 366 | No historical data query found | Request was cancelled before completion |
| 420 | Invalid order: contract is not eligible | Some tickers are API-blocked (e.g., OTC pink sheets) |
| 10090 | Part of requested market data is not subscribed | Subset returned; some fields will be NaN |
