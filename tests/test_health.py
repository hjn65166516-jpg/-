from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "wonder-quest"}


def test_health_is_the_only_application_route() -> None:
    routes = {(route.path, tuple(sorted(route.methods or ()))) for route in app.routes}

    assert routes == {("/health", ("GET",))}
