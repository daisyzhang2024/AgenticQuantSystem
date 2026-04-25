# Orders — Deep Reference

Read this when implementing non-trivial order logic: complex order types (TWAP/VWAP/MOC/MOO), trailing stops, OCA groups, conditional orders, order modification, or FA account allocation.

## Order class hierarchy

All order helpers subclass `Order`. The base class has ~80 fields covering every IB order parameter. The helpers fill in `orderType` and the price fields:

```python
MarketOrder(action, totalQuantity, **kwargs)            # orderType="MKT"
LimitOrder(action, totalQuantity, lmtPrice, **kwargs)   # orderType="LMT"
StopOrder(action, totalQuantity, stopPrice, **kwargs)   # orderType="STP", auxPrice=stopPrice
StopLimitOrder(action, totalQuantity, lmtPrice, stopPrice, **kwargs)  # "STP LMT"
```

`action` is `"BUY"` or `"SELL"`. Case matters — lowercase is rejected.

For order types without a helper, instantiate `Order` directly and set fields:

```python
# Market on close (sell at the closing print)
moc = Order(action="SELL", totalQuantity=100, orderType="MOC")

# Market on open
moo = Order(action="BUY", totalQuantity=100, orderType="MOO")

# Trailing stop (5% trail)
trail = Order(action="SELL", totalQuantity=100, orderType="TRAIL", trailingPercent=5.0)

# Trailing stop with absolute trail
trail_abs = Order(action="SELL", totalQuantity=100, orderType="TRAIL", auxPrice=2.50)

# Trailing limit
trail_limit = Order(action="SELL", totalQuantity=100, orderType="TRAIL LIMIT",
                    trailingPercent=5.0, lmtPriceOffset=0.10)

# VWAP
vwap = Order(action="BUY", totalQuantity=10000, orderType="VWAP")

# Pegged to midpoint
peg = Order(action="BUY", totalQuantity=100, orderType="PEG MID", lmtPrice=185.00)
```

Full IB order type list: https://interactivebrokers.github.io/tws-api/available_orders.html

## Time-in-force (TIF)

```python
order.tif = "DAY"            # default — expires at end of regular session
order.tif = "GTC"            # good-till-cancelled (up to 90 days)
order.tif = "IOC"            # immediate-or-cancel (any unfilled qty cancels immediately)
order.tif = "FOK"            # fill-or-kill (whole order or nothing)
order.tif = "GTD"            # good-till-date (set with goodTillDate field)
order.tif = "OPG"            # at-the-open
order.tif = "DTC"            # day-till-cancelled
```

For GTD:

```python
order.tif = "GTD"
order.goodTillDate = "20251231 16:00:00 US/Eastern"
```

## Outside RTH

```python
order = LimitOrder("BUY", 100, 185.00, outsideRth=True)
```

Required for orders intended to execute in pre-market or after-hours. Without this, limit orders sitting at the close get cancelled at session end.

## Hidden / iceberg

```python
order = LimitOrder("BUY", 10000, 185.00, hidden=True)        # hidden order (ISLAND, ARCA)
order = LimitOrder("BUY", 10000, 185.00, displaySize=500)    # iceberg — show 500 at a time
```

## Order modification

ib_insync detects modification by reusing the same `orderId`:

```python
order = LimitOrder("BUY", 100, 185.00)
trade = ib.placeOrder(contract, order)

ib.sleep(1)

# Modify: same order, different price
order.lmtPrice = 184.50
trade = ib.placeOrder(contract, order)         # treated as modify

# orderId persists; trade is the same Trade object kept live updated
```

## Bracket orders

`ib.bracketOrder` creates the three legs with correct `transmit` flags:

```python
bracket = ib.bracketOrder(
    action="BUY",                # "BUY" or "SELL" (entry direction)
    quantity=100,
    limitPrice=185.50,           # entry limit
    takeProfitPrice=195.00,      # exit on profit
    stopLossPrice=180.00,        # exit on loss
    # Any extra kwargs propagate to all three orders, e.g. tif="GTC"
)

assert bracket.parent.transmit is False
assert bracket.takeProfit.transmit is False
assert bracket.stopLoss.transmit is True

trades = [ib.placeOrder(contract, o) for o in bracket]
```

The mechanic: TWS holds the parent until the final placement (the stop-loss with `transmit=True`) arrives. At that point all three are released atomically. If the parent fills, the take-profit and stop-loss become an OCA pair — whichever fills first cancels the other.

To customize the bracket beyond the helper (e.g., stop-limit instead of stop, different TIF on entry):

```python
parent = LimitOrder("BUY", 100, 185.50, transmit=False)
parent.orderId = ib.client.getReqId()

take_profit = LimitOrder("SELL", 100, 195.00,
                         transmit=False, parentId=parent.orderId)
stop_loss = StopLimitOrder("SELL", 100, lmtPrice=179.50, stopPrice=180.00,
                           transmit=True, parentId=parent.orderId)

for o in (parent, take_profit, stop_loss):
    ib.placeOrder(contract, o)
```

