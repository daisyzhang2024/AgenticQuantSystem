"""
ib_insync — Place order template.

Demonstrates the full order lifecycle: build contract, qualify, what-if check,
place, monitor to terminal state, report fills. Defaults to a small paper-account
limit order on SPY. Adjust SYMBOL, ACTION, QUANTITY, ORDER_TYPE before running.

Run: python place_order_template.py
"""

from __future__ import annotations

import logging
import sys

from ib_insync import IB, Stock, MarketOrder, LimitOrder, util

# -----------------------------------------------------------------------------
# CONFIG
# -----------------------------------------------------------------------------

HOST = "127.0.0.1"
PORT = 7497              # 7497 = TWS Paper. NEVER set to 7496 or 4001 without intent.
CLIENT_ID = 3

# Order spec
SYMBOL = "SPY"
PRIMARY_EXCHANGE = "ARCA"
ACTION = "BUY"           # "BUY" or "SELL" — case matters
QUANTITY = 1
ORDER_TYPE = "LIMIT"     # "MARKET" or "LIMIT"
LIMIT_OFFSET_PCT = 0.999  # for LIMIT: place at market * this multiplier (0.999 = 10bp below)

# Safety
DRY_RUN = True           # True = whatIf only, no actual order; flip to False to place

log = logging.getLogger(__name__)


# -----------------------------------------------------------------------------
# ERROR HANDLING
# -----------------------------------------------------------------------------

INFO_CODES = {2104, 2106, 2158, 2107, 2119, 2168, 2169}


def on_error(reqId, errorCode, errorString, contract):
    if errorCode in INFO_CODES:
        return
    log.error(f"error {errorCode}: {errorString} [{contract}]")


# -----------------------------------------------------------------------------
# ORDER BUILD
# -----------------------------------------------------------------------------

def build_order(action: str, quantity: int, order_type: str, market_price: float):
    if order_type == "MARKET":
        return MarketOrder(action, quantity)
    elif order_type == "LIMIT":
        # Marketable-ish limit: aggressive enough to fill, safer than pure market
        if action == "BUY":
            limit = round(market_price * (2 - LIMIT_OFFSET_PCT), 2)
        else:
            limit = round(market_price * LIMIT_OFFSET_PCT, 2)
        return LimitOrder(action, quantity, lmtPrice=limit)
    raise ValueError(f"Unknown order type: {order_type}")


def get_market_price(ib: IB, contract) -> float:
    [ticker] = ib.reqTickers(contract)
    price = ticker.marketPrice()
    if not price or price != price:        # NaN check
        raise RuntimeError(f"No market price for {contract}; cannot price LIMIT order. "
                           "Check market data subscription or call reqMarketDataType(3).")
    return price


# -----------------------------------------------------------------------------
# LIFECYCLE MONITORING
# -----------------------------------------------------------------------------

def monitor_to_completion(ib: IB, trade, timeout: int = 60):
    """Block until trade is in a terminal state, or timeout elapses."""
    log.info(f"Order placed: {trade.order.orderId}")
    log.info(f"  initial status: {trade.orderStatus.status}")

    deadline = ib.reqCurrentTime().timestamp() + timeout
    while not trade.isDone():
        ib.sleep(0.5)
        if ib.reqCurrentTime().timestamp() > deadline:
            log.warning(f"Timeout — cancelling order {trade.order.orderId}")
            ib.cancelOrder(trade.order)
            ib.sleep(2)
            break

    log.info(f"  final status: {trade.orderStatus.status}")
    log.info(f"  filled: {trade.orderStatus.filled}/{trade.order.totalQuantity} "
             f"@ avg {trade.orderStatus.avgFillPrice}")
    for fill in trade.fills:
        log.info(f"    fill: {fill.execution.shares}@{fill.execution.price} "
                 f"comm={fill.commissionReport.commission}")


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if PORT == 7496 or PORT == 4001:
        log.warning("=" * 60)
        log.warning("PORT IS SET FOR LIVE TRADING. Confirm this is intentional.")
        log.warning("=" * 60)

    IB.RaiseRequestErrors = True

    ib = IB()
    ib.errorEvent += on_error

    try:
        ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=False)
        log.info(f"Connected, accounts={ib.managedAccounts()}")

        # Build and qualify contract
        contract = Stock(SYMBOL, "SMART", "USD", primaryExchange=PRIMARY_EXCHANGE)
        ib.qualifyContracts(contract)
        if not contract.conId:
            log.error(f"Failed to qualify {SYMBOL}")
            return 1

        # Get a price to size the limit
        if ORDER_TYPE == "LIMIT":
            market_price = get_market_price(ib, contract)
            log.info(f"{SYMBOL} market price: {market_price}")
        else:
            market_price = 0.0

        order = build_order(ACTION, QUANTITY, ORDER_TYPE, market_price)
        log.info(f"Built order: {order}")

        # Pre-trade impact check (always runs)
        what_if = ib.whatIfOrder(contract, order)
        log.info(f"Pre-trade: commission={what_if.commission} {what_if.commissionCurrency}, "
                 f"initMarginChange={what_if.initMarginChange}")

        if DRY_RUN:
            log.info("DRY_RUN=True; not placing order. Set DRY_RUN=False to place.")
            return 0

        trade = ib.placeOrder(contract, order)
        monitor_to_completion(ib, trade, timeout=60)

        return 0

    except Exception:
        log.exception("Failed")
        return 1
    finally:
        if ib.isConnected():
            ib.disconnect()


if __name__ == "__main__":
    sys.exit(main())
