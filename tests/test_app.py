import cv2, numpy as np, pytest
from fastapi.testclient import TestClient
from backend.alerts.engine import classify
from backend.distance.estimator import estimate
from backend.main import app
from backend.schemas.models import Settings
from backend.services.monitor import Analyzer, State

class Fake:  # substitui o YOLO: testa o fluxo, não a precisão do modelo
    def detect(self, image, confidence):
        return [{"id": 1, "label": "person", "confidence": 0.9, "box": [10, 10, 60, 200]}]

@pytest.fixture
def client():
    app.state.monitor, app.state.detector_factory = State(), Fake
    return TestClient(app)

def test_distance():
    assert estimate("person", 340, 1000, 600, 1.0) == pytest.approx(5.0)
    assert estimate("kite", 100, 640, 480, 1.0) is None

@pytest.mark.parametrize("d,m,level", [(0.5, "still", "red"), (2, "still", "yellow"),
                         (5, "approaching", "yellow"), (5, "still", "green"), (None, "still", "unknown")])
def test_alerts(d, m, level):
    assert classify(d, m, Settings()) == level

def test_approaching():
    a = Analyzer(State())
    for i in range(10):
        out = a.process([{"id": 1, "label": "person", "box": [0, 10, 50, 110 + i * 25]}], 640, 480, now=i * 0.2)
    assert out[0]["motion"] == "approaching"

def test_rest_and_validation(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.post("/api/monitoring/start").json()["active"]
    assert client.put("/api/settings", json={"red_m": 3, "yellow_m": 2}).status_code == 422

def test_websocket(client):
    jpg = cv2.imencode(".jpg", np.zeros((240, 320, 3), np.uint8))[1].tobytes()
    client.post("/api/monitoring/start")
    with client.websocket_connect("/ws/detect") as ws:
        ws.send_bytes(jpg)
        assert ws.receive_json()["detections"][0]["label"] == "person"
        ws.send_bytes(b"lixo")
        assert "error" in ws.receive_json()