## OCA (One Cancels All) groups

For independent orders that share OCA semantics (any fill cancels the rest):

```python
orders = [
    LimitOrder("BUY", 100, 180.00),         # buy on dip
    LimitOrder("BUY", 100, 175.00),         # buy on bigger dip
    LimitOrder("BUY", 100, 170.00),         # buy on capitulation
]
ib.oneCancelsAll(orders, ocaGroup="SPY-dip-ladder", ocaType=1)

# ocaType:
#   1 = cancel remaining orders with block (proportional cancellation)
#   2 = reduce remaining orders' qty proportionally
#   3 = reduce on no overfill (recommended for most cases)

for o in orders:
    ib.placeOrder(contract, o)
```

`ocaGroup` is an arbitrary string — orders with the same group are tied together.

## Conditional orders

Orders that trigger only when a condition fires:

```python
from ib_insync import PriceCondition, TimeCondition, MarginCondition

# Buy 100 MA when V crosses above $300
visa = Stock("V", "SMART", "USD")
mastercard = Stock("MA", "SMART", "USD")
ib.qualifyContracts(visa, mastercard)

condition = PriceCondition(
    conId=visa.conId,
    exch="SMART",
    isMore=True,                    # trigger when price goes above
    price=300.0,
    triggerMethod=0,                # 0=default, 1=double bid/ask, 2=last, etc.
)

order = MarketOrder("BUY", 100, conditions=[condition], conditionsCancelOrder=False)
ib.placeOrder(mastercard, order)
```

Other condition types: `TimeCondition`, `MarginCondition`, `ExecutionCondition`, `VolumeCondition`, `PercentChangeCondition`. Multiple conditions on the same order combine with `condition.conjunction = "a"` (AND) or `"o"` (OR).

## What-if (pre-trade impact)

```python
state = ib.whatIfOrder(contract, order)
print(f"Commission: {state.commission} {state.commissionCurrency}")
print(f"Init margin change: {state.initMarginChange}")
print(f"Maint margin change: {state.maintMarginChange}")
print(f"Equity change: {state.equityWithLoanChange}")
```

The order is NOT placed. Useful for risk checks before submitting.

## Cancellation

```python
ib.cancelOrder(order)                       # cancel a specific order
ib.cancelOrder(order, manualCancelOrderTime="20251225 12:00:00")   # for audit trail

ib.reqGlobalCancel()                        # cancel ALL orders, including manual TWS orders
                                            # and orders from other API clients
```

`reqGlobalCancel` is the panic button. Use sparingly.

## Querying orders

```python
ib.orders()                  # all orders this session (includes filled and cancelled)
ib.openOrders()              # only open orders this session
ib.trades()                  # all Trade objects this session
ib.openTrades()              # only open Trades this session

# From TWS (across all sessions and clients)
trades = ib.reqOpenOrders()              # this client's open orders, refreshed
trades = ib.reqAllOpenOrders()           # all clients' open orders
trades = ib.reqCompletedOrders(apiOnly=True)   # completed in last 24h
```

## Fills and executions

```python
ib.fills()                   # all fills this session
ib.executions()              # the Execution objects (subset of Fill)

# Historical executions
from ib_insync import ExecutionFilter
exec_filter = ExecutionFilter(
    clientId=0,
    acctCode="DU123456",
    time="20251220 00:00:00",   # only after this time
    symbol="SPY",
)
fills = ib.reqExecutions(exec_filter)
for f in fills:
    print(f.execution.time, f.contract.symbol, f.execution.shares,
          f.execution.price, f.commissionReport.commission)
```

## FA (Financial Advisor) allocation

For FA accounts trading on behalf of multiple sub-accounts:

```python
order.faGroup = "MyGroup"
order.faMethod = "EqualQuantity"     # or "AvailableEquity", "NetLiq", "PctChange"
# OR
order.faProfile = "MyProfile"
```

Allocation profiles are configured in TWS, then referenced by name from the order.

## Order placement flow — what actually happens

1. `placeOrder(contract, order)` returns immediately with a `Trade` object in `PendingSubmit` status
2. TWS validates and routes; status moves to `Submitted` (or `Inactive`/`Rejected`)
3. As fills arrive, `trade.fills` accumulates and `orderStatus.filled` increases
4. When `filled == totalQuantity`, status moves to `Filled` (terminal)
5. `trade.commissionReport` populates after the fill (asynchronously)

`trade.isDone()` returns True for terminal states: `Filled`, `Cancelled`, `ApiCancelled`, `Inactive`.

To wait for fills synchronously:

```python
trade = ib.placeOrder(contract, order)
while not trade.isDone():
    ib.sleep(0.1)

# Now safe to inspect trade.fills, trade.orderStatus.avgFillPrice, etc.
```

For event-driven, use `trade.filledEvent`, `trade.fillEvent`, `trade.cancelledEvent`.
