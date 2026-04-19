"""
Crypto Momentum Paper-Trading Bot
Strategy: Short-term momentum/breakout pump-follower
Target: ~1+ trades per hour on 1-minute data
"""

import os
import time
import logging
import math
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Optional

import ccxt
import pandas as pd
import numpy as np

from config import CONFIG
from state import BotState
from scanner import scan_coins
from trader import check_entry, check_exit, open_position, close_position
from logger import setup_logger, log_trade, log_scan_summary

def main():
    logger = setup_logger()
    logger.info("=== Crypto Momentum Paper Bot Starting ===")
    logger.info(f"Mode: {CONFIG['mode'].upper()}")
    logger.info(f"Starting balance: {CONFIG['starting_balance']} EUR")
    logger.info(f"Watchlist: {len(CONFIG['watchlist'])} coins")

    # Init exchange (public only — no API key needed for paper trading)
    exchange = ccxt.binance({
        'enableRateLimit': True,
        'options': {'defaultType': 'spot'},
    })

    state = BotState(balance=CONFIG['starting_balance'])

    logger.info("Bot running. Press Ctrl+C to stop.\n")

    scan_count = 0

    while True:
        try:
            now = datetime.now(timezone.utc)
            scan_count += 1

            # --- If position is open: check exits ---
            if state.position:
                exit_reason = check_exit(state.position, exchange, CONFIG)
                if exit_reason:
                    pnl = close_position(state, exit_reason, logger)
                    log_trade(state, exit_reason, pnl, logger)
                else:
                    elapsed = (now - state.position['entry_time']).total_seconds() / 60
                    logger.info(
                        f"  [HOLD] {state.position['symbol']} | "
                        f"entry={state.position['entry_price']:.4f} | "
                        f"elapsed={elapsed:.1f}m | "
                        f"peak_gain={state.position.get('peak_gain_pct', 0):.2f}%"
                    )
                time.sleep(CONFIG['position_check_interval'])
                continue

            # --- No position: scan and look for entry ---
            logger.info(f"[SCAN #{scan_count}] {now.strftime('%H:%M:%S')} | Balance: {state.balance:.2f} EUR | Trades: {state.total_trades}")

            candidates = scan_coins(exchange, CONFIG, state, logger)
            log_scan_summary(candidates, logger)

            entry_taken = False
            for candidate in candidates[:3]:  # try top 3 ranked coins
                if check_entry(candidate, CONFIG):
                    open_position(state, candidate, CONFIG, logger)
                    entry_taken = True
                    break

            if not entry_taken:
                logger.info("  No valid entry found. Waiting for next scan.\n")

            time.sleep(CONFIG['scan_interval'])

        except ccxt.NetworkError as e:
            logger.warning(f"Network error: {e} — retrying in 15s")
            time.sleep(15)
        except ccxt.ExchangeError as e:
            logger.warning(f"Exchange error: {e} — retrying in 15s")
            time.sleep(15)
        except KeyboardInterrupt:
            logger.info("\n=== Bot stopped by user ===")
            logger.info(f"Final balance: {state.balance:.2f} EUR")
            logger.info(f"Total trades: {state.total_trades}")
            logger.info(f"Wins: {state.wins} | Losses: {state.losses}")
            if state.total_trades > 0:
                logger.info(f"Win rate: {state.wins/state.total_trades*100:.1f}%")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            time.sleep(30)

if __name__ == "__main__":
    main()
