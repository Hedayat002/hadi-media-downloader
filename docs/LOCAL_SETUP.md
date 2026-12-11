# Apne computer par chalayein

Repo ki root directory mein terminal kholo. Manual setup ke liye Python 3.12, Node.js 24, npm, FFmpeg aur FFprobe PATH mein available hone chahiye.

| Step | Windows PowerShell | Linux / macOS | Expected result |
|---|---|---|---|
| Dependencies install | `./scripts/setup.ps1` | `./scripts/setup.sh` | Python virtual environment aur frontend packages install honge |
| Worker start, terminal 1 | `./scripts/start-backend.ps1` | `./scripts/start-backend.sh` | Uvicorn port 8000 par listen karega |
| Website start, terminal 2 | `./scripts/start-frontend.ps1` | `./scripts/start-frontend.sh` | Next.js ready message aur port 3000 dikhega |

[Worker health](http://127.0.0.1:8000/api/v1/health) kholo. JSON mein `status` ki value `ok` honi chahiye. Phir [local app](http://127.0.0.1:3000) mein [pehla download](HOW_TO_USE.md) try karo. Dono processes band karne ke liye terminals mein Ctrl+C dabao.

## Docker Compose

Docker Engine aur Compose ke saath repository root mein `docker compose up --build` chalao. Worker healthy hone ke baad [local app](http://localhost:3000) kholo. Band karne ke liye `docker compose down` chalao. Local release audit mein Docker engine unavailable tha.

## Common issues

- FFmpeg command missing ho to FFmpeg aur FFprobe install karke terminal dobara kholo.
- Upload fail ho to worker health check karo. Browser ka origin worker ke `MEDIA_ORIGINS` mein hona chahiye.
- Manual setup mein worker settings terminal ke environment variables se aati hain. Compose ke liye root mein `.env.example` ki copy `.env` bana sakte ho. Public frontend build mein sirf public settings daalo.
