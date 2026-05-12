"""Order book data structures and numeric helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import numpy as np


@dataclass
class OrderBook:
    """Simple aggregated Level-2 order book: price -> size."""

    bids: Dict[float, float] = field(default_factory=dict)
    asks: Dict[float, float] = field(default_factory=dict)

    def apply(self, side: str, price: float, qty: float) -> None:
        """Apply a Coinbase L2 update to the appropriate side."""
        book = self.bids if side == "bid" else self.asks
        if qty <= 0.0:
            book.pop(price, None)
        else:
            book[price] = qty

    def best_bid_ask(self) -> Tuple[Optional[float], Optional[float]]:
        best_bid = max(self.bids) if self.bids else None
        best_ask = min(self.asks) if self.asks else None
        return best_bid, best_ask


def snap_to_grid(price: float, tick_size: float) -> float:
    """Round a price to the nearest configured tick/bin."""
    return round(price / tick_size) * tick_size


def shift_with_zeros(vec: np.ndarray, shift_steps: int) -> np.ndarray:
    """
    Shift vector in y-bins.

    Positive shift moves content toward higher y / higher price-offset index.
    Exposed entries are filled with zero.
    """
    n = vec.size
    out = np.zeros_like(vec)
    if shift_steps == 0:
        out[:] = vec
        return out

    if shift_steps > 0:
        s = min(shift_steps, n)
        out[s:] = vec[: n - s]
    else:
        s = min(-shift_steps, n)
        out[: n - s] = vec[s:]
    return out


def build_mid_relative_column_total_size(
    bids: Dict[float, float],
    asks: Dict[float, float],
    mid0: float,
    levels: int,
    tick_size: float,
) -> np.ndarray:
    """
    Build a non-negative heatmap column over offsets [-levels..levels].

    Intensity = bid size + ask size at each binned price.
    """
    offsets = np.arange(-levels, levels + 1, dtype=float) * tick_size
    prices = mid0 + offsets
    z = np.zeros(prices.shape[0], dtype=float)
    index = {p: i for i, p in enumerate(prices)}

    for p, q in bids.items():
        i = index.get(snap_to_grid(p, tick_size))
        if i is not None:
            z[i] += q

    for p, q in asks.items():
        i = index.get(snap_to_grid(p, tick_size))
        if i is not None:
            z[i] += q

    return z
