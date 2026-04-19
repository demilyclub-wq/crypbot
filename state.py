"""
Bot state: balance, open position, trade history, cooldowns.
All paper trading — no real orders placed.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, List
import json
import os


class BotState:
    def __init__(self, balance: float):
        self.balance: float = balance
        self.starting_balance: float = balance
        self.position: Optional[Dict] = None          # currently open trade
        self.trade_history: List[Dict] = []
        self.total_trades: int = 0
        self.wins: int = 0
        self.losses: int = 0
        self.total_pnl: float = 0.0
        self.cooldowns: Dict[str, float] = {}         # symbol -> unix timestamp when cooldown expires

    def is_on_cooldown(self, symbol: str) -> bool:
        import time
        expiry = self.cooldowns.get(symbol, 0)
        return time.time() < expiry

    def set_cooldown(self, symbol: str, seconds: int):
        import time
        self.cooldowns[symbol] = time.time() + seconds

    def summary(self) -> str:
        wr = (self.wins / self.total_trades * 100) if self.total_trades > 0 else 0
        return (
            f"Balance: {self.balance:.2f} EUR | "
            f"P&L: {self.total_pnl:+.2f} EUR | "
            f"Trades: {self.total_trades} | "
            f"W/L: {self.wins}/{self.losses} | "
            f"WR: {wr:.1f}%"
        )
