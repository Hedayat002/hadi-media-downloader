# HTTP API

The worker serves interactive OpenAPI documentation at `/docs` and its schema at `/openapi.json`. Errors are returned as `{"error":{"code":"…","message":"…"}}`.

| Method | Endpoint | Input and result |
|---|---|---|
| GET | `/api/v1/health` | Returns version, processing status and maximum file size. |
| GET | `/api/v1/platforms` | Returns official options for each recognized platform. |
| POST | `/api/v1/analyze` | Send `{"url":"https://…","authorized":true}`. Returns a job for a registered source, or platform guidance with `eligible:false`. |
| POST | `/api/v1/uploads` | Raw binary body, `Content-Type: application/octet-stream`, `X-Media-Authorized: true`, and optional URL-encoded `X-Filename`. Returns analysis and job credentials. |
| POST | `/api/v1/download` | Send `{"job_id":"…","format_id":"…"}` with the job's bearer token. Starts media conversion. |
| GET | `/api/v1/jobs/{job_id}` | Bearer token required. Returns actual stage, available metadata and progress, and a download ticket when ready. |
| GET | `/api/v1/jobs/{job_id}/thumbnail` | Bearer token required. Returns a generated JPEG when available. |
| GET | `/api/v1/jobs/{job_id}/download` | Job bearer token or `?ticket=…`. Streams the result as an attachment. |
| DELETE | `/api/v1/jobs/{job_id}` | Bearer token required. Cancels pending processing and removes the job's media. |

Keep bearer tokens out of URLs. The attachment ticket is scoped to one job and expires in 10 minutes or when the job expires, whichever comes first. An inline upload returns its analysis after uploading and probing complete. The browser displays the actual upload progress. Approved HTTPS files show download progress when the source provides a length. Uploading to remote object storage is unnecessary in the single-worker architecture.

Possible job stages are queued, downloading, analyzing, analyzed, processing, ready, failed, and cancelled.
