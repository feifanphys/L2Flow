"""Plotly figure builders for the DepthScope dashboard."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import (
    HEATMAP_HEIGHT,
    HEATMAP_WIDTH,
    LEVELS,
    LEVELS_OB,
    LOG_ALPHA,
    ORDERBOOK_HEIGHT,
    ORDERBOOK_WIDTH,
    PRODUCT_ID,
    TICK_SIZE,
    TICK_SIZE_OB,
    WINDOW,
)
from .orderbook import (
    build_mid_relative_column_total_size,
    shift_with_zeros,
    snap_to_grid,
)
from .state import MarketState


def apply_transparent_nogrid(fig: go.Figure) -> go.Figure:
    """Use transparent backgrounds, no grid, and a black plot border."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor="black",
        linewidth=1,
        mirror=True,
    )
    fig.update_yaxes(
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor="black",
        linewidth=1,
        mirror=True,
    )
    return fig


def tick_update(state: MarketState, tick_id: int):
    """Create one UI tick snapshot and append it to rolling history."""
    with state.book_lock:
        if not state.ready:
            return None
        bids = dict(state.book.bids)
        asks = dict(state.book.asks)
        ts = state.last_ts
        bb = max(bids) if bids else None
        ba = min(asks) if asks else None

    buy_tick, sell_tick, buy_cnt_tick, sell_cnt_tick = state.drain_trade_buckets()

    if bb is None or ba is None:
        return None

    mid = 0.5 * (bb + ba)
    mid0 = snap_to_grid(mid, TICK_SIZE)
    z = build_mid_relative_column_total_size(bids, asks, mid0, LEVELS, TICK_SIZE)
    label = ts if ts else str(tick_id)

    state.history.append((
        mid0,
        z,
        label,
        bb,
        ba,
        buy_tick,
        sell_tick,
        buy_cnt_tick,
        sell_cnt_tick,
    ))
    return bb, ba, mid0, label


