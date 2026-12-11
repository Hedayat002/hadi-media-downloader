import asyncio
import logging
import re
import shutil
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.requests import ClientDisconnect

from . import media
from .config import Settings
from .jobs import Jobs
from .sources import OFFICIAL, MediaError, fetch_file, identify, parse_url

LOG = logging.getLogger("media")
MIMES = {"mp4": "video/mp4", "mp3": "audio/mpeg", "m4a": "audio/mp4", "wav": "audio/wav",
         "ogg": "audio/ogg", "flac": "audio/flac", "aac": "audio/aac"}


class Analyze(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    authorized: bool


class Download(BaseModel):
    format_id: str = Field(min_length=1, max_length=32)


def clean(value):
    return "".join(c for c in str(value)[:180] if c.isprintable()).strip()


def error_response(error):
    return JSONResponse({"error": {"code": error.code, "message": error.message}}, status_code=error.status)


def file_stream(path, content_type, job, filename=None):
    stream = path.open("rb")
    size = path.stat().st_size
    job.open_files += 1
    headers = {"Content-Length": str(size)}
    if filename:
        headers["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(filename, safe='')}"
    async def chunks():
        try:
            while block := stream.read(262144):
                yield block
        finally:
            stream.close()
            job.open_files -= 1
            if job.state == "cancelled" and not job.open_files:
                shutil.rmtree(job.directory, ignore_errors=True)
    return StreamingResponse(chunks(), media_type=content_type, headers=headers)


def create_app(settings: Settings | None = None):
    config = settings or Settings.from_env()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("Install FFmpeg and FFprobe before starting the media service.")
    for source, asset in config.catalog.items():
        parse_url(source)
        parse_url(asset)

    @asynccontextmanager
    async def lifespan(app):
        async def expire(jobs):
            while True:
                await asyncio.sleep(5)
                jobs.sweep()

        with tempfile.TemporaryDirectory(prefix="hadi-media-") as directory:
            jobs = app.state.jobs = Jobs(config, Path(directory))
            cleanup = asyncio.create_task(expire(jobs))
            try:
                yield
            finally:
                tasks = [job.task for job in jobs.items.values() if job.task and not job.task.done()]
                for task in [cleanup, *tasks]:
                    task.cancel()
                await asyncio.gather(cleanup, *tasks, return_exceptions=True)

    app = FastAPI(title="Hadi Media Downloader", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware, allow_origins=list(config.origins), allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Media-Authorized", "X-Filename"],
    )

    @app.middleware("http")
    async def protect(request, call_next):
        origin = request.headers.get("origin")
        if origin and origin not in config.origins and request.method in {"POST", "DELETE"}:
            response = error_response(MediaError("ORIGIN_DENIED", "This website cannot use the media service.", 403))
        else:
            response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(MediaError)
    async def handle_error(request, error):
        return error_response(error)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request, error):
        return error_response(MediaError("INVALID_REQUEST", "Check the required fields and try again."))

    def client_ip(request):
        return request.client.host if request.client else "unknown"

    def access(request, job_id, token):
        return request.app.state.jobs.authorize(job_id, token.removeprefix("Bearer ") if token.startswith("Bearer ") else "", "job")

    def start_result(jobs, job):
        return {
            **job.status(),
            "eligible": True,
            "access_token": jobs.sign(job.id, "job", config.ttl + config.receive_timeout + config.process_timeout + 60),
        }

    async def inspect(job, jobs):
        job.state = "analyzing"
        job.percent = job.speed = job.eta = None
        source = job.directory / "source.media"
        details = await media.probe(source, config.max_seconds)
        info, duration, video, audio = details
        job.details = details
        tags = {key.lower(): val for key, val in info.get("tags", {}).items()}
        job.title = clean(tags.get("title") or job.title) or "Media"
        if video:
            try:
                await media.thumbnail(source, job.directory / "preview.jpg", video)
            except MediaError:
                (job.directory / "preview.jpg").unlink(missing_ok=True)
        job.metadata = {
            "title": job.title, "platform": job.platform, "duration": duration,
            "creator": clean(tags.get("artist") or tags.get("author") or tags.get("creator") or "") or None,
            "resolution": media.dimensions(video) if video else None,
            "source_bytes": source.stat().st_size, "has_thumbnail": (job.directory / "preview.jpg").is_file(),
            "formats": media.inspect_formats(info, video, audio),
        }
        jobs.refresh(job)
        job.state = "analyzed"

    async def do_work(job, jobs, operation):
        try:
            await operation()
        except asyncio.CancelledError:
            job.state = "cancelled"
            job.percent = job.speed = job.eta = None
            shutil.rmtree(job.directory, ignore_errors=True)
            raise
        except MediaError as error:
            job.fail(error)
            LOG.info("job %s ended with %s", job.id, error.code)
        except Exception as error:
            job.fail(MediaError("PROCESSING_FAILED", "Media processing failed. Try a supported file."))
            LOG.error("job %s failed (%s)", job.id, type(error).__name__)
        finally:
            jobs.refresh(job)

    async def bounded_json(request, model):
        buffer = bytearray()
        try:
            async with asyncio.timeout(10):
                async for block in request.stream():
                    if len(buffer) + len(block) > 8192:
                        raise MediaError("INVALID_REQUEST", "The JSON request exceeds the allowed size.", 413)
                    buffer.extend(block)
        except TimeoutError:
            raise MediaError("REQUEST_TIMEOUT", "The request took too long.", 408) from None
        try:
            return model.model_validate_json(buffer)
        except ValueError:
            raise MediaError("INVALID_REQUEST", "Check the required fields and try again.") from None

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok", "version": "1.0.0", "processing_enabled": config.enabled, "max_bytes": config.max_bytes}

    @app.get("/api/v1/platforms")
    async def platforms():
        return {"platforms": [
            {"name": name, "mode": "official_export_or_approved_file", "official_url": url, "guidance": guidance}
            for name, (url, guidance) in OFFICIAL.items()
        ], "upload": config.enabled, "max_bytes": config.max_bytes}

    @app.post("/api/v1/analyze", openapi_extra={
        "requestBody": {"required": True, "content": {"application/json": {"schema": Analyze.model_json_schema()}}}
    })
    async def analyze(request: Request):
        jobs = request.app.state.jobs
        jobs.admit(client_ip(request), "analyze")
        payload = await bounded_json(request, Analyze)
        if not payload.authorized:
            raise MediaError("PERMISSION_REQUIRED", "Confirm you have permission to download this media.")
        url = payload.url.strip()
        parse_url(url)
        try:
            platform, canonical = identify(url)
        except MediaError:
            if url not in config.catalog:
                raise
            platform, canonical = "Approved media", url
        asset = config.catalog.get(canonical) or config.catalog.get(url)
        if not asset:
            official, guidance = OFFICIAL[platform]
            return {"eligible": False, "platform": platform, "source_url": canonical,
                    "official_url": official, "guidance": guidance}
        job = jobs.create(platform + " video", platform)

        async def receive():
            job.state = "downloading"
            start = time.monotonic()

            def progress(count, total):
                job.percent = min(99, count * 100 / total) if total else None
                elapsed = time.monotonic() - start
                job.speed = int(count / elapsed) if elapsed >= 0.2 else None
                job.eta = max(0, int((total - count) / job.speed)) if total and job.speed else None

            await fetch_file(asset, job.directory / "source.media", config.max_bytes, config.receive_timeout, progress)
            await inspect(job, jobs)

        job.task = asyncio.create_task(do_work(job, jobs, receive))
        return JSONResponse(start_result(jobs, job), status_code=202)

    @app.post("/api/v1/uploads", status_code=201, openapi_extra={
        "requestBody": {"required": True, "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}}
    })
    async def upload(request: Request, x_media_authorized: str = Header(""), x_filename: str = Header("")):
        from urllib.parse import unquote

        jobs = request.app.state.jobs
        jobs.admit(client_ip(request), "analyze")
        if x_media_authorized != "true":
            raise MediaError("PERMISSION_REQUIRED", "Confirm you have permission to process this file.")
        length = request.headers.get("content-length", "")
        if length and (not length.isascii() or not length.isdigit() or len(length) > 12 or int(length) > config.max_bytes):
            raise MediaError("FILE_TOO_LARGE", "This file exceeds the upload size limit.", 413)
        name = clean(re.split(r"[/\\]", unquote(x_filename))[-1]).rsplit(".", 1)[0]
        job = jobs.create(name or "My media", "Local file")
        job.state = "analyzing"
        count = 0
        try:
            async with asyncio.timeout(config.receive_timeout):
                with (job.directory / "source.media").open("xb") as target:
                    async for block in request.stream():
                        count += len(block)
                        if count > config.max_bytes:
                            raise MediaError("FILE_TOO_LARGE", "This file exceeds the upload size limit.", 413)
                        target.write(block)
            await inspect(job, jobs)
        except BaseException as error:
            shutil.rmtree(job.directory, ignore_errors=True)
            jobs.items.pop(job.id, None)
            if isinstance(error, TimeoutError):
                raise MediaError("UPLOAD_TIMEOUT", "The upload took too long.", 408) from None
            if isinstance(error, ClientDisconnect):
                raise MediaError("UPLOAD_CANCELLED", "The upload was cancelled.", 400) from None
            raise
        return start_result(jobs, job)

    @app.post("/api/v1/download", status_code=202, openapi_extra={
        "requestBody": {"required": True, "content": {"application/json": {"schema": {
            "type": "object", "required": ["job_id", "format_id"],
            "properties": {"job_id": {"type": "string"}, "format_id": {"type": "string"}},
        }}}}
    })
    async def download(request: Request, authorization: str = Header("")):
        class StartDownload(Download):
            job_id: str = Field(min_length=1, max_length=100)

        jobs = request.app.state.jobs
        payload = await bounded_json(request, StartDownload)
        job = access(request, payload.job_id, authorization)
        if job.state not in {"analyzed", "ready"}:
            raise MediaError("JOB_NOT_READY", "This job is not available for processing.", 409)
        if payload.format_id not in {option["id"] for option in job.metadata["formats"]}:
            raise MediaError("INVALID_FORMAT", "Choose a format available for this media.")
        if job.open_files and job.state == "ready":
            raise MediaError("JOB_BUSY", "Wait for the current file transfer to finish.", 409)
        jobs.available()
        jobs.admit(client_ip(request), "download")
        previous = job.output
        job.output = None
        if previous and previous.name.startswith("result."):
            previous.unlink(missing_ok=True)
        job.state, job.percent = "queued", None

        async def convert():
            job.state = "processing"
            job.output, job.extension = await media.convert(
                job.directory / "source.media", payload.format_id, job.details, config,
                lambda percent: setattr(job, "percent", round(percent, 1)),
            )
            job.state, job.percent = "ready", 100

        job.task = asyncio.create_task(do_work(job, jobs, convert))
        return job.status()

    @app.get("/api/v1/jobs/{job_id}")
    async def status(request: Request, job_id: str, authorization: str = Header("")):
        job = access(request, job_id, authorization)
        jobs = request.app.state.jobs
        result = job.status()
        if job.state == "ready":
            result["download_ticket"] = jobs.sign(job.id, "download", config.ticket_ttl)
        return result

    @app.get("/api/v1/jobs/{job_id}/thumbnail")
    async def thumbnail(request: Request, job_id: str, authorization: str = Header("")):
        job = access(request, job_id, authorization)
        path = job.directory / "preview.jpg"
        if not path.is_file():
            raise MediaError("NO_THUMBNAIL", "No thumbnail is available.", 404)
        return file_stream(path, "image/jpeg", job)

    @app.get("/api/v1/jobs/{job_id}/download")
    async def file(request: Request, job_id: str, ticket: str = Query("", max_length=90), authorization: str = Header("")):
        jobs = request.app.state.jobs
        job = jobs.authorize(job_id, ticket, "download") if ticket else access(request, job_id, authorization)
        if job.state != "ready" or not job.output:
            raise MediaError("JOB_NOT_READY", "The file is not ready to download.", 409)
        title = re.sub(r'[<>:"/\\|?*]', "_", job.title).strip(". ") or "media"
        return file_stream(job.output, MIMES[job.extension], job, f"{title}.{job.extension}")

    @app.delete("/api/v1/jobs/{job_id}")
    async def cancel(request: Request, job_id: str, authorization: str = Header("")):
        jobs = request.app.state.jobs
        job = access(request, job_id, authorization)
        if job.task and not job.task.done():
            job.task.cancel()
            await asyncio.gather(job.task, return_exceptions=True)
        job.output = job.metadata = None
        job.state, job.percent = "cancelled", None
        jobs.refresh(job)
        if not job.open_files:
            shutil.rmtree(job.directory, ignore_errors=True)
        return job.status()

    return app


app = create_app()
