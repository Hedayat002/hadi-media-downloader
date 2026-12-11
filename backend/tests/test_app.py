import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main, media
from app.config import Settings
from app.sources import MediaError, identify


@pytest.fixture(scope="session")
def movie(tmp_path_factory):
    path = tmp_path_factory.mktemp("original") / "source.mp4"
    script = Path(__file__).parents[2] / "scripts" / "test-media.py"
    subprocess.run([sys.executable, str(script), str(path)], check=True)
    return path.read_bytes()


@pytest.fixture
def client():
    with TestClient(main.create_app()) as session:
        yield session


def upload(client, sample):
    return client.post("/api/v1/uploads", content=sample, headers={
        "X-Media-Authorized": "true", "X-Filename": "demo.mp4",
    })


def credentials(result):
    data = result.json()
    return data["job_id"], {"Authorization": f"Bearer {data['access_token']}"}


def wait_for(client, job_id, headers, stage):
    until = time.monotonic() + 12
    while time.monotonic() < until:
        response = client.get(f"/api/v1/jobs/{job_id}", headers=headers).json()
        if response["stage"] in (stage, "failed"):
            assert response["stage"] == stage, response
            return response
        time.sleep(0.05)
    pytest.fail(f"Job did not reach {stage}")


@pytest.mark.parametrize(("url", "platform", "end"), [
    ("https://www.youtube.com/watch?v=aB2_Yt4-xyz", "YouTube", "?v=aB2_Yt4-xyz"),
    ("https://youtube.com/shorts/aB2_Yt4-xyz?ref=x", "YouTube", "?v=aB2_Yt4-xyz"),
    ("https://youtu.be/aB2_Yt4-xyz?t=1", "YouTube", "?v=aB2_Yt4-xyz"),
    ("https://instagram.com/reel/Test_7", "Instagram", "/reel/Test_7/"),
    ("https://www.instagram.com/share/reel/Lk_9/", "Instagram", "/share/reel/Lk_9/"),
    ("https://instagram.com/p/Code_4/", "Instagram", "/p/Code_4/"),
    ("https://fb.watch/Code9/", "Facebook", "/Code9/"),
    ("https://www.facebook.com/share/v/Code9/", "Facebook", "/share/v/Code9/"),
    ("https://m.facebook.com/watch?v=123", "Facebook", "?v=123"),
])
def test_platform_urls(url, platform, end):
    name, canonical = identify(url)
    assert name == platform and canonical.endswith(end)


@pytest.mark.parametrize("url", [
    "http://youtube.com/watch?v=aB2_Yt4-xyz",
    "https://127.0.0.1/video",
    "https://[::1]/",
    "https://youtube.com.example.org/watch?v=aB2_Yt4-xyz",
    "https://foo@youtube.com/watch?v=aB2_Yt4-xyz",
    "https://youtube.com:444/watch?v=aB2_Yt4-xyz",
    "https://youtube.com/watch?v=aB2_Yt4-xyz#secret",
    "https://youtube.com/watch?v=aB2_Yt4-xyz&v=123",
    "https://youtube.com/watch?v=aB2_Yt4-xyz\n",
])
def test_invalid_urls(url):
    with pytest.raises(MediaError):
        identify(url)


@pytest.mark.parametrize(("url", "platform"), [
    ("https://youtu.be/aB2_Yt4-xyz", "YouTube"),
    ("https://instagram.com/reel/AbCd/", "Instagram"),
    ("https://facebook.com/reel/123", "Facebook"),
])
def test_official_options_without_scraping(client, url, platform):
    reply = client.post("/api/v1/analyze", json={"url": url, "authorized": True})
    assert reply.status_code == 200
    assert reply.json()["platform"] == platform
    assert reply.json()["eligible"] is False
    assert reply.json()["official_url"].startswith("https://")


def test_invalid_and_oversized_requests(client):
    assert client.post("/api/v1/analyze", content=b"x" * 8193).status_code == 413
    assert client.post("/api/v1/analyze", json={"url": True}).json()["error"]["code"] == "INVALID_REQUEST"
    assert client.post("/api/v1/analyze", json={"url": "https://youtu.be/aB2_Yt4-xyz", "authorized": False}).json()["error"]["code"] == "PERMISSION_REQUIRED"
    assert upload(client, b"broken").json()["error"]["code"] == "INVALID_MEDIA"
    assert not client.app.state.jobs.items
    with TestClient(main.create_app(Settings(max_bytes=100))) as small:
        assert upload(small, b"x" * 101).status_code == 413


