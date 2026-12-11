# Hadi Media Downloader

A no-account web app for authorized media downloads and conversions. Submit a supported YouTube, Instagram, or Facebook video link, or upload a video or audio file you can process.

![Desktop application](screenshots/desktop.png)

## Guides

- [Pehla download](docs/HOW_TO_USE.md)
- [Windows, Linux and macOS setup](docs/LOCAL_SETUP.md)
- [Architecture diagram](docs/ARCHITECTURE.md)
- [Improvements](docs/IMPROVEMENTS.md)

## Supported workflows

| Source | Behavior |
|---|---|
| YouTube video, Short, `youtu.be` | Recognizes the video and shows YouTube’s official owner download routes. |
| Instagram Reel, video post or recognized share link | Shows the platform’s download and account export routes. |
| Facebook video, Reel or recognized share link | Shows the platform’s download and account export routes. |
| Registered authorized HTTPS file | Fetches an exact operator-approved file, analyzes it and offers available formats. A social link can identify the file through the operator’s catalog. |
| Uploaded media | Analyzes the file and offers compatible video and audio formats. |

MP4 can retain the input size or use a smaller resolution. The app offers MP3, M4A, and original audio according to the actual source. The source may be compressed already. Conversion does not increase its fidelity. Use official exports for platform media, then upload the exported file if you want another format.

## Run locally

With Docker Compose, open [http://localhost:3000](http://localhost:3000) after running:

```sh
docker compose up --build
```

For manual setup, install Python 3.12, Node.js 24, FFmpeg and FFprobe. On Linux or macOS run `./scripts/setup.sh`, then run `./scripts/start-backend.sh` and `./scripts/start-frontend.sh` in two terminals. On Windows use the corresponding PowerShell scripts `scripts/setup.ps1`, `scripts/start-backend.ps1` and `scripts/start-frontend.ps1`. The worker exposes API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

Use the root `.env.example` as a variable reference. Docker Compose reads a root `.env`. For manual startup, export `MEDIA_*` variables in the worker terminal. For the UI, set `NEXT_PUBLIC_*` in the frontend terminal or in `frontend/.env.local`.

## Architecture

```mermaid
flowchart LR
  B["Browser"] --> V["Next.js frontend"]
  B --> A["FastAPI worker"]
  A --> F["FFmpeg + FFprobe"]
  A --> T["Temporary job files"]
  A --> S["Approved HTTPS source"]
```

The worker streams files independently of Vercel. Default limits are 200 MB, 20 minutes, two active jobs, five conversions per IP per 10 minutes, 100 conversions globally per rolling 24 hours, and 15-minute temporary-file expiry for inactive jobs. The Compose sample keeps up to four jobs to bound its memory-backed temporary storage.

### Register an authorized source

Populate `MEDIA_APPROVED_SOURCES` on the worker with a JSON object mapping exact URLs to a direct file endpoint that you are authorized to serve. Use the canonical URL for social links if you want their normalized variants to match.

```json
{
  "https://www.youtube.com/watch?v=XXXXXXXXXXX": "https://media.example.org/authorized-video.mp4"
}
```

This is an illustrative mapping. Use a stable HTTPS origin with a public certificate, direct file responses, and no redirects. Keep signed origin URLs private. The app does not scrape platforms, collect login credentials, or access private videos.

## Tests and deployment

- [HTTP API](docs/API.md)
- [Cloud deployment](docs/DEPLOYMENT.md)
- [Security and responsible usage](SECURITY.md)
- [Maintenance](docs/MAINTENANCE.md)
- [Test results](reports/04_test_results.md)
- [Performance measurements](reports/05_performance.md)
- [Mobile screenshot](screenshots/mobile.png)
- [Desktop media preview](screenshots/desktop-preview.png)

With the setup complete, run `python -m pytest -q` inside `backend/` using the project’s virtual environment. In `frontend/` run `npm run build`, `npm run typecheck`, and `npm run lint`. Playwright tests use the actual worker and web server on local ports 8000 and 3000. Install the test browser with `npx playwright install chromium`, then run `npm test` in `frontend/`.

The original code is [MIT licensed](LICENSE). See the [dependency notices](docs/THIRD_PARTY_NOTICES.md) and [contribution guide](CONTRIBUTING.md).
