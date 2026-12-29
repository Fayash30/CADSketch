from fastapi.testclient import TestClient

from cadsketch.app.main import app
from cadsketch.app.schemas import ToolRequest


client = TestClient(app)


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_sample_drawing():
    response = client.get("/api/sample")

    assert response.status_code == 200
    assert len(response.json()["entities"]) > 0


def test_invalid_drawing():
    response = client.post(
        "/api/validate",
        json={
            "entities": [
                {
                    "type": "rectangle",
                    "x": 0,
                    "y": 0,
                    "width": -100,
                    "height": 200
                }
            ]
        }
    )

    assert response.status_code == 422


def test_tool_execution():

    response = client.post(
        "/api/tools/execute",
        json={
            "calls": [
                {
                    "name": "create_circle",
                    "arguments": {
                        "cx": 100,
                        "cy": 100,
                        "radius": 500
                    }
                }
            ]
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["drawing"]["entities"][0]["radius"] == 500
    assert result["trace"][0]["name"] == "create_circle"


def test_ai_generation(monkeypatch):

    def mock_plan(prompt):

        return ToolRequest(
            calls=[
                {
                    "name": "create_rectangle",
                    "arguments": {
                        "x": 0,
                        "y": 0,
                        "width": 5000,
                        "height": 4000,
                        "label": "Bedroom"
                    }
                }
            ]
        )

    monkeypatch.setattr(
        "cadsketch.app.main.plan_drawing",
        mock_plan
    )

    response = client.post(
        "/api/generate",
        json={"prompt": "Draw a bedroom"}
    )

    assert response.status_code == 200

    result = response.json()

    assert result["drawing"]["entities"][0]["width"] == 5000


def test_ai_failure(monkeypatch):

    def mock_failure(prompt):
        raise RuntimeError("API unavailable")

    monkeypatch.setattr(
        "cadsketch.app.main.plan_drawing",
        mock_failure
    )

    response = client.post(
        "/api/generate",
        json={"prompt": "Draw a bedroom"}
    )

    assert response.status_code == 503