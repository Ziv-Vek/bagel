import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.menu import MENU
from app.settings import Settings, get_settings


@pytest.fixture
def secret_file(tmp_path: Path) -> Path:
    return tmp_path / "demo-secret"


@pytest.fixture
def client(secret_file: Path):
    app.dependency_overrides[get_settings] = lambda: Settings(
        environment="test",
        commit="abc1234",
        image_tag="sha-abc1234",
        secret_file=secret_file,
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


def test_secret_not_mounted(client: TestClient):
    assert client.get("/api/secret").json() == {"loaded": False, "sha256": None}


def test_secret_shows_a_fingerprint_not_the_value(client: TestClient, secret_file: Path):
    secret_file.write_bytes(b"bagels-are-boiled")
    response = client.get("/api/secret")
    assert response.json() == {
        "loaded": True,
        "sha256": hashlib.sha256(b"bagels-are-boiled").hexdigest()[:8],
    }
    assert "bagels-are-boiled" not in response.text


def test_rotated_secret_shows_without_restart(client: TestClient, secret_file: Path):
    secret_file.write_bytes(b"first")
    before = client.get("/api/secret").json()["sha256"]
    secret_file.write_bytes(b"second")
    after = client.get("/api/secret").json()["sha256"]
    assert before != after


def test_docs_live_under_api(client: TestClient):
    assert client.get("/api/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 404


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("GIT_SHA", "def5678")
    monkeypatch.setenv("IMAGE_TAG", "sha-def5678")
    monkeypatch.setenv("SECRET_FILE", "/mnt/secret/demo-secret")
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()
    assert settings == Settings(
        environment="staging",
        commit="def5678",
        image_tag="sha-def5678",
        secret_file=Path("/mnt/secret/demo-secret"),
    )
