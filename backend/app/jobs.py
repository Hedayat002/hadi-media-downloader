import asyncio
import hashlib
import hmac
import secrets
import shutil
import tempfile
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from pathlib import Path

from .sources import MediaError

ACTIVE = {"queued", "analyzing", "downloading", "processing"}


@dataclass
class Job:
    id: str
    directory: Path
    title: str
    platform: str
    state: str = "queued"
    expires: float = 0
    metadata: dict | None = None
    details: tuple | None = None
    output: Path | None = None
    extension: str | None = None
    percent: float | None = None
    speed: int | None = None
    eta: int | None = None
    error: dict | None = None
    task: asyncio.Task | None = None
    open_files: int = 0

    def status(self):
        return {
            "job_id": self.id, "stage": self.state, "percent": self.percent, "bytes_per_second": self.speed,
            "eta_seconds": self.eta, "metadata": self.metadata, "error": self.error,
        }

    def fail(self, error: MediaError):
        self.state = "failed"
        self.percent = self.speed = self.eta = None
        self.error = {"code": error.code, "message": error.message}
        shutil.rmtree(self.directory, ignore_errors=True)


@dataclass
class Jobs:
    config: object
    root: Path
    items: dict[str, Job] = field(default_factory=dict)
    rates: OrderedDict = field(default_factory=OrderedDict)
    daily: deque = field(default_factory=deque)

    def admit(self, ip: str, action: str):
        if not self.config.enabled:
            raise MediaError("DOWNLOADS_DISABLED", "Media processing is temporarily disabled.", 503)
        now = time.monotonic()
        window, limit = (600, 5) if action == "download" else (600, 15)
        key = (ip, action)
        if key not in self.rates:
            stale = [k for k, entries in self.rates.items() if not entries or now - entries[-1] >= 600]
            for old in stale:
                del self.rates[old]
            if len(self.rates) >= 4096:
                raise MediaError("RATE_LIMIT", "The service is busy. Try again later.", 429)
            self.rates[key] = deque()
        events = self.rates[key]
        while events and now - events[0] >= window:
            events.popleft()
        while self.daily and now - self.daily[0] >= 86400:
            self.daily.popleft()
        if len(events) >= limit or (action == "download" and len(self.daily) >= self.config.daily_limit):
            raise MediaError("RATE_LIMIT", "Request limit reached. Try again later.", 429)
        events.append(now)
        if action == "download":
            self.daily.append(now)

    def available(self):
        if sum(job.state in ACTIVE for job in self.items.values()) >= self.config.concurrency:
            raise MediaError("SERVER_BUSY", "All media workers are busy. Try again shortly.", 503)

    def create(self, title: str, platform: str):
        self.available()
        self.sweep()
        if len(self.items) >= self.config.max_jobs:
            raise MediaError("SERVER_BUSY", "Temporary storage is full. Try again after a job expires.", 503)
        job_id = secrets.token_urlsafe(18)
        job = Job(job_id, Path(tempfile.mkdtemp(prefix="job-", dir=self.root)), title, platform)
        self.refresh(job)
        self.items[job_id] = job
        return job

    def refresh(self, job):
        job.expires = time.monotonic() + self.config.ttl

    def sweep(self):
        now = time.monotonic()
        for key, job in list(self.items.items()):
            if job.expires <= now and job.state not in ACTIVE and not job.open_files and not (job.task and not job.task.done()):
                shutil.rmtree(job.directory, ignore_errors=True)
                del self.items[key]

    def sign(self, job_id: str, scope: str, seconds: int):
        expires = int(time.time()) + seconds
        digest = hmac.new(self.config.secret, f"{scope}:{job_id}:{expires}".encode(), hashlib.sha256)
        return f"{expires}.{digest.hexdigest()}"

    def authorize(self, job_id: str, token: str, scope: str):
        expires, _, signature = token.partition(".")
        if len(expires) <= 12 and expires.isascii() and expires.isdigit() and len(signature) == 64 and signature.isascii():
            digest = hmac.new(self.config.secret, f"{scope}:{job_id}:{expires}".encode(), hashlib.sha256)
            if int(expires) > time.time() and hmac.compare_digest(signature, digest.hexdigest()):
                self.sweep()
                if (job := self.items.get(job_id)) and (job.state in ACTIVE or job.expires > time.monotonic()):
                    return job
        raise MediaError("JOB_NOT_FOUND", "This job link is invalid or has expired.", 404)
