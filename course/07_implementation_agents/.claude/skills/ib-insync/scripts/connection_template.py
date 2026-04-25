"""
ib_insync — Connection template.

Demonstrates the correct connect/use/disconnect pattern with error handling
and a basic account query. Use as the foundation for any new ib_insync script.

Run: python connection_template.py
"""

from __future__ import annotations

import logging
import sys

from ib_insync import IB, util

# Use ib_async if that's what the project depends on:
# from ib_async import IB, util

# -----------------------------------------------------------------------------
# CONFIG
# -----------------------------------------------------------------------------

HOST = "127.0.0.1"
PORT = 7497            # 7497=TWS Paper, 7496=TWS Live, 4002=Gateway Paper, 4001=Gateway Live
CLIENT_ID = 1          # Must be unique across simultaneous connections
READONLY = True        # Defensive: True disables order placement

# -----------------------------------------------------------------------------
# ERROR HANDLING
# -----------------------------------------------------------------------------

INFO_CODES = {2104, 2106, 2158, 2107, 2119, 2168, 2169}

log = logging.getLogger(__name__)


def on_error(reqId, errorCode, errorString, contract):
    if errorCode in INFO_CODES:
        log.debug(f"info {errorCode}: {errorString}")
    elif 1100 <= errorCode <= 1300:
        log.warning(f"connectivity {errorCode}: {errorString}")
    else:
        log.error(f"error {errorCode}: {errorString} [{contract}]")


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    # Surface request errors for development; comment out in production
    IB.RaiseRequestErrors = True

    ib = IB()
    ib.errorEvent += on_error

    try:
        log.info(f"Connecting to {HOST}:{PORT} as clientId={CLIENT_ID}, readonly={READONLY}")
        ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=READONLY)
        log.info(f"Connected. Server time: {ib.reqCurrentTime()}")

        accounts = ib.managedAccounts()
        log.info(f"Managed accounts: {accounts}")

        if not accounts:
            log.error("No managed accounts — connection may not be ready")
            return 1

        # Account summary — selected high-value tags
        summary = {v.tag: v.value for v in ib.accountSummary()}
        for tag in ("NetLiquidation", "TotalCashValue", "BuyingPower",
                    "GrossPositionValue", "MaintMarginReq", "AvailableFunds"):
            log.info(f"  {tag}: {summary.get(tag, 'N/A')}")

        # Open positions
        positions = ib.positions()
        log.info(f"Open positions: {len(positions)}")
        for pos in positions:
            log.info(f"  {pos.contract.symbol} ({pos.contract.secType}): "
                     f"{pos.position} @ avg {pos.avgCost}")

        # Open orders
        open_trades = ib.openTrades()
        log.info(f"Open orders: {len(open_trades)}")
        for trade in open_trades:
            log.info(f"  {trade.contract.symbol}: {trade.order.action} "
                     f"{trade.order.totalQuantity} @ {trade.order.lmtPrice} "
                     f"[{trade.orderStatus.status}]")

        return 0

    except ConnectionRefusedError:
        log.error(f"Connection refused on {HOST}:{PORT}. "
                  "Is TWS/Gateway running with API enabled?")
        return 1
    except Exception:
        log.exception("Unexpected error")
        return 1
    finally:
        if ib.isConnected():
            log.info("Disconnecting")
            ib.disconnect()


if __name__ == "__main__":
    sys.exit(main())
