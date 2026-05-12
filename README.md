# L2Flow

Realtime cryptocurrency order book heatmap and market flow visualization using Coinbase Level-2 data.

This project reconstructs and visualizes the live limit order book, executed trade flow, and liquidity dynamics in realtime using the Coinbase Advanced Trade WebSocket API.

---

## Current Features

- Realtime Level-2 order book reconstruction
- Recentered rolling order book heatmap
- Best bid / best ask tracking
- Trade volume visualization
- Buy vs sell trade flow separation
- Mid-price centered liquidity ladder
- Fixed-width rolling time window
- Log-scaled liquidity heatmap for enhanced visualization of small orders
- Realtime interactive Plotly + Dash UI
- Lightweight architecture with websocket streaming

---

## Visualization Components

### Order Book Heatmap

- Rolling liquidity heatmap centered on the latest mid-price
- Historical liquidity dynamically recentered to maintain visual alignment
- Grayscale intensity map:
  - black = no liquidity
  - brighter = larger resting size
- Overlayed best bid and best ask step curves

### Trade Volume Panel

- Separate buy and sell trade volume bars
- Realtime executed volume tracking
- Shared synchronized time axis with the heatmap

### Current Order Book Ladder

- Fixed number of price levels around the current mid-price
- Ask liquidity shown in green
- Bid liquidity shown in red
- Vertically aligned price ladder

---

## Example

![Heatmap Example](screenshots/Screenshot1.png)
![LOB](screenshots/Screenshot2.png)

---

## Quick Start

Clone the repository and install dependencies:

```bash
git clone https://github.com/feifanphys/L2Flow.git
cd L2Flow
pip install -r requirements.txt
```

Start the python backend:

```bash
python main.py
```

Open the realtime dashboard:

```bash
http://127.0.0.1:8050
```

## Data Source

Market data is streamed from the Coinbase Advanced Trade WebSocket API.

Channels used:

- level2
- market_trades (matched order)

WebSocket endpoint:

```
wss://advanced-trade-ws.coinbase.com
```

## Architecture

Data Pipeline

```
Coinbase WebSocket
        ↓
Realtime Order Book Reconstruction
        ↓
Liquidity Ladder Binning
        ↓
Rolling Historical Window
        ↓
Heatmap + Trade Volume Visualization
```

---

## TODO List

### Data Storage

- [ ] Parquet-based market data recording
- [ ] Replay engine for historical sessions
- [ ] Session compression and batching

---

### Enhanced Visualization

- [ ] Interactive display
- [ ] Multi-symbol support
- [ ] Trade signal overlay

---

### Quantitative Analysis

- [ ] Order flow imbalance signals
- [ ] Market microstructure metrics
- [ ] Liquidity clustering analysis
- [ ] Spoofing / layering detection
- [ ] Trade aggressor analysis

---

## Motivation


This project was built to explore and visualize realtime market microstructure, order flow dynamics, and liquidity visualization using public cryptocurrency exchange data.

Limitation:
The time resolution is limited by the free Websocket API provided by Coinbase. 

---

## Disclaimer

This project is intended for educational and research purposes only.
It is not financial advice.

---

## License

MIT License