@pytest.mark.parametrize(("format_id", "expected", "height"), [
    ("mp4-360", {"video", "audio"}, 360),
    ("mp4-original", {"video", "audio"}, 480),
    ("mp3-128", {"audio"}, None),
    ("m4a", {"audio"}, None),
    ("audio-copy", {"audio"}, None),
])
def test_real_conversion_and_cleanup(client, movie, tmp_path, format_id, expected, height):
    result = upload(client, movie)
    assert result.status_code == 201, result.text
    metadata = result.json()["metadata"]
    assert metadata["title"] == "Hadi Test Clip"
    assert metadata["creator"] == "Hadi Media Test"
    assert metadata["resolution"] == [854, 480]
    job_id, headers = credentials(result)
    assert client.get(f"/api/v1/jobs/{job_id}/thumbnail", headers=headers).headers["content-type"] == "image/jpeg"
    assert client.get(f"/api/v1/jobs/{job_id}", headers={"Authorization": "Bearer forged"}).status_code == 404
    assert client.post("/api/v1/download", json={"job_id": job_id, "format_id": "mp4-2160"}, headers=headers).status_code == 422
    assert client.post("/api/v1/download", json={"job_id": job_id, "format_id": format_id}, headers=headers).status_code == 202
    ready = wait_for(client, job_id, headers, "ready")
    assert ready["percent"] == 100 and ready["download_ticket"]
    assert client.get(f"/api/v1/jobs/{job_id}/download?ticket=bad").status_code == 404
    assert client.get(f"/api/v1/jobs/{job_id}", headers={"Authorization": "Bearer " + ready["download_ticket"]}).status_code == 404
    downloaded = client.get(f"/api/v1/jobs/{job_id}/download", params={"ticket": ready["download_ticket"]})
    assert downloaded.status_code == 200 and len(downloaded.content) > 1000
    assert "attachment" in downloaded.headers["content-disposition"]
    output = tmp_path / "result"
    output.write_bytes(downloaded.content)
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)]))
    assert {stream["codec_type"] for stream in probe["streams"]} == expected
    assert abs(float(probe["format"]["duration"]) - 2) < 0.15
    if height:
        assert next(stream["height"] for stream in probe["streams"] if stream["codec_type"] == "video") == height
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(output), "-f", "null", "-"], check=True)
    directory = client.app.state.jobs.items[job_id].directory
    assert client.delete(f"/api/v1/jobs/{job_id}", headers=headers).json()["stage"] == "cancelled"
    assert not directory.exists()


def test_rate_limits_origin_and_kill_switch(client):
    assert client.post("/api/v1/analyze", headers={"Origin": "https://unknown.invalid"}, json={}).status_code == 403
    request = {"url": "https://youtu.be/aB2_Yt4-xyz", "authorized": True}
    for _ in range(15):
        assert client.post("/api/v1/analyze", json=request).status_code == 200
    assert client.post("/api/v1/analyze", json=request).status_code == 429
    with TestClient(main.create_app(Settings(enabled=False))) as disabled:
        assert disabled.post("/api/v1/analyze", json=request).status_code == 503


def test_daily_limit_expiration_and_token(client, movie):
    with TestClient(main.create_app(Settings(daily_limit=1))) as service:
        first, headers = credentials(upload(service, movie))
        assert service.post("/api/v1/download", headers=headers, json={"job_id": first, "format_id": "m4a"}).status_code == 202
        wait_for(service, first, headers, "ready")
        second, other = credentials(upload(service, movie))
        assert service.post("/api/v1/download", headers=other, json={"job_id": second, "format_id": "m4a"}).status_code == 429
        jobs = service.app.state.jobs
        job = jobs.items[first]
        job.expires = time.monotonic() - 1
        assert service.get(f"/api/v1/jobs/{first}", headers=headers).status_code == 404
        assert not job.directory.exists()


def test_cancel_busy_worker(monkeypatch, movie):
    async def slow_conversion(*args):
        await asyncio.sleep(30)

    monkeypatch.setattr(media, "convert", slow_conversion)
    with TestClient(main.create_app(Settings(concurrency=1))) as service:
        job_id, headers = credentials(upload(service, movie))
        assert service.post("/api/v1/download", headers=headers, json={"job_id": job_id, "format_id": "m4a"}).status_code == 202
        assert upload(service, movie).status_code == 503
        assert service.delete(f"/api/v1/jobs/{job_id}", headers=headers).json()["stage"] == "cancelled"
        assert upload(service, movie).status_code == 201


def test_subprocess_timeout(tmp_path):
    with pytest.raises(MediaError, match="time limit"):
        asyncio.run(media.run([sys.executable, "-c", "import time; time.sleep(5)"], 0.1, tmp_path))


def test_approved_provider_workflow(client, movie, monkeypatch):
    async def authorized_fixture(url, destination, limit, timeout, progress):
        assert url == "https://media.example/approved.mp4"
        destination.write_bytes(movie)
        progress(len(movie), len(movie))

    monkeypatch.setattr(main, "fetch_file", authorized_fixture)
    catalog = {"https://www.youtube.com/watch?v=aB2_Yt4-xyz": "https://media.example/approved.mp4"}
    with TestClient(main.create_app(Settings(catalog=catalog))) as service:
        response = service.post("/api/v1/analyze", json={"url": "https://youtu.be/aB2_Yt4-xyz", "authorized": True})
        assert response.status_code == 202
        job_id, headers = credentials(response)
        wait_for(service, job_id, headers, "analyzed")
