"""Thread-safe shared application state."""

from __future__ import annotations

import threading
from collections import deque
from typing import Deque, Optional, Tuple

import numpy as np

from .config import WINDOW
from .orderbook import OrderBook

# history entry:
# (mid0, z_vector, label, best_bid, best_ask, buy_vol, sell_vol, buy_count, sell_count)
HistoryEntry = Tuple[float, np.ndarray, str, float, float, float, float, int, int]


class MarketState:
    """Shared state between the websocket thread and Dash callbacks."""

    def __init__(self, window: int = WINDOW):
        self.book = OrderBook()
        self.book_lock = threading.Lock()
        self.ready = False
        self.last_ts: Optional[str] = None

        self.history: Deque[HistoryEntry] = deque(maxlen=window)

        self.trade_lock = threading.Lock()
        self.buy_vol_bucket = 0.0
        self.sell_vol_bucket = 0.0
        self.buy_cnt_bucket = 0
        self.sell_cnt_bucket = 0

    def reset_book(self) -> None:
        self.book.bids.clear()
        self.book.asks.clear()

    def add_trade(self, side: str, size: float) -> None:
        """Accumulate trade size into the current UI-tick bucket."""
        side = side.upper()
        with self.trade_lock:
            if side == "BUY":
                self.buy_vol_bucket += size
                self.buy_cnt_bucket += 1
            elif side == "SELL":
                self.sell_vol_bucket += size
                self.sell_cnt_bucket += 1

    def drain_trade_buckets(self) -> tuple[float, float, int, int]:
        """Return current trade buckets and reset them for the next tick."""
        with self.trade_lock:
            buy_tick = self.buy_vol_bucket
            sell_tick = self.sell_vol_bucket
            buy_cnt_tick = self.buy_cnt_bucket
            sell_cnt_tick = self.sell_cnt_bucket

            self.buy_vol_bucket = 0.0
            self.sell_vol_bucket = 0.0
            self.buy_cnt_bucket = 0
            self.sell_cnt_bucket = 0

        return buy_tick, sell_tick, buy_cnt_tick, sell_cnt_tick
