"""Coinbase Advanced Trade websocket ingestion."""

from __future__ import annotations

import asyncio
import json
import threading

import websockets

from .config import PRODUCT_ID, WS_URL
from .state import MarketState


def _to_float(x):
    try:
        return float(x)
    except Exception:
        return None


async def ws_loop(state: MarketState) -> None:
    """Maintain L2 book state and accumulate market trade volume."""
    while True:
        try:
            async with websockets.connect(
                WS_URL,
                ping_interval=20,
                ping_timeout=20,
                max_size=None,  # Coinbase snapshots can exceed 1 MB.
            ) as ws:
                await ws.send(json.dumps({
                    "type": "subscribe",
                    "channel": "level2",
                    "product_ids": [PRODUCT_ID],
                }))
                await ws.send(json.dumps({
                    "type": "subscribe",
                    "channel": "market_trades",
                    "product_ids": [PRODUCT_ID],
                }))

                while True:
                    msg = json.loads(await ws.recv())
                    channel = msg.get("channel")

                    if channel == "market_trades":
                        _handle_market_trades(state, msg)
                        continue

                    if channel in ("level2", "l2_data"):
                        _handle_level2(state, msg)
                        continue

        except Exception as exc:
            print(f"[ws] error: {exc} (reconnecting in 2s)")
            await asyncio.sleep(2)


def _handle_market_trades(state: MarketState, msg: dict) -> None:
    """Parse market trade prints and accumulate buy/sell volume buckets."""
    for event in msg.get("events", []):
        for trade in event.get("trades", []):
            if trade.get("product_id") != PRODUCT_ID:
                continue

            size = _to_float(trade.get("size", "0"))
            if size is None:
                continue

            side = (trade.get("side") or "").upper()
            state.add_trade(side=side, size=size)


def _handle_level2(state: MarketState, msg: dict) -> None:
    """Apply Coinbase Level-2 snapshot/update messages to the shared order book."""
    ts = msg.get("timestamp")
    for event in msg.get("events", []):
        if event.get("product_id") != PRODUCT_ID:
            continue

        updates = event.get("updates", [])
        event_type = event.get("type")

        with state.book_lock:
            if event_type == "snapshot":
                state.reset_book()

            if event_type in ("snapshot", "update"):
                for update in updates:
                    state.book.apply(
                        update["side"],
                        float(update["price_level"]),
                        float(update["new_quantity"]),
                    )
                state.ready = True
                state.last_ts = ts


def start_ws_thread(state: MarketState) -> threading.Thread:
    """Start websocket ingestion in a daemon thread."""
    def runner() -> None:
        asyncio.run(ws_loop(state))

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    return thread
