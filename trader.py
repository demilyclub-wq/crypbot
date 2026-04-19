"""
Trader: entry gate, exit logic, position open/close.
All paper trades — no real orders.
"""

import logging
import numpy as np
from datetime import datetime, timezone
from typing import Optional, Dict, Tuple

from scanner import compute_rsi, compute_spread_pct


def check_entry(candidate: Dict, config: dict) -> bool:
    """
    Run the 5-condition entry gate.
    Returns True if all conditions pass.
    """
    symbol       = candidate['symbol']
    candle_pct   = candidate['candle_pct']
    vol_ratio    = candidate['vol_ratio']
    rsi          = candidate['rsi']
    above_vwap   = candidate['above_vwap_pct']
    pct_from_high = candidate['pct_from_high']
    score        = candidate['score']

    # Gate 0: minimum composite score
    if score < config['min_score_threshold']:
        return False

    # Gate 1: candle momentum
    if candle_pct < config['min_candle_pct']:
        return False

    # Gate 2: volume surge
    if vol_ratio < config['min_volume_ratio']:
        return False

    # Gate 3: RSI in valid range
    if not (config['rsi_min'] <= rsi <= config['rsi_max']):
        return False

    # Gate 4: price above VWAP
    if above_vwap <= 0:
        return False

    # Gate 5: not too close to 1h high
    if pct_from_high < config['min_pct_from_1h_high']:
        return False

    return True


def open_position(state, candidate: Dict, config: dict, logger: logging.Logger):
    """Paper-open a position."""
    symbol = candidate['symbol']
    entry_price = candidate['current_price']

    # Position sizing: risk 2% of balance, capped at max_position_pct
    stop_distance_pct = config['stop_loss_pct'] / 100
    risk_amount = state.balance * (config['risk_pct_per_trade'] / 100)
    max_notional = state.balance * (config['max_position_pct'] / 100)

    # notional = risk / stop_distance
    notional = min(risk_amount / stop_distance_pct, max_notional)
    quantity = notional / entry_price

    state.position = {
        'symbol':            symbol,
        'entry_price':       entry_price,
        'quantity':          quantity,
        'notional':          notional,
        'entry_time':        datetime.now(timezone.utc),
        'peak_price':        entry_price,
        'peak_gain_pct':     0.0,
        'trailing_active':   False,
        'candidate_score':   candidate['score'],
        'entry_rsi':         candidate['rsi'],
        'entry_vol_ratio':   candidate['vol_ratio'],
        'entry_candle_pct':  candidate['candle_pct'],
    }

    logger.info(
        f"\n  ╔══ ENTRY ══════════════════════════════════════════\n"
        f"  ║  Symbol:    {symbol}\n"
        f"  ║  Price:     {entry_price:.6f} USDT\n"
        f"  ║  Notional:  {notional:.2f} EUR\n"
        f"  ║  Qty:       {quantity:.6f}\n"
        f"  ║  RSI:       {candidate['rsi']:.1f}\n"
        f"  ║  Vol ratio: {candidate['vol_ratio']:.2f}×\n"
        f"  ║  Score:     {candidate['score']:.2f}\n"
        f"  ╚═══════════════════════════════════════════════════\n"
    )


def check_exit(position: Dict, exchange, config: dict) -> Optional[str]:
    """
    Fetch current price, evaluate all exit conditions.
    Returns exit reason string, or None if still holding.
    Priority: stop-loss > take-profit > trailing > time > momentum fade
    """
    symbol = position['symbol']

    try:
        ticker = exchange.fetch_ticker(symbol)
        current_price = float(ticker['last'])
    except Exception:
        return None  # network glitch — don't exit on bad data

    # Store so close_position can use it for accurate P&L
    position['last_exit_price'] = current_price

    entry_price = position['entry_price']
    current_pct = (current_price - entry_price) / entry_price * 100

    # Update peak
    if current_pct > position['peak_gain_pct']:
        position['peak_gain_pct'] = current_pct
        position['peak_price'] = current_price

    # 1. Hard stop-loss
    if current_pct <= -config['stop_loss_pct']:
        return f"stop_loss ({current_pct:.2f}%)"

    # 2. Take profit
    if current_pct >= config['take_profit_pct']:
        return f"take_profit ({current_pct:.2f}%)"

    # 3. Trailing stop
    if position['trailing_active']:
        drawdown_from_peak = position['peak_gain_pct'] - current_pct
        if drawdown_from_peak >= config['trail_distance_pct']:
            return f"trailing_stop (peak={position['peak_gain_pct']:.2f}%, now={current_pct:.2f}%)"

    # Activate trailing stop
    if current_pct >= config['trail_activate_pct']:
        position['trailing_active'] = True

    # 4. Time stop
    from datetime import datetime, timezone
    elapsed_minutes = (datetime.now(timezone.utc) - position['entry_time']).total_seconds() / 60
    if elapsed_minutes >= config['time_stop_minutes']:
        return f"time_stop ({elapsed_minutes:.1f}min, pnl={current_pct:.2f}%)"

    # 5. Momentum fade (RSI drop)
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, '1m', limit=20)
        import pandas as pd
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        closes = df['close'].values.astype(float)
        current_rsi = compute_rsi(closes, config['rsi_period'])
        if current_rsi < config['rsi_fade_exit']:
            return f"momentum_fade (RSI={current_rsi:.1f})"
    except Exception:
        pass

    return None  # hold


def close_position(state, exit_reason: str, logger: logging.Logger) -> float:
    """
    Paper-close the position, update state, return PnL in EUR.
    """
    pos = state.position
    symbol = pos['symbol']

    try:
        # We can't use exchange here (no reference passed), so use cached peak logic
        # The caller (bot.py) calls check_exit first which fetches price; we approximate
        # via entry price + peak. In practice you'd store latest_price on the position.
        # For correctness, we import exchange inside — but to keep it simple we use entry + gain.
        pass
    except Exception:
        pass

    # Use peak_gain_pct as a conservative exit estimate if we can't fetch live price.
    # bot.py always calls check_exit (which updates peak) right before close_position.
    # So current_pct ≈ the gain that triggered exit.
    # Better: store 'last_price' on position during check_exit
    last_price = pos.get('last_exit_price', pos['entry_price'])
    pnl_pct = (last_price - pos['entry_price']) / pos['entry_price'] * 100
    pnl_eur = pos['notional'] * (pnl_pct / 100)

    state.balance += pnl_eur
    state.total_pnl += pnl_eur
    state.total_trades += 1
    if pnl_eur >= 0:
        state.wins += 1
    else:
        state.losses += 1

    state.trade_history.append({
        'symbol':      symbol,
        'entry_price': pos['entry_price'],
        'exit_price':  last_price,
        'pnl_eur':     pnl_eur,
        'pnl_pct':     pnl_pct,
        'reason':      exit_reason,
        'duration_m':  (datetime.now(timezone.utc) - pos['entry_time']).total_seconds() / 60,
    })

    state.set_cooldown(symbol, 60)
    state.position = None

    sign = "✓" if pnl_eur >= 0 else "✗"
    logger.info(
        f"\n  ╔══ EXIT {sign} ═════════════════════════════════════\n"
        f"  ║  Symbol:  {symbol}\n"
        f"  ║  Reason:  {exit_reason}\n"
        f"  ║  P&L:     {pnl_eur:+.4f} EUR ({pnl_pct:+.2f}%)\n"
        f"  ║  Balance: {state.balance:.2f} EUR\n"
        f"  ╚═══════════════════════════════════════════════════\n"
    )

    return pnl_eur


# Import needed inside close_position
from datetime import datetime, timezone
from scanner import compute_rsi
