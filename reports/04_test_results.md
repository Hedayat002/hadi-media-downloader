# 04 · Test execution

| Check | Outcome | Evidence |
|---|---|---|
| Clean Python dependency install and suite | PASS | 43 passed under Python 3.12.16 with the lock file. Starlette raised one deprecation warning for its HTTPX test client. |
| Clean frontend install | PASS | `npm ci` installed the lock file in a fresh directory. npm reported that ESLint 9 is out of support. |
| Frontend production build, TypeScript, ESLint | PASS | All completed successfully. Static homepage, error page, and six information routes generated. |
| Desktop, mobile and browser media flow | PASS | 3 Playwright tests against the production static export and live Python service. The 390 px viewport fit without horizontal scrolling. Desktop and mobile screenshots are included. |
| Real synthetic processing | PASS | A two-second 854×480 H.264/AAC fixture was uploaded, analyzed and retrieved in 360p MP4, source-size MP4, MP3, M4A and original AAC stream. Tested files passed FFprobe duration and stream checks and FFmpeg decoding. |
| Browser download | PASS | Chromium saved a genuine 360p MP4. FFprobe identified the video stream after client download. Cancellation deleted temporary media in the worker tests. |
| Permissions and security behavior | PASS | Tests covered unsupported URLs, private and DNS mixed-address rejection, redirect denial, job-token scope, file cap, rate limits, blocked origins, kill switch, timeout, cancellation and expiry. |
| Official YouTube, Instagram and Facebook behavior | PASS | Verified recognized links and official fallbacks in Python and in Chromium. |
| Production and development dependency advisory scans | PASS | pip-audit reported zero known advisories in 16 locked Python runtime dependencies. npm audit reported zero advisories for the production-only and full frontend dependency trees. These checks exclude the OS and container images. |
| Repository secret scan | PASS | detect-secrets found no candidate secrets in the staged text. The npm lockfile was separately checked for registry URLs without credentials. |
| Docker runtime and build | BLOCKED | The workspace has no Docker CLI, daemon or compatible engine. YAML and configuration syntax were checked. |
| Live registered HTTPS file retrieval | UNVERIFIED | The registered-source flow was tested with a synthetic fixture and simulated upstream. An authorized live HTTPS file was not available. |
| GitHub, Vercel preview and production smoke test | BLOCKED | GitHub and Vercel CLI are signed out, and an externally reachable worker host has not been provisioned. |

No private media, third-party test files, or synthetic media binaries were included in the repository. The fixture can be regenerated using `scripts/test-media.py`.
