# Maintenance

1. Review CI and deployment logs after dependency updates. Audit the pinned Python and npm packages. Regenerate both Python locks using `uv pip compile` with Python 3.12 and use `npm ci` to verify frontend reproducibility.
2. Rebuild containers regularly for FFmpeg and system packages. Run the synthetic file tests and inspect a preview deployment before promoting updates.
3. Review approved sources periodically and remove stale file mappings, especially after a rights or visibility change. Check official download links when providers change their export flows.
4. Monitor worker disk, memory, ingress, egress, rates and failures. Keep only aggregate service metrics. Stop processing via `MEDIA_DISABLED=1` if incoming usage becomes disruptive.
5. Avoid retaining the temporary directory across deployments. Restarting the worker invalidates in-memory jobs. To rotate the signing key, restart the worker with a new random key.
6. Increase quotas only after measuring longer media and concurrent requests. For multiple replicas, first implement a shared queue, distributed limits and temporary object storage.
