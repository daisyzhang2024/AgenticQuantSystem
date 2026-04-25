"""
ib_insync — Bracket order template.

Places an entry limit order with attached take-profit and stop-loss legs.
Uses ib.bracketOrder to wire the transmit flags correctly.

Run: python bracket_order_template.py
"""

from __future__ import annotations

import logging
import sys

from ib_insync import IB, Stock

# -----------------------------------------------------------------------------
# CONFIG
# -----------------------------------------------------------------------------

HOST = "127.0.0.1"
PORT = 7497              # Paper-trade by default
CLIENT_ID = 4

SYMBOL = "SPY"
PRIMARY_EXCHANGE = "ARCA"
ACTION = "BUY"           # "BUY" or "SELL" — direction of the entry
QUANTITY = 1

# Bracket prices — replace with actual strategy logic
ENTRY_LIMIT = 580.00
TAKE_PROFIT = 600.00     # exit on profit (limit)
STOP_LOSS = 570.00       # exit on loss (stop)

DRY_RUN = True

log = logging.getLogger(__name__)


def on_error(reqId, errorCode, errorString, contract):
    if errorCode in {2104, 2106, 2158, 2107, 2119, 2168, 2169}:
        return
    log.error(f"error {errorCode}: {errorString} [{contract}]")


# -----------------------------------------------------------------------------
# VALIDATION
# -----------------------------------------------------------------------------

def validate_bracket(action: str, entry: float, tp: float, sl: float):
    """Sanity check the bracket prices before sending."""
    if action == "BUY":
        if not (sl < entry < tp):
            raise ValueError(
                f"For BUY bracket: stop_loss ({sl}) < entry ({entry}) < take_profit ({tp})")
    elif action == "SELL":
        if not (tp < entry < sl):
            raise ValueError(
                f"For SELL bracket: take_profit ({tp}) < entry ({entry}) < stop_loss ({sl})")
    else:
        raise ValueError(f"Action must be BUY or SELL, got {action}")


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    validate_bracket(ACTION, ENTRY_LIMIT, TAKE_PROFIT, STOP_LOSS)

    if PORT in (7496, 4001):
        log.warning("LIVE PORT — confirm this is intentional")

    IB.RaiseRequestErrors = True
    ib = IB()
    ib.errorEvent += on_error

    try:
        ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=False)
        log.info(f"Connected, accounts={ib.managedAccounts()}")

        contract = Stock(SYMBOL, "SMART", "USD", primaryExchange=PRIMARY_EXCHANGE)
        ib.qualifyContracts(contract)
        if not contract.conId:
            log.error(f"Failed to qualify {SYMBOL}")
            return 1

        # Build the bracket. ib.bracketOrder wires transmit flags correctly:
        # parent.transmit=False, takeProfit.transmit=False, stopLoss.transmit=True
        bracket = ib.bracketOrder(
            action=ACTION,
            quantity=QUANTITY,
            limitPrice=ENTRY_LIMIT,
            takeProfitPrice=TAKE_PROFIT,
            stopLossPrice=STOP_LOSS,
        )

        log.info("Bracket built:")
        log.info(f"  parent: {ACTION} {QUANTITY} LMT {ENTRY_LIMIT} (transmit={bracket.parent.transmit})")
        log.info(f"  takeProfit: LMT {TAKE_PROFIT} (transmit={bracket.takeProfit.transmit})")
        log.info(f"  stopLoss: STP {STOP_LOSS} (transmit={bracket.stopLoss.transmit})")

        if DRY_RUN:
            log.info("DRY_RUN=True; not placing. Set DRY_RUN=False to transmit.")
            return 0

        # Place in order: parent → takeProfit → stopLoss. Order matters.
        trades = []
        for order in bracket:
            trade = ib.placeOrder(contract, order)
            trades.append(trade)
        log.info("Bracket transmitted")

        # Track terminal state for the parent
        parent_trade = trades[0]

        def on_status(t):
            log.info(f"  [{t.order.orderId}] {t.contract.symbol} "
                     f"{t.order.orderType} {t.order.action}: {t.orderStatus.status}")

        for trade in trades:
            trade.statusEvent += on_status

        log.info("Waiting for parent to fill or cancel...")
        while not parent_trade.isDone():
            ib.sleep(1)

        log.info(f"Parent terminal state: {parent_trade.orderStatus.status}")
        log.info(f"  filled: {parent_trade.orderStatus.filled} @ avg "
                 f"{parent_trade.orderStatus.avgFillPrice}")

        if parent_trade.orderStatus.status == "Filled":
            log.info("Bracket exits are now active in TWS. The take-profit and stop-loss")
            log.info("will remain GTC until one fires (which cancels the other via OCA).")
            log.info("This script exits now; the OCA pair persists in TWS.")

        return 0

    except Exception:
        log.exception("Failed")
        return 1
    finally:
        if ib.isConnected():
            ib.disconnect()


if __name__ == "__main__":
    sys.exit(main())
