# Security

Send suspected vulnerabilities privately to the deployment owner or through GitHub's private vulnerability reporting when it is enabled. Include the version, the impact, and enough information to verify the issue. Keep credentials and user media out of public reports.

The worker runs a single replica with bounded concurrency, in-memory IP and global rate limits, request/file size caps, and disposable per-job directories. The browser gets scope-specific HMAC tickets and an unpredictable job ID. Tokens, URLs, and submitted files are excluded from application logs. Configure the reverse proxy to avoid logging URL query strings and headers. Keep HTTPS mandatory in public deployments. Rate-limiting client IPs are in-memory, and trustworthy proxy IP forwarding requires explicit configuration.

Outbound requests use only administrator-registered HTTPS destinations. DNS checks reject restricted addresses before connecting to a pinned IP with TLS verification for the original hostname. Redirects are rejected. Upload-derived filenames are used for display and sanitized attachment names. FFmpeg subprocesses receive fixed paths and typed encodings through argument arrays. Limit codecs and containers, run the process with minimal privileges, and update FFmpeg and system libraries regularly.

Use the container resource limits as a starting point. Apply infrastructure firewall rules to block private, link-local and metadata egress, and keep the worker off privileged networks. Files and job tokens expire. Active jobs can be cancelled and any running FFmpeg process is stopped. Keep one Uvicorn worker and one replica while job state and temporary files are local. Set `MEDIA_DISABLED=1` and restart the worker to stop new jobs.
