import asyncio
import ipaddress
import re
import socket
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx


class MediaError(Exception):
    def __init__(self, code: str, message: str, status: int = 422):
        self.code = code
        self.message = message
        self.status = status


OFFICIAL = {
    "YouTube": ("https://support.google.com/youtube/answer/56100", "Download your uploads via YouTube Studio or Google Takeout."),
    "Instagram": ("https://accountscenter.instagram.com/info_and_permissions/", "Check the Reel’s Share menu for Download, or export your own posts through Accounts Center."),
    "Facebook": ("https://accountscenter.facebook.com/info_and_permissions/", "Export your own media through Accounts Center, or use a download option when Facebook provides one."),
}


def parse_url(value: str):
    if not value or len(value) > 2048 or any(c.isspace() or ord(c) < 32 for c in value) or "\\" in value:
        raise MediaError("INVALID_URL", "Enter a valid HTTPS URL.")
    try:
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None or url.port is not None or url.fragment:
            raise ValueError
        return url
    except ValueError:
        raise MediaError("INVALID_URL", "Enter a valid HTTPS URL without credentials or a custom port.") from None


def identify(value: str) -> tuple[str, str]:
    url = parse_url(value)
    host, path = url.hostname, url.path.rstrip("/")
    video_id = None
    if host == "youtu.be":
        video_id = path[1:]
    if host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if path == "/watch":
            ids = parse_qs(url.query).get("v", [])
            video_id = ids[0] if len(ids) == 1 else None
        else:
            match = re.fullmatch(r"/shorts/([\w-]+)", path, re.ASCII)
            video_id = match[1] if match else None
    if host in {"youtu.be", "youtube.com", "www.youtube.com", "m.youtube.com"}:
        if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return "YouTube", "https://www.youtube.com/watch?v=" + video_id
    elif host in {"instagram.com", "www.instagram.com", "m.instagram.com"}:
        if re.fullmatch(r"/(?:reel|p|tv|share(?:/reel|/p)?)/[A-Za-z0-9_-]+", path):
            return "Instagram", "https://www.instagram.com" + path + "/"
    elif host in {"facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch"}:
        if host == "fb.watch" and re.fullmatch(r"/[A-Za-z0-9_-]+", path):
            return "Facebook", "https://fb.watch" + path + "/"
        if host != "fb.watch":
            if path in {"/watch", "/video.php"}:
                ids = parse_qs(url.query).get("v", [])
                if len(ids) == 1 and re.fullmatch(r"[0-9]+", ids[0]):
                    return "Facebook", "https://www.facebook.com/watch/?v=" + ids[0]
            if re.fullmatch(r"/(?:reels?|videos|share/(?:v|r)|[A-Za-z0-9._-]+/videos)/[A-Za-z0-9_-]+", path):
                return "Facebook", "https://www.facebook.com" + path + "/"
    raise MediaError("UNSUPPORTED_SOURCE", "Use a supported social video link or an administrator-approved media URL.")


async def resolve_public(host: str) -> str:
    records = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = {ipaddress.ip_address(record[4][0]) for record in records}
    if not addresses or any(not ip.is_global or ip.is_multicast or ip.is_reserved for ip in addresses):
        raise MediaError("UNSAFE_SOURCE", "The approved source resolves to a restricted address.")
    return str(min(addresses, key=lambda ip: (ip.version, int(ip))))


async def fetch_file(url: str, destination: Path, limit: int, timeout: int, progress):
    parsed = parse_url(url)
    original = httpx.URL(url)
    try:
        async with asyncio.timeout(timeout):
            ip = await resolve_public(parsed.hostname)
            async with httpx.AsyncClient(trust_env=False, follow_redirects=False, timeout=12) as client:
                async with client.stream(
                    "GET", original.copy_with(host=ip),
                    headers={"Host": parsed.hostname, "Accept-Encoding": "identity"},
                    extensions={"sni_hostname": parsed.hostname},
                ) as response:
                    if response.status_code != 200:
                        raise MediaError("SOURCE_UNAVAILABLE", "The approved file was unavailable. Redirects are disabled.", 502)
                    if response.headers.get("content-encoding", "identity").lower() != "identity":
                        raise MediaError("SOURCE_UNAVAILABLE", "The media host must serve the original file without HTTP compression.", 502)
                    length = response.headers.get("content-length", "")
                    total = int(length) if length.isascii() and length.isdigit() and len(length) <= 12 else None
                    if total is not None and total > limit:
                        raise MediaError("FILE_TOO_LARGE", "The approved file exceeds the download size limit.", 413)
                    count = 0
                    with destination.open("xb") as output:
                        async for block in response.aiter_raw(chunk_size=65536):
                            count += len(block)
                            if count > limit:
                                raise MediaError("FILE_TOO_LARGE", "The approved file exceeds the download size limit.", 413)
                            output.write(block)
                            progress(count, total)
    except (httpx.HTTPError, OSError, TimeoutError, UnicodeError, ValueError):
        raise MediaError("SOURCE_UNAVAILABLE", "Could not retrieve the approved file over HTTPS.", 502) from None
