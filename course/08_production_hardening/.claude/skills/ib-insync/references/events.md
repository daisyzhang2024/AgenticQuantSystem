# Events & Async Patterns — Deep Reference

Read this when building event-driven trading logic, auto-reconnection, multi-strategy routing, or anything that runs longer than a script-and-exit.

## eventkit basics

ib_insync uses `eventkit.Event` for all signals. Subscribe with `+=`, unsubscribe with `-=`:

```python
def on_status(trade):
    print(trade.orderStatus.status)

ib.orderStatusEvent += on_status
# ... later ...
ib.orderStatusEvent -= on_status
```

Handlers can be regular functions or coroutines (`async def`). Coroutines are scheduled on the event loop automatically.

Handlers can be filtered, mapped, debounced, etc., using eventkit's chaining operators — but for most code, simple `+=` is sufficient.

## IB-level events — full catalog

```python
ib.connectedEvent           # ()
ib.disconnectedEvent        # ()
ib.updateEvent              # ()  — fires after every network packet handled
ib.timeoutEvent             # (idlePeriod: float)

# Orders
ib.newOrderEvent            # (trade: Trade)
ib.orderModifyEvent         # (trade: Trade)
ib.cancelOrderEvent         # (trade: Trade)
ib.openOrderEvent           # (trade: Trade)
ib.orderStatusEvent         # (trade: Trade)
ib.execDetailsEvent         # (trade: Trade, fill: Fill)
ib.commissionReportEvent    # (trade: Trade, fill: Fill, report: CommissionReport)

# Account/positions
ib.updatePortfolioEvent     # (item: PortfolioItem)
ib.positionEvent            # (position: Position)
ib.accountValueEvent        # (value: AccountValue)
ib.accountSummaryEvent      # (value: AccountValue)
ib.pnlEvent                 # (entry: PnL)
ib.pnlSingleEvent           # (entry: PnLSingle)

# Market data
ib.pendingTickersEvent      # (tickers: Set[Ticker])
ib.barUpdateEvent           # (bars: BarDataList, hasNewBar: bool)

# Other
ib.scannerDataEvent         # (data: ScanDataList)
ib.tickNewsEvent            # (news: NewsTick)
ib.newsBulletinEvent        # (bulletin: NewsBulletin)
ib.errorEvent               # (reqId, errorCode, errorString, contract)
```

## Per-Trade events

Every `Trade` object exposes its own events:

```python
trade = ib.placeOrder(contract, order)
trade.statusEvent           # (trade)
trade.modifyEvent           # (trade)
trade.fillEvent             # (trade, fill)
trade.commissionReportEvent # (trade, fill, report)
trade.filledEvent           # (trade)  — fully filled
trade.cancelEvent           # (trade)  — cancel requested
trade.cancelledEvent        # (trade)  — cancellation confirmed
```

Per-trade events fire only for that specific Trade. IB-level `orderStatusEvent` fires for every trade — use whichever fits the design.

## Per-Ticker events

```python
ticker = ib.reqMktData(contract, "", False, False)
ticker.updateEvent          # (ticker)  — any tick update
ticker.tickByTickEvent      # (tick)    — only with reqTickByTickData
```

## Per-BarDataList events

```python
bars = ib.reqHistoricalData(..., keepUpToDate=True)
bars.updateEvent            # (bars, hasNewBar: bool)
```

## Pattern: error logging and triage

Always subscribe to `errorEvent` early:

```python
import logging
log = logging.getLogger("ib")

INFO_CODES = {2104, 2106, 2158, 2107, 2119, 2168, 2169}    # data farm OK / connectivity info

def on_error(reqId, errorCode, errorString, contract):
    if errorCode in INFO_CODES:
        log.debug(f"info {errorCode}: {errorString}")
    elif 1100 <= errorCode <= 1300:
        log.warning(f"connectivity {errorCode}: {errorString}")
    elif errorCode in (200, 201, 354, 420):
        log.error(f"contract/order error {errorCode}: {errorString} [{contract}]")
    else:
        log.error(f"unhandled {errorCode}: {errorString} [{contract}]")

ib.errorEvent += on_error
```

The most common informational codes (2104, 2106, 2158) fire on every connect — silence them or they'll dominate the logs.

