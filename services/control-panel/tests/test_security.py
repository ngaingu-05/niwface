from fastapi.testclient import TestClient


def test_health_requires_no_token(panel):
    app, _ = panel
    response = TestClient(app).get("/api/health", headers={"host": "127.0.0.1:8080"})
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers["cache-control"] == "no-store"


def test_model_requires_token_and_headers(panel):
    app, _ = panel
    client = TestClient(app)
    assert client.get("/api/model", headers={"host": "127.0.0.1:8080"}).status_code == 401
    response = client.get("/api/model", headers={"host": "127.0.0.1:8080", "authorization": "Bearer wrong"})
    assert response.status_code == 401
    assert response.headers["content-security-policy"] == "default-src 'self'; frame-ancestors 'none'"
    assert response.headers["x-content-type-options"] == "nosniff"
