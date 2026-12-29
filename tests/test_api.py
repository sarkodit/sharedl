"""API tests for ShareDL FastAPI endpoints."""

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "best" in body["presets"]


def test_pwa_routes_served():
    assert client.get("/").status_code == 200
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert "share_target" in manifest.json()
    assert client.get("/sw.js").status_code == 200


def test_api_info_rejects_missing_url():
    res = client.post("/api/info", json={"text": "tidak ada link"})
    assert res.status_code == 400


def test_api_info_returns_metadata():
    fake_meta = {
        "title": "Demo Video",
        "thumbnail": "https://example.com/thumb.jpg",
        "duration": 42,
        "uploader": "Creator",
        "platform": "YouTube",
        "webpage_url": "https://youtube.com/watch?v=abc",
    }
    with patch("app.main.fetch_info", return_value=fake_meta):
        res = client.post("/api/info", json={"text": "Tonton ini https://youtube.com/watch?v=abc"})
    assert res.status_code == 200
    assert res.json()["title"] == "Demo Video"


def test_api_download_streams_and_cleans_up(tmp_path: Path):
    work_dir = tmp_path / "dl"
    work_dir.mkdir()
    sample_file = work_dir / "sample.mp4"
    sample_file.write_bytes(b"fake-mp4-bytes")

    with patch("app.main.download_media", return_value=(sample_file, work_dir, "Demo Video.mp4")):
        res = client.get("/api/download", params={"url": "https://youtube.com/watch?v=abc", "preset": "best"})

    assert res.status_code == 200
    assert res.content == b"fake-mp4-bytes"
    assert "attachment" in res.headers["content-disposition"]
    assert not work_dir.exists()
