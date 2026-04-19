# Crypto Momentum Paper-Trading Bot

Short-term momentum/pump-follower paper trading bot. Scans 30 coins every 60 seconds, ranks them by composite momentum score, and enters the best candidate when entry conditions are met. Targets ~1–3 trades per hour.

**Paper trading only — no real money involved.**

---

## Strategy summary

- **Timeframe:** 1-minute candles
- **Entry:** momentum candle + volume surge + RSI range + above VWAP + not near 1h high
- **Exit:** stop-loss / take-profit / trailing stop / time stop / momentum fade
- **Risk:** 2% of balance per trade, capped by `MAX_POSITION_PCT`

---

## Setup (local)

```bash
pip install -r requirements.txt
python bot.py
```

---

## Deploy on Railway

1. Push this repo to GitHub
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Select this repo
4. Set environment variables (optional):

| Variable | Default | Description |
|---|---|---|
| `BOT_MODE` | `test` | `test` (more trades) or `safer` (stricter) |
| `STARTING_BALANCE` | `100` | Starting paper balance in EUR |

5. Railway will auto-detect `Procfile` and start the bot as a worker.

---

## Environment variables

Set these in Railway → your service → Variables:

```
BOT_MODE=test
STARTING_BALANCE=100
```

---

## Modes

| | Test mode | Safer mode |
|---|---|---|
| Min candle move | 0.25% | 0.50% |
| Volume ratio | 1.5× | 2.5× |
| RSI range | 42–74 | 50–68 |
| Stop-loss | 1.5% | 1.0% |
| Take profit | 1.8% | 2.5% |
| Time stop | 25 min | 15 min |

---

## Output (logs)

```
[SCAN #12]  Balance: 98.40 EUR | Trades: 3
  Top 5 candidates:
    SOL/USDT     score=  47.22 | candle=+0.38% | vol=2.1x | RSI=58 | vs VWAP=+0.12%
    ...

  ╔══ ENTRY ══════════════════════════════════════════
  ║  Symbol:    SOL/USDT
  ║  Price:     142.340000 USDT
  ║  Notional:  16.56 EUR
  ║  RSI:       58.2
  ║  Vol ratio: 2.10×
  ╚═══════════════════════════════════════════════════

  ╔══ EXIT ✓ ════════════════════════════════════════
  ║  Reason:  take_profit (+1.80%)
  ║  P&L:     +0.2981 EUR (+1.80%)
  ║  Balance: 98.70 EUR
  ╚═══════════════════════════════════════════════════
```

---

## Files

| File | Purpose |
|---|---|
| `bot.py` | Main loop |
| `config.py` | All parameters and thresholds |
| `scanner.py` | Fetch OHLCV, compute indicators, score and rank coins |
| `trader.py` | Entry gate, exit conditions, position open/close |
| `state.py` | Paper balance and position tracking |
| `logger.py` | Logging setup |
| `Procfile` | Railway/Heroku worker declaration |
| `railway.json` | Railway deployment config |
