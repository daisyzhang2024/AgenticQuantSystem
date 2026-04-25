"""
ib_insync — Historical data template.

Fetches historical bars for one or more contracts and saves to CSV.
Demonstrates pagination for histories longer than a single request supports.

Run: python historical_data_template.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pandas as pd
from ib_insync import IB, Stock, util

# -----------------------------------------------------------------------------
# CONFIG
# -----------------------------------------------------------------------------

HOST = "127.0.0.1"
PORT = 7497
CLIENT_ID = 2
OUTPUT_DIR = Path("data")

# Edit to fit the actual request
SYMBOLS = ["SPY", "QQQ", "IWM"]
DURATION = "30 D"          # per-request duration; pagination loops if more is needed
BAR_SIZE = "1 hour"        # see SKILL.md for allowed values
WHAT_TO_SHOW = "TRADES"
USE_RTH = True
TARGET_HISTORY_DAYS = 90   # total history to fetch via pagination

log = logging.getLogger(__name__)


# -----------------------------------------------------------------------------
# DATA FETCH
# -----------------------------------------------------------------------------

def fetch_paginated(ib: IB, contract, total_days: int) -> pd.DataFrame:
    """Fetch up to total_days of history by walking endDateTime backward."""
    all_bars = []
    end_dt = ""

    while True:
        bars = ib.reqHistoricalData(
            contract,
            endDateTime=end_dt,
            durationStr=DURATION,
            barSizeSetting=BAR_SIZE,
            whatToShow=WHAT_TO_SHOW,
            useRTH=USE_RTH,
            formatDate=2,        # UTC tz-aware datetimes
            timeout=60,
        )
        if not bars:
            log.warning(f"  no bars returned, end_dt={end_dt}")
            break

        all_bars = list(bars) + all_bars
        earliest = bars[0].date
        log.info(f"  fetched {len(bars)} bars, earliest={earliest}")

        # Stop if we have enough history
        latest = all_bars[-1].date
        if (latest - earliest).days >= total_days:
            break

        end_dt = earliest
        ib.sleep(1)              # rate-limit cushion: ~6 req/2s allowed

    if not all_bars:
        return pd.DataFrame()

    df = util.df(all_bars)
    df = df.drop_duplicates(subset="date").sort_values("date").reset_index(drop=True)
    return df


def save(df: pd.DataFrame, contract, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out = output_dir / f"{contract.symbol}_{BAR_SIZE.replace(' ', '')}.csv"
    df.to_csv(out, index=False)
    return out


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------

def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    ib = IB()
    try:
        ib.connect(HOST, PORT, clientId=CLIENT_ID, readonly=True)
        log.info(f"Connected to {HOST}:{PORT}")

        # Use delayed data if no live subscription (free for US equities)
        ib.reqMarketDataType(3)

        contracts = [Stock(s, "SMART", "USD") for s in SYMBOLS]
        # primaryExchange may be needed for ambiguous symbols; example for QQQ:
        # contracts = [Stock("QQQ", "SMART", "USD", primaryExchange="NASDAQ")]

        qualified = ib.qualifyContracts(*contracts)
        log.info(f"Qualified {len(qualified)}/{len(contracts)} contracts")

        for contract in qualified:
            log.info(f"Fetching {contract.symbol}...")
            df = fetch_paginated(ib, contract, total_days=TARGET_HISTORY_DAYS)
            if df.empty:
                log.warning(f"  no data for {contract.symbol}")
                continue

            out = save(df, contract, OUTPUT_DIR)
            log.info(f"  saved {len(df)} rows to {out}")
            log.info(f"  range: {df['date'].iloc[0]} → {df['date'].iloc[-1]}")

        return 0

    except Exception:
        log.exception("Failed")
        return 1
    finally:
        if ib.isConnected():
            ib.disconnect()


if __name__ == "__main__":
    sys.exit(main())
