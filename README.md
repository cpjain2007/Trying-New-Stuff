# Trade-Level Correlation Dashboard

This repository contains a local Dash app for inspecting sample trade-level
correlation sensitivity data.

## Setup

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run the app

```bash
python scripts/trade_level_dash_app.py
```

Open <http://127.0.0.1:8051>.

## Regenerate sample data

The sample CSV files are already checked in. To regenerate them:

```bash
python scripts/generate_sample_correlation_pairs.py
python scripts/generate_sample_correlation_trades.py
```
