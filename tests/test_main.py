import os
import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = "test_urls.db"
os.environ["DATABASE_PATH"] = TEST_DB_PATH

from main import app, repo

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_and_teardown():
    # Re-initialize clean test repository
    repo.db_path = TEST_DB_PATH
    from app.database import init_db
    init_db(TEST_DB_PATH)
    yield
    if os.path.exists(TEST_DB_PATH):
        try:
            os.remove(TEST_DB_PATH)
        except PermissionError:
            pass


def test_homepage_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "SwiftRoute" in response.text


def test_shorten_valid_url():
    payload = {"url": "https://fastapi.tiangolo.com/"}
    res = client.post("/api/shorten", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert "code" in data
    assert data["original_url"] == "https://fastapi.tiangolo.com/"
    assert data["clicks"] == 0
    assert "short_url" in data


def test_custom_code_alias():
    payload = {"url": "https://python.org", "custom_code": "python-rocks"}
    res = client.post("/api/shorten", json=payload)
    assert res.status_code == 201
    assert res.json()["code"] == "python-rocks"

    # Duplicate code should return 409 conflict
    duplicate_res = client.post("/api/shorten", json=payload)
    assert duplicate_res.status_code == 409


def test_invalid_urls():
    # Missing scheme/invalid
    res = client.post("/api/shorten", json=payload := {"url": "invalid-url"})
    assert res.status_code in (400, 422)


def test_redirection_and_analytics():
    target = "https://httpbin.org/get"
    res = client.post("/api/shorten", json={"url": target, "custom_code": "redir-test"})
    assert res.status_code == 201

    # Trigger redirection
    redir_res = client.get("/redir-test", follow_redirects=False)
    assert redir_res.status_code == 307
    assert redir_res.headers["location"] == target

    # Check stats endpoint
    stats_res = client.get("/api/links/redir-test")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["clicks"] == 1
    assert len(stats["recent_clicks"]) == 1


def test_qr_code_endpoint():
    res = client.post("/api/shorten", json={"url": "https://github.com", "custom_code": "qr-test"})
    assert res.status_code == 201

    qr_res = client.get("/api/links/qr-test/qr")
    assert qr_res.status_code == 200
    assert qr_res.headers["content-type"] == "image/svg+xml"
    assert "<svg" in qr_res.text


def test_delete_endpoint():
    res = client.post("/api/shorten", json={"url": "https://duckduckgo.com", "custom_code": "del-test"})
    assert res.status_code == 201

    del_res = client.delete("/api/links/del-test")
    assert del_res.status_code == 200

    # Subsequent access should 404
    get_res = client.get("/del-test", follow_redirects=False)
    assert get_res.status_code == 404
