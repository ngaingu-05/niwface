from fastapi.testclient import TestClient


def test_live_routes_proxy_to_receiver(panel, monkeypatch):
    app, _ = panel

    class FakeReceiver:
        def status(self):
            return {"state": "active", "calibration_frames": 180, "calibration_target": 180, "window_frames": 60, "connected_clients": 1, "received_frames": 240, "raw_label": "happy", "smoothed_label": "happy", "label_counts": {"happy": 1}, "last_update": 1.0}

        def calibrate(self):
            return {"state": "calibrating", "calibration_frames": 0, "calibration_target": 180}

    app.state.live_receiver = FakeReceiver()
    client = TestClient(app)
    headers = {"host": "127.0.0.1:8080", "authorization": "Bearer test-token"}
    status = client.get("/api/live/status", headers=headers)
    assert status.status_code == 200
    assert status.json()["smoothed_label"] == "happy"
    calibration = client.post("/api/live/calibrate", headers=headers)
    assert calibration.status_code == 200
    assert calibration.json()["state"] == "calibrating"