def make_heatmap_figure(state: MarketState):
    """Build heatmap + best bid/ask step curves + buy/sell volume subplot."""
    if len(state.history) == 0:
        fig = go.Figure()
        fig.update_layout(title="Waiting for snapshot / ticks...", height=520)
        return apply_transparent_nogrid(fig), None

    cur_mid0, _, _, _, _, _, _, _, _ = state.history[-1]
    y_offsets = np.arange(-LEVELS, LEVELS + 1, dtype=int)

    k = len(state.history)
    x = list(range(-k + 1, 1))  # newest at 0, fixed width via axis range below.

    cols = []
    labels = []
    bid_line = []
    ask_line = []
    buys = []
    sells = []

    for (mid_i, z_i, label_i, bb_i, ba_i, buy_i, sell_i, _, _), _x_i in zip(state.history, x):
        shift_steps = int(round((mid_i - cur_mid0) / TICK_SIZE))
        cols.append(shift_with_zeros(z_i, shift_steps))
        labels.append(label_i)

        bid_off = (bb_i - cur_mid0) / TICK_SIZE
        ask_off = (ba_i - cur_mid0) / TICK_SIZE
        bid_line.append(max(-LEVELS, min(LEVELS, bid_off)))
        ask_line.append(max(-LEVELS, min(LEVELS, ask_off)))

        buys.append(float(buy_i))
        sells.append(float(sell_i))

    z_raw = np.column_stack(cols)
    log_z = np.log1p(LOG_ALPHA * z_raw)
    zmax = float(np.max(log_z)) if log_z.size else 1.0
    if zmax <= 0:
        zmax = 1.0

    tick_every = max(1, (2 * LEVELS + 1) // 10)
    tickvals = y_offsets[::tick_every]
    ticktext = [f"{cur_mid0 + off * TICK_SIZE:.2f}" for off in tickvals]

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.78, 0.22],
    )

    fig.add_trace(go.Heatmap(
        z=log_z,
        x=x,
        y=y_offsets,
        zmin=0,
        zmax=zmax,
        colorscale=[(0.0, "black"), (1.0, "white")],
        showscale=False,
        zsmooth=False,
        customdata=z_raw,
        hovertemplate=(
            "t=%{x}<br>"
            "offset=%{y} bins<br>"
            "raw_size=%{customdata:.6f}<br>"
            "log_intensity=%{z:.4f}<extra></extra>"
        ),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=x,
        y=ask_line,
        mode="lines",
        line=dict(color="green", width=1),
        line_shape="hv",
        name="Best Ask",
        hovertemplate="Best Ask<br>t=%{x}<br>offset=%{y}<extra></extra>",
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=x,
        y=bid_line,
        mode="lines",
        line=dict(color="red", width=1),
        line_shape="hv",
        name="Best Bid",
        hovertemplate="Best Bid<br>t=%{x}<br>offset=%{y}<extra></extra>",
    ), row=1, col=1)

    # Coinbase side marks the resting-side trade. The labels below follow your latest convention:
    # resting SELL order traded => active BUY; resting BUY order traded => active SELL.
    fig.add_trace(go.Bar(
        x=x,
        y=sells,
        name="BUY Vol",
        marker=dict(color="rgba(0, 200, 0, 0.85)"),
        hovertemplate="BUY<br>t=%{x}<br>vol=%{y:.6f}<extra></extra>",
    ), row=2, col=1)

    fig.add_trace(go.Bar(
        x=x,
        y=[-v for v in buys],
        name="SELL Vol",
        marker=dict(color="rgba(200, 0, 0, 0.85)"),
        hovertemplate="SELL<br>t=%{x}<br>vol=%{customdata:.6f}<extra></extra>",
        customdata=np.array(buys, dtype=float),
    ), row=2, col=1)

    fig.update_layout(
        title=f"Order Book Heatmap + Trades Volume (rolling {WINDOW} ticks) — {PRODUCT_ID}",
        height=HEATMAP_HEIGHT,
        width=HEATMAP_WIDTH,
        margin=dict(l=75, r=20, t=55, b=45),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    maxv = max(max(buys) if buys else 0, max(sells) if sells else 0, 1e-9)
    fig.update_xaxes(range=[-(WINDOW - 1), 0], row=2, col=1)
    fig.update_yaxes(range=[-1.2 * maxv, 1.2 * maxv], title_text="Vol (BUY + / SELL −)", row=2, col=1)
    fig.update_yaxes(zeroline=True, zerolinecolor="black", zerolinewidth=1, row=2, col=1)

    fig.update_yaxes(
        range=[-LEVELS, LEVELS],
        tickmode="array",
        tickvals=tickvals.tolist(),
        ticktext=ticktext,
        row=1,
        col=1,
    )

    for r in (1, 2):
        fig.update_xaxes(showgrid=False, zeroline=False, showline=True, linecolor="black", linewidth=1, mirror=True, row=r, col=1)
        fig.update_yaxes(showgrid=False, zeroline=False, showline=True, linecolor="black", linewidth=1, mirror=True, row=r, col=1)

    return fig, cur_mid0


def make_orderbook_figure(state: MarketState):
    """Build current-time fixed-ladder order book figure."""
    with state.book_lock:
        if not state.ready:
            fig = go.Figure()
            fig.update_layout(title="Waiting for snapshot...", height=ORDERBOOK_HEIGHT)
            return apply_transparent_nogrid(fig)

        bids = dict(state.book.bids)
        asks = dict(state.book.asks)
        bb = max(bids) if bids else None
        ba = min(asks) if asks else None

    if bb is None or ba is None:
        fig = go.Figure()
        fig.update_layout(title="Waiting for best bid/ask...", height=ORDERBOOK_HEIGHT)
        return apply_transparent_nogrid(fig)

    mid = 0.5 * (bb + ba)
    mid0 = snap_to_grid(mid, TICK_SIZE_OB)
    offsets = np.arange(-LEVELS_OB, LEVELS_OB + 1, dtype=int)
    prices = mid0 + offsets * TICK_SIZE_OB

    bids_bin = {}
    for p, q in bids.items():
        pg = snap_to_grid(p, TICK_SIZE_OB)
        bids_bin[pg] = bids_bin.get(pg, 0.0) + q

    asks_bin = {}
    for p, q in asks.items():
        pg = snap_to_grid(p, TICK_SIZE_OB)
        asks_bin[pg] = asks_bin.get(pg, 0.0) + q

    bid_sizes = np.array([bids_bin.get(float(p), 0.0) for p in prices], dtype=float)
    ask_sizes = np.array([asks_bin.get(float(p), 0.0) for p in prices], dtype=float)
    max_size = float(max(np.max(bid_sizes), np.max(ask_sizes), 1.0))

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=ask_sizes,
        y=prices,
        orientation="h",
        name="Asks",
        marker=dict(color="green"),
        text=[("" if q == 0 else f"{q:.4f}") for q in ask_sizes],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="Ask<br>price=%{y:.2f}<br>size=%{x:.6f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=bid_sizes,
        y=prices,
        orientation="h",
        name="Bids",
        marker=dict(color="red"),
        text=[("" if q == 0 else f"{q:.4f}") for q in bid_sizes],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="Bid<br>price=%{y:.2f}<br>size=%{x:.6f}<extra></extra>",
    ))

    fig.update_layout(
        title=f"LOB (±{LEVELS_OB}) — {PRODUCT_ID}",
        barmode="overlay",
        bargap=0.02,
        height=ORDERBOOK_HEIGHT,
        width=ORDERBOOK_WIDTH,
        margin=dict(l=70, r=45, t=45, b=35),
    )
    fig.update_xaxes(range=[0, max_size * 1.20], title_text="Size (BTC)")
    fig.update_yaxes(title_text="Price")
    fig.add_hline(y=mid0, line_width=1, line_dash="dash")

    return apply_transparent_nogrid(fig)
