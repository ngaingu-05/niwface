from fastapi.testclient import TestClient


def test_predict_request_rejects_extra_fields(panel):
    app, _ = panel
    client = TestClient(app)
    response = client.post("/api/predict", headers={"host": "127.0.0.1:8080", "authorization": "Bearer wrong"}, json={"target_session_id": "x", "neutral_session_id": "y", "extra": 1})
    assert response.status_code == 401


def test_api_error_shape_for_bad_host(panel):
    app, _ = panel
    response = TestClient(app).get("/api/model", headers={"host": "evil.example"})
    assert response.status_code == 400
    assert set(response.json()) == {"error"}