## Pattern: auto-reconnect

TWS occasionally drops connections (overnight reset, network blip). Auto-reconnect:

```python
import asyncio

class Bot:
    def __init__(self, host="127.0.0.1", port=7497, clientId=1):
        self.ib = IB()
        self.host = host
        self.port = port
        self.clientId = clientId
        self.ib.disconnectedEvent += self.on_disconnect
        self.ib.connectedEvent += self.on_connect

    def on_disconnect(self):
        print("disconnected — reconnecting in 5s")
        asyncio.ensure_future(self.reconnect())

    def on_connect(self):
        print("connected — resubscribing")
        self.subscribe()

    async def reconnect(self):
        while not self.ib.isConnected():
            try:
                await self.ib.connectAsync(self.host, self.port, self.clientId)
            except Exception as e:
                print(f"reconnect failed: {e}")
                await asyncio.sleep(5)

    def subscribe(self):
        # Re-subscribe to all data after a reconnect
        # ...
        pass

    def run(self):
        self.ib.connect(self.host, self.port, self.clientId)
        self.subscribe()
        self.ib.run()

bot = Bot()
bot.run()
```

The `connectedEvent` fires on both initial and reconnect, so subscriptions belong in its handler.

## Pattern: throttling — never request from inside an event

Calling `ib.reqXxx` directly from an event handler can recurse and overwhelm TWS. Defer:

```python
import asyncio

pending_requests = []

def on_ticker_update(tickers):
    for ticker in tickers:
        if some_signal(ticker):
            pending_requests.append(ticker.contract)

async def request_loop():
    while True:
        if pending_requests:
            contract = pending_requests.pop(0)
            details = await ib.reqContractDetailsAsync(contract)
            print(details)
        await asyncio.sleep(0.1)

ib.pendingTickersEvent += on_ticker_update
asyncio.ensure_future(request_loop())
ib.run()
```

The handler does only cheap work (queueing); a separate coroutine drains the queue at a controlled rate.

## Pattern: condition-based wait without polling

Wait until a specific event fires, with timeout:

```python
async def wait_for_fill(trade, timeout=60):
    """Wait until trade fills or times out."""
    try:
        await asyncio.wait_for(trade.filledEvent, timeout=timeout)
    except asyncio.TimeoutError:
        ib.cancelOrder(trade.order)
        return False
    return True

# Usage in async code
filled = await wait_for_fill(trade, timeout=30)
```

Or synchronously using `ib.waitOnUpdate` and `ib.loopUntil`:

```python
for _ in ib.loopUntil(lambda: trade.isDone(), timeout=60):
    pass
```

## Async vs sync — when to use which

ib_insync exposes every request method in two flavors:
- Synchronous: `ib.reqHistoricalData(...)` — blocks the calling code, runs the loop in the background
- Asynchronous: `ib.reqHistoricalDataAsync(...)` — returns a coroutine, must be awaited

In a typical script, sync is fine. In production code that runs many parallel requests, async is much faster:

```python
# Sequential — slow
for symbol in ["SPY", "QQQ", "IWM", "DIA"]:
    contract = Stock(symbol, "SMART", "USD")
    ib.qualifyContracts(contract)
    bars = ib.reqHistoricalData(contract, "", "1 Y", "1 day", "TRADES", True)
    # ... process bars ...

# Concurrent — fast
async def fetch(symbol):
    contract = Stock(symbol, "SMART", "USD")
    await ib.qualifyContractsAsync(contract)
    return await ib.reqHistoricalDataAsync(
        contract, "", "1 Y", "1 day", "TRADES", True)

results = util.run(asyncio.gather(*(fetch(s) for s in ["SPY", "QQQ", "IWM", "DIA"])))
```

`util.run` runs an awaitable on the ib_insync event loop and returns the result.

## Pattern: graceful shutdown

```python
import signal
import sys

def shutdown(*_):
    print("shutting down...")
    if ib.isConnected():
        ib.disconnect()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

ib.connect("127.0.0.1", 7497, clientId=1)
# ... event-driven code ...
ib.run()           # blocks; SIGINT/SIGTERM trigger shutdown
```

`ib.run()` runs the asyncio loop forever. Trapping signals ensures TWS sees a clean disconnect rather than a stale connection.
