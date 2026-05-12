"""Application configuration for DepthScope."""

WS_URL = "wss://advanced-trade-ws.coinbase.com"
PRODUCT_ID = "BTC-USD"

# UI refresh / rolling window
REFRESH_MS = 200
WINDOW = 200

# Heatmap ladder
LEVELS = 120
TICK_SIZE = 0.5
LOG_ALPHA = 5.0

# Heatmap figure size
HEATMAP_HEIGHT = 600
HEATMAP_WIDTH = 800

# Current order-book ladder
LEVELS_OB = 25
TICK_SIZE_OB = TICK_SIZE
ORDERBOOK_HEIGHT = 480
ORDERBOOK_WIDTH = 420
