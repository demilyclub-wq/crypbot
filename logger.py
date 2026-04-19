"""
Logging setup. Outputs to console (Railway streams stdout).
"""

import logging
import sys
from typing import List, Dict


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("crypto-bot")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)
        fmt = logging.Formatter(
            fmt="%(asctime)s  %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(fmt)
        logger.addHandler(handler)

    return logger


def log_scan_summary(candidates: List[Dict], logger: logging.Logger):
    if not candidates:
        logger.info("  No candidates returned from scan.")
        return

    logger.info(f"  Top {min(5, len(candidates))} candidates:")
    for c in candidates[:5]:
        logger.info(
            f"    {c['symbol']:<12} score={c['score']:>7.2f} | "
            f"candle={c['candle_pct']:>+.2f}% | "
            f"vol={c['vol_ratio']:.1f}x | "
            f"RSI={c['rsi']:.0f} | "
            f"vs VWAP={c['above_vwap_pct']:>+.2f}%"
        )


def log_trade(state, exit_reason: str, pnl: float, logger: logging.Logger):
    logger.info(f"  {state.summary()}")
