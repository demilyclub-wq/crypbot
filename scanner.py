"""
Scanner: fetches 1m OHLCV for each coin in the watchlist,
computes indicators, scores each coin, returns ranked candidates.
"""

import time
import logging
import numpy as np
import pandas as pd
from typing import List, Dict, Optional


def compute_rsi(closes: np.ndarray, period: int = 14) -> float:
    """Simple Wilder RSI."""
    if len(closes) < period + 1:
        return 50.0
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def compute_vwap(df: pd.DataFrame) -> float:
    """Session VWAP (all available candles as proxy for session)."""
    typical = (df['high'] + df['low'] + df['close']) / 3
    return (typical * df['volume']).sum() / df['volume'].sum()


def compute_spread_pct(exchange, symbol: str) -> float:
    """Fetch order book and compute bid-ask spread %."""
    try:
        ob = exchange.fetch_order_book(symbol, limit=5)
        if ob['bids'] and ob['asks']:
            bid = ob['bids'][0][0]
            ask = ob['asks'][0][0]
            mid = (bid + ask) / 2
            return (ask - bid) / mid * 100
    except Exception:
        pass
    return 999.0  # fail-safe: treat as too wide


def score_coin(
    symbol: str,
    df: pd.DataFrame,
    rsi: float,
    vwap: float,
    config: dict,
) -> Dict:
    """
    Compute composite momentum score for ranking.
    Higher = better candidate.
    """
    closes = df['close'].values
    volumes = df['volume'].values
    current_close = closes[-1]
    current_open = df['open'].values[-1]
    current_volume = volumes[-1]
    vol_window = config['volume_rolling_window']

    candle_pct = (current_close - current_open) / current_open * 100
    vol_ratio = current_volume / np.mean(volumes[-vol_window - 1:-1]) if np.mean(volumes[-vol_window - 1:-1]) > 0 else 0
    above_vwap_pct = (current_close - vwap) / vwap * 100 if vwap > 0 else 0
    high_1h = np.max(closes[-60:]) if len(closes) >= 60 else np.max(closes)
    pct_from_high = (high_1h - current_close) / high_1h * 100

    # RSI component: peaks when RSI ≈ 55 (early momentum, not overbought)
    rsi_score = max(0.0, 20.0 - abs(rsi - 55))

    score = (
        candle_pct * 40 +
        vol_ratio * 30 +
        rsi_score * 20 +
        above_vwap_pct * 10
    )

    return {
        'symbol':         symbol,
        'score':          score,
        'candle_pct':     candle_pct,
        'vol_ratio':      vol_ratio,
        'rsi':            rsi,
        'vwap':           vwap,
        'above_vwap_pct': above_vwap_pct,
        'current_price':  current_close,
        'pct_from_high':  pct_from_high,
        'high_1h':        high_1h,
        'df':             df,
    }


def scan_coins(exchange, config: dict, state, logger: logging.Logger) -> List[Dict]:
    """
    Fetch data for all watchlist coins, score each, return ranked list.
    Skips coins on cooldown or that fail data fetch.
    """
    results = []
    watchlist = config['watchlist']

    for symbol in watchlist:
        # Skip cooldowns
        if state.is_on_cooldown(symbol):
            continue

        try:
            ohlcv = exchange.fetch_ohlcv(symbol, config['timeframe'], limit=config['candle_lookback'])
            if len(ohlcv) < 30:
                continue

            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df = df.astype({'open': float, 'high': float, 'low': float, 'close': float, 'volume': float})

            closes = df['close'].values
            rsi = compute_rsi(closes, config['rsi_period'])
            vwap = compute_vwap(df)

            candidate = score_coin(symbol, df, rsi, vwap, config)

            # Quick pre-filter: don't bother including obvious non-starters
            if candidate['score'] > -50:
                results.append(candidate)

            # Small delay to avoid rate limits
            time.sleep(0.12)

        except Exception as e:
            logger.debug(f"  Skipping {symbol}: {e}")
            continue

    # Sort by score descending
    results.sort(key=lambda x: x['score'], reverse=True)
    return results
