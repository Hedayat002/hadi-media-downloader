# Cloud deployment

The Vercel project uses the repository root. `vercel.json` builds the Next.js app as static files. The browser talks directly to a separate HTTPS Python worker so media does not travel through Vercel Functions.

## Worker

Use the `backend/` Docker context. Run one Uvicorn worker and one service replica, expose port 8000 behind HTTPS, and check `/api/v1/health`. Provision temporary space sized for roughly twice the per-job file limit times the maximum retained jobs, plus conversion overhead. The Docker Compose sample uses four retained jobs unless overridden.

Set `MEDIA_SIGNING_KEY` to a random secret and `MEDIA_ORIGINS` to the exact Vercel preview and production origins that should access the API. Configure infrastructure egress protections and keep secrets out of build logs. If enabling proxy headers for client-IP rate limits, trust only the ingress proxy's IP or network. Disable access query logging at the ingress. Configure its body-size and time limits to cover the desired uploads.

## GitHub and Vercel

Clone [the project repository](https://github.com/Hedayat002/hadi-media-downloader) and run the following from its root after configuring the worker.

```sh
npx vercel@69.0.0 whoami
npx vercel@69.0.0 link
```

Add `NEXT_PUBLIC_MEDIA_API_URL` pointing to the worker's HTTPS origin in both Preview and Production. Add `NEXT_PUBLIC_SOURCE_REPO` with the published repository URL. These variables are embedded at build time. Choose the applicable environment when the CLI asks for it.

```sh
npx vercel@69.0.0 env add NEXT_PUBLIC_MEDIA_API_URL
npx vercel@69.0.0 env add NEXT_PUBLIC_SOURCE_REPO
npx vercel@69.0.0 deploy
```

Confirm that the preview origin is in `MEDIA_ORIGINS`. Check the home page, all three official-link flows, permission validation, and an upload-to-download conversion of the synthetic test fixture. After HTTPS and API connectivity pass, deploy production and repeat the smoke test.

```sh
npx vercel@69.0.0 deploy --prod
gh release create v1.0.0 --title "Hadi Media Downloader 1.0.0" --notes-file CHANGELOG.md
```

Set preview and production access so invited testers can open the URL without a Vercel account, as allowed by your project settings. No purchasing or paid upgrade is needed for local use. See the feasibility report for hosting cost assumptions.
