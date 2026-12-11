# 01 · Environment audit

Audited before dependencies were installed.

| Item | Observed |
|---|---|
| OS / architecture | Debian GNU/Linux 13 (trixie), Linux x86_64 |
| Hardware | 9 visible CPU cores, 9.7 GiB host RAM, about 19 GiB free on workspace volume at audit |
| Python tooling | Python 3.12.16, pip 26.2.2, uv 0.13.13 |
| Node tooling | Node.js 24.24.0, npm 11.21.3, pnpm launcher available |
| Source control | Git 2.56.1, GitHub CLI 2.46.0. GitHub CLI reports logged out. |
| Vercel | Vercel CLI absent initially. Used pinned CLI 69.0.0 for `whoami`, which reported logged out. |
| Media | FFmpeg and FFprobe 7.1.6 (Debian package). yt-dlp absent. |
| Docker | No Docker CLI, compatible CLI or Docker socket found. |
| Browser | System Chromium launcher could not find its executable. Playwright was available. Its browser CDN returned HTTP 403. Chromium 158.0.8127.0 from the npm-distributed headless package provided the testing fallback. |
| Service access | Public package lookups and pinned package installs worked. No GitHub or Vercel authentication was present. No worker hosting account was available. |

Reused Python, Node, Git, FFmpeg, FFprobe and the browser test tooling. Installed pinned project packages, pytest tooling and the Chromium fallback. yt-dlp was reviewed and omitted because this release uses official export routes and registered authorized media files.
