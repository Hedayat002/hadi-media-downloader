import asyncio
import socket

import httpx
import pytest

from app import sources


@pytest.mark.parametrize("blocked", ["127.0.0.1", "::1", "169.254.169.254", "10.0.0.1", "224.0.0.1", "100.64.0.1", "::ffff:127.0.0.1"])
def test_dns_blocks_if_any_answer_is_restricted(monkeypatch, blocked):
    params = (socket.AF_INET, socket.SOCK_STREAM, 6, "", (blocked, 443))

    async def dns(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("1.1.1.1", 443)), params]

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", dns)
    with pytest.raises(sources.MediaError, match="restricted address"):
        asyncio.run(sources.resolve_public("media.example"))


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_pinned_dns_and_redirects(monkeypatch, tmp_path, status):
    async def dns(host):
        assert host == "media.example"
        return "1.1.1.1"

    def transport(request):
        assert request.url.host == "1.1.1.1"
        assert request.extensions["sni_hostname"] == "media.example"
        assert request.headers["host"] == "media.example"
        return httpx.Response(status, headers={"Location": "https://unused.example/other"})

    original = httpx.AsyncClient
    monkeypatch.setattr(sources, "resolve_public", dns)
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(transport), **kwargs))
    with pytest.raises(sources.MediaError, match="Redirects are disabled"):
        asyncio.run(sources.fetch_file("https://media.example/source.mp4", tmp_path / "media", 100, 2, lambda *_: None))
    assert not (tmp_path / "media").exists()
