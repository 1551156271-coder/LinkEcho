import importlib.util
from pathlib import Path
import sys

from fastapi.testclient import TestClient


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_health_returns_ok_status():
    spec = importlib.util.find_spec("app.main")
    assert spec is not None
    assert Path(spec.origin).is_relative_to(BACKEND_ROOT)

    from app.main import app

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
