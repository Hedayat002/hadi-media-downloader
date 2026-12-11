# Third-party notices

Original application code is MIT licensed. Dependencies are installed from their registries. The source ZIP contains no Python wheels, npm packages, FFmpeg executables, or container base layers.

| Direct package or tool | Upstream license |
|---|---|
| FastAPI, Pydantic | MIT |
| HTTPX, Uvicorn | BSD-3-Clause |
| Pytest | MIT |
| Next.js, React, React DOM, Tailwind CSS, TypeScript type definitions | MIT |
| Lucide React | ISC |
| TypeScript, Playwright | Apache-2.0 |
| ESLint and its Next configuration | MIT |
| FFmpeg and FFprobe | Build-specific. The tested Debian build reports GPL-2.0-or-later. |

The frontend lock records licenses for npm packages, including dependency MIT, ISC, Apache-2.0, BSD and CC-BY terms where applicable. The Python dependency set includes certifi (MPL-2.0), typing-extensions (PSF-2.0), and MIT and BSD distributions. See the exact version's upstream license and notices for each installed dependency.

For container redistribution, preserve the base image and Debian notices, and meet the obligations of the exact FFmpeg build and linked libraries you ship. The Dockerfiles install FFmpeg from Debian and do not relicense it.
