# JARVIS — AI Trading & Market Assistant

Python-based trading assistant combining live market data, risk-based position sizing, economic calendar filtering, and an OpenAI-powered chat/voice interface with a Flask backend and optional PyQt6 desktop UI.

## Features
- **Live Market Prices**: Fetches EUR/USD via `yfinance` and BTC/USD via CoinGecko API.
- **Market Structure Analysis**: Calculates Previous Day High (PDH), Previous Day Low (PDL), and Equilibrium (50%) levels.
- **Position Sizing**: Computes lot sizes (Forex) and asset quantities (BTC) from account risk percentage and stop-loss distance.
- **Economic Calendar**: Filters high-impact macro news (USD, EUR, FOMC, CPI, NFP) from DailyFX RSS.
- **Web & Desktop UI**: Flask API (`app.py`) plus PyQt6 `QWebEngineView` desktop wrapper (`gui.py`).

## Setup
1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Set your OpenAI API key (see `.env.example`):
   ```bash
   export OPENAI_API_KEY="your_key_here"
   ```
3. Run the Flask server or desktop GUI:
   ```bash
   python app.py
   # or
   python gui.py
   ```
