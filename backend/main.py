import sqlite3, os, requests, datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler

app = FastAPI()
DB = Path("alerts.db")
ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", "")
scheduler = BackgroundScheduler()

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY, symbol TEXT, target_price REAL, direction TEXT, triggered INTEGER DEFAULT 0, created_at TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS triggers (id INTEGER PRIMARY KEY, alert_id INTEGER, symbol TEXT, price REAL, triggered_at TEXT)")
    conn.commit(); conn.close()

init_db()

class AlertCreate(BaseModel):
    symbol: str
    target_price: float
    direction: str  # "above" or "below"

def fetch_price(symbol: str) -> float:
    url = "https://www.alphavantage.co/query"
    r = requests.get(url, params={"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": ALPHA_VANTAGE_KEY}, timeout=10)
    r.raise_for_status()
    data = r.json()
    price = data.get("Global Quote", {}).get("05. price")
    if not price:
        raise ValueError(f"No price for {symbol}: {data}")
    return float(price)

def check_alerts():
    if not ALPHA_VANTAGE_KEY:
        return
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, symbol, target_price, direction FROM alerts WHERE triggered=0").fetchall()
    for aid, symbol, target, direction in rows:
        try:
            price = fetch_price(symbol)
        except Exception:
            continue
        triggered = (direction == "above" and price >= target) or (direction == "below" and price <= target)
        if triggered:
            conn.execute("UPDATE alerts SET triggered=1 WHERE id=?", (aid,))
            conn.execute("INSERT INTO triggers (alert_id, symbol, price, triggered_at) VALUES (?, ?, ?, ?)",
                         (aid, symbol, price, datetime.datetime.utcnow().isoformat()))
    conn.commit(); conn.close()

scheduler.add_job(check_alerts, "interval", minutes=5)
scheduler.start()

@app.post("/api/alerts")
def create_alert(body: AlertCreate):
    if body.direction not in ("above", "below"):
        raise HTTPException(400, "direction must be 'above' or 'below'")
    conn = sqlite3.connect(DB)
    cur = conn.execute("INSERT INTO alerts (symbol, target_price, direction, created_at) VALUES (?, ?, ?, ?)",
                       (body.symbol.upper(), body.target_price, body.direction, datetime.datetime.utcnow().isoformat()))
    conn.commit(); conn.close()
    return {"id": cur.lastrowid, **body.model_dump()}

@app.get("/api/alerts")
def list_alerts():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, symbol, target_price, direction, triggered, created_at FROM alerts ORDER BY id DESC").fetchall()
    conn.close()
    return [{"id": r[0], "symbol": r[1], "target_price": r[2], "direction": r[3], "triggered": bool(r[4]), "created_at": r[5]} for r in rows]

@app.get("/api/alerts/triggers")
def trigger_history():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, alert_id, symbol, price, triggered_at FROM triggers ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return [{"id": r[0], "alert_id": r[1], "symbol": r[2], "price": r[3], "triggered_at": r[4]} for r in rows]

@app.delete("/api/alerts/{alert_id}")
def delete_alert(alert_id: int):
    conn = sqlite3.connect(DB)
    conn.execute("DELETE FROM alerts WHERE id=?", (alert_id,))
    conn.execute("DELETE FROM triggers WHERE alert_id=?", (alert_id,))
    conn.commit(); conn.close()
    return {"ok": True}
