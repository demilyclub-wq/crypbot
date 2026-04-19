"""
Strategy configuration.
Set MODE = "test" for aggressive (more trades) or "safer" for stricter filters.
"""

import os

MODE = os.environ.get("BOT_MODE", "test")  # "test" or "safer"

# ─── Watchlist ────────────────────────────────────────────────────────────────
# High-liquidity pairs vs USDT. Bot picks the best candidate from this list.
WATCHLIST = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT",
    "ADA/USDT", "AVAX/USDT", "DOGE/USDT", "MATIC/USDT", "LINK/USDT",
    "DOT/USDT", "LTC/USDT", "UNI/USDT", "ATOM/USDT", "NEAR/USDT",
    "FIL/USDT", "APT/USDT", "ARB/USDT", "OP/USDT", "INJ/USDT",
    "SUI/USDT", "TIA/USDT", "SEI/USDT", "WLD/USDT", "PYTH/USDT",
    "FET/USDT", "RUNE/USDT", "AAVE/USDT", "MKR/USDT", "SNX/USDT",
]

# ─── Mode-specific thresholds ─────────────────────────────────────────────────
PARAMS = {
    "test": {
        "min_candle_pct":       0.25,   # min 1m candle move to qualify
        "min_volume_ratio":     1.5,    # vs 20-period rolling avg
        "rsi_min":              42,
        "rsi_max":              74,
        "min_score_threshold":  0.5,
        "stop_loss_pct":        1.5,    # % below entry
        "take_profit_pct":      1.8,    # % above entry
        "trail_activate_pct":   0.8,    # activate trailing once up this much
        "trail_distance_pct":   0.7,    # trail this % below running peak
        "time_stop_minutes":    25,
        "rsi_fade_exit":        38,
        "max_position_pct":     20,     # max % of balance per trade
    },
    "safer": {
        "min_candle_pct":       0.50,
        "min_volume_ratio":     2.5,
        "rsi_min":              50,
        "rsi_max":              68,
        "min_score_threshold":  1.2,
        "stop_loss_pct":        1.0,
        "take_profit_pct":      2.5,
        "trail_activate_pct":   1.2,
        "trail_distance_pct":   0.6,
        "time_stop_minutes":    15,
        "rsi_fade_exit":        42,
        "max_position_pct":     10,
    },
}

# ─── Fixed parameters (same in both modes) ────────────────────────────────────
FIXED = {
    "starting_balance":         float(os.environ.get("STARTING_BALANCE", 100)),
    "risk_pct_per_trade":       2.0,    # % of balance to risk per trade
    "max_spread_pct":           0.3,    # reject if spread wider than this
    "min_pct_from_1h_high":     3.0,    # don't buy within 3% of 1h high
    "candle_lookback":          60,     # candles to fetch per coin (1m tf)
    "volume_rolling_window":    20,     # periods for avg volume
    "rsi_period":               14,
    "scan_interval":            60,     # seconds between full scans
    "position_check_interval":  30,     # seconds between exit checks
    "cooldown_seconds":         60,     # per-coin cooldown after trade
    "timeframe":                "1m",
}

# ─── Build final config ───────────────────────────────────────────────────────
CONFIG = {
    "mode":      MODE,
    "watchlist": WATCHLIST,
    **PARAMS[MODE],
    **FIXED,
}
