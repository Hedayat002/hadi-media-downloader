import json
import os
import secrets
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    max_bytes: int = 200_000_000
    max_seconds: int = 1200
    ttl: int = 900
    ticket_ttl: int = 600
    concurrency: int = 2
    max_jobs: int = 20
    daily_limit: int = 100
    process_timeout: int = 240
    receive_timeout: int = 90
    origins: tuple[str, ...] = ("http://localhost:3000", "http://127.0.0.1:3000")
    catalog: dict[str, str] = field(default_factory=dict)
    secret: bytes = field(default_factory=lambda: secrets.token_bytes(32))
    enabled: bool = True

    @classmethod
    def from_env(cls):
        def positive(key, default, ceiling):
            result = int(os.getenv(key, str(default)))
            if not 0 < result <= ceiling:
                raise ValueError(f"{key} must be between 1 and {ceiling}")
            return result

        secret = os.getenv("MEDIA_SIGNING_KEY")
        if secret and len(secret) < 32:
            raise ValueError("MEDIA_SIGNING_KEY requires at least 32 characters")
        catalog = json.loads(os.getenv("MEDIA_APPROVED_SOURCES") or "{}")
        if not isinstance(catalog, dict) or not all(isinstance(v, str) for v in catalog.values()):
            raise ValueError("MEDIA_APPROVED_SOURCES must map source URLs to authorized HTTPS file URLs")
        return cls(
            max_bytes=positive("MEDIA_MAX_BYTES", 200_000_000, 200_000_000),
            max_seconds=positive("MEDIA_MAX_SECONDS", 1200, 1200),
            concurrency=positive("MEDIA_CONCURRENCY", 2, 4),
            max_jobs=positive("MEDIA_MAX_JOBS", 20, 50),
            daily_limit=positive("MEDIA_DAILY_LIMIT", 100, 1000),
            origins=tuple(v.strip().rstrip("/") for v in os.getenv(
                "MEDIA_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
            ).split(",") if v.strip()),
            catalog=catalog,
            secret=secret.encode() if secret else secrets.token_bytes(32),
            enabled=os.getenv("MEDIA_DISABLED", "0") != "1",
        )
