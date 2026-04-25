"""
ib_insync — Event-driven streaming template.

Subscribes to live market data for one or more contracts and runs a callback
on each ticker update. Demonstrates the correct event subscription pattern,
graceful shutdown via SIGINT, and the "don't request from inside an event"
rule by deferring follow-up work to a coroutine.

Run: python streaming_template.py
"""

from __future__ import annotations

import asyncio
import logging
import signal
import sys
from collections import deque
from typing import Set

from ib_insync import IB, Stock, Ticker

# -----------------------------------------------------------------------------
# CONFIG
# -----------------------------------------------------------------------------

HOST = "127.0.0.1"
PORT = 7497
CLIENT_ID = 5
SYMBOLS = ["SPY", "QQQ", "IWM"]
PRIMARY_EXCHANGE = "ARCA"
USE_DELAYED = True       # True = free 15-min delayed data; False = requires subscription

log = logging.getLogger(__name__)

# Action queue — events enqueue work, a separate coroutine drains it.
# This is the "don't make IB requests from inside an event handler" pattern.
action_queue: deque = deque()


# -----------------------------------------------------------------------------
# EVENT HANDLERS
# -----------------------------------------------------------------------------

def on_pending_tickers(tickers: Set[Ticker]):
    """Called once per network update with the set of tickers that changed."""
    for t in tickers:
        sym = t.contract.symbol
        bid = t.bid if t.bid == t.bid else None        # NaN guard
        ask = t.ask if t.ask == t.ask else None
        last = t.last if t.last == t.last else None
        log.info(f"{sym}: bid={bid} ask={ask} last={last} mark={t.marketPrice():.2f}")

        # Example signal logic — flag wide spreads for follow-up
        if bid and ask and ask - bid > 0.10:
            action_queue.append(("wide_spread", sym, ask - bid))


def on_error(reqId, errorCode, errorString, contract):
    if errorCode in {2104, 2106, 2158, 2107, 2119, 2168, 2169}:
        return  # data farm informational
    log.error(f"error {errorCode}: {errorString} [{contract}]")


def on_disconnect():
    log.warning("Disconnected from TWS/Gateway")


def on_connect():
    log.info("Connected (or reconnected)")


# -----------------------------------------------------------------------------
# DEFERRED WORK COROUTINE
# -----------------------------------------------------------------------------

async def drain_actions():
    """Process queued actions outside the event handler."""
    while True:
        if action_queue:
            action = action_queue.popleft()
            log.info(f"action: {action}")
            # Place follow-up requests, alerts, order placement, etc., here.
            # Because this runs as a coroutine, it can use ib.reqXxxAsync(...)
            # without recursion problems.
        await asyncio.sleep(0.1)


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    ib = IB()
    ib.errorEvent += on_error
    ib.connectedEvent += on_connect
    ib.disconnectedEvent += on_disconnect
    ib.pendingTickersEvent += on_pending_tickers

    # Graceful shutdown on Ctrl+C / SIGTERM
    def shutdown(*_):
        log.info("Shutdown signal received")
        if ib.isConnected():
            ib.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=True)

        if USE_DELAYED:
            ib.reqMarketDataType(3)
            log.info("Using 15-min delayed market data")

        # Build, qualify, subscribe
        contracts = [Stock(s, "SMART", "USD", primaryExchange=PRIMARY_EXCHANGE)
                     for s in SYMBOLS]
        ib.qualifyContracts(*contracts)

        for c in contracts:
            ticker = ib.reqMktData(c, "", False, False)
            log.info(f"Subscribed: {c.symbol}")

        # Schedule the action-drain coroutine
        asyncio.ensure_future(drain_actions())

        log.info("Streaming. Ctrl+C to exit.")
        ib.run()                      # blocks indefinitely; runs the asyncio loop

    except ConnectionRefusedError:
        log.error(f"Connection refused on {HOST}:{PORT}. Is TWS/Gateway running?")
        return 1
    except Exception:
        log.exception("Failed")
        return 1
    finally:
        if ib.isConnected():
            ib.disconnect()


if __name__ == "__main__":
    sys.exit(main() or 0)
