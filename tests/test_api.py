import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_predict_spam():
    r = client.post("/api/predict", json={
        "text": "WINNER! You have been selected. Call now to claim FREE prize worth $1000!"
    })
    assert r.status_code == 200
    data = r.json()
    assert data["label"] == "spam"
    assert data["probability"] > 0.5
    assert "keywords" in data

def test_predict_ham():
    r = client.post("/api/predict", json={
        "text": "Hey, are we still on for lunch tomorrow? Let me know!"
    })
    assert r.status_code == 200
    assert r.json()["label"] == "ham"

def test_predict_empty():
    r = client.post("/api/predict", json={"text": ""})
    assert r.status_code == 422  # Pydantic validation error

def test_stats():
    r = client.get("/api/stats")
    assert r.status_code == 200
    assert "total" in r.json()

def test_history():
    r = client.get("/api/history")
    assert r.status_code == 200
    assert isinstance(r.json(), list)