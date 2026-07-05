# Stock Alert

Monitor stock prices and get notified when they cross your target. Uses Alpha Vantage for price data.

## Alpha Vantage API Setup

1. Sign up at https://www.alphavantage.co/support/#api-key (free tier: 5 calls/min, 500/day)
2. Set the environment variable:
   ```bash
   export ALPHA_VANTAGE_KEY="your_key_here"
   ```
3. Without the key, the background checker silently skips (no alerts fire).

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/alerts` | Create alert `{symbol, target_price, direction: "above"|"below"}` |
| GET | `/api/alerts` | List all alerts |
| GET | `/api/alerts/triggers` | Trigger history (last 50) |
| DELETE | `/api/alerts/{id}` | Delete an alert |

## Run

```bash
pip install fastapi uvicorn requests apscheduler
export ALPHA_VANTAGE_KEY="your_key"
uvicorn backend.main:app --reload
```
