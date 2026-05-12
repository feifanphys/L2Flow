"""Dash application factory."""

from __future__ import annotations

from dash import Dash, Input, Output, dcc, html

from .coinbase_ws import start_ws_thread
from .config import PRODUCT_ID, REFRESH_MS, WINDOW
from .plotting import make_heatmap_figure, make_orderbook_figure, tick_update
from .state import MarketState


def create_app() -> Dash:
    """Create and configure the Dash app."""
    state = MarketState(window=WINDOW)
    start_ws_thread(state)

    app = Dash(__name__)
    app.layout = html.Div(
        style={"maxWidth": "1200px", "margin": "0 auto", "fontFamily": "Arial"},
        children=[
            html.H2(f"Coinbase L2 Realtime Heatmap — {PRODUCT_ID}"),
            html.Div(id="status", style={"marginBottom": "10px"}),
            dcc.Graph(id="heatmap"),
            dcc.Graph(id="orderbook"),
            dcc.Interval(id="tick", interval=REFRESH_MS, n_intervals=0),
        ],
    )

    @app.callback(
        Output("heatmap", "figure"),
        Output("orderbook", "figure"),
        Output("status", "children"),
        Input("tick", "n_intervals"),
    )
    def on_tick(n):
        meta = tick_update(state, n)
        heatmap_fig, cur_mid0 = make_heatmap_figure(state)
        orderbook_fig = make_orderbook_figure(state)

        if meta is None or cur_mid0 is None:
            return heatmap_fig, orderbook_fig, "Waiting for best bid/ask..."

        bb, ba, mid0, label = meta
        return (
            heatmap_fig,
            orderbook_fig,
            f"latest={label} | bid={bb:.2f} ask={ba:.2f} "
            f"mid0={mid0:.2f} | window={len(state.history)}/{WINDOW}",
        )

    return app
