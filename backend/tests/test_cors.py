from fastapi.testclient import TestClient

from app.main import app


def test_retrieve_allows_frontend_cors_preflight():
    response = TestClient(app).options(
        "/api/retrieve",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
