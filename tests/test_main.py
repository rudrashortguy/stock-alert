from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_create_alert():
    r = client.post("/api/alerts", json={"symbol": "AAPL", "target_price": 200, "direction": "above"})
    assert r.status_code == 200
    d = r.json()
    assert d["symbol"] == "AAPL"
    assert d["direction"] == "above"

def test_create_alert_invalid_direction():
    r = client.post("/api/alerts", json={"symbol": "AAPL", "target_price": 200, "direction": " sideways "})
    assert r.status_code == 400

def test_list_alerts():
    r = client.get("/api/alerts")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_triggers_history():
    r = client.get("/api/alerts/triggers")
    assert r.status_code == 200

def test_delete_alert():
    r = client.post("/api/alerts", json={"symbol": "TSLA", "target_price": 300, "direction": "below"})
    aid = r.json()["id"]
    r2 = client.delete(f"/api/alerts/{aid}")
    assert r2.status_code == 200
