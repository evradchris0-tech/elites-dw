"""M9 — smoke test de l'API (health), sans base ni LLM (CI-safe)."""
from fastapi.testclient import TestClient

from src.api.main import app


def test_health():
    client = TestClient(app)
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"status": "ok"}
