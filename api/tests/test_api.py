import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.menu import MENU
from app.settings import Settings, get_settings


@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = lambda: Settings(
        environment="test",
        commit="abc1234",
        image_tag="sha-abc1234",
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_healthz(client: TestClient):
    response = client.get("/api/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version(client: TestClient):
    response = client.get("/api/version")
    assert response.status_code == 200
    assert response.json() == {
        "environment": "test",
        "commit": "abc1234",
        "image_tag": "sha-abc1234",
    }


def test_menu_file_is_valid():
    # Importing app.menu already parsed menu.json; check it has real content.
    assert MENU.items
    assert all(item.price >= 0 for item in MENU.items)


def test_menu(client: TestClient):
    response = client.get("/api/menu")
    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "USD"
    assert len(body["items"]) == len(MENU.items)
    # Prices come back as exact strings, not floats.
    assert all(isinstance(item["price"], str) for item in body["items"])


def test_docs_live_under_api(client: TestClient):
    assert client.get("/api/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 404


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("GIT_SHA", "def5678")
    monkeypatch.setenv("IMAGE_TAG", "sha-def5678")
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()
    assert settings == Settings(environment="staging", commit="def5678", image_tag="sha-def5678")
