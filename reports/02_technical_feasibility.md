# 02 · Technical feasibility

Host the static Next.js frontend on Vercel and run a separate single-replica FastAPI container with FFmpeg and a temporary filesystem. The browser performs direct HTTPS transfers to the worker. Data stores, background services and credentials remain local to that deployment, and download tickets are scoped to one temporary result.

Vercel's default function request/response payload limit is 4.5 MB. The vendor documents a larger 20 MiB beta with particular runtime and memory settings. Neither capacity covers the app's 200 MB transfers. Vercel documents 300-second Hobby fluid execution, Hobby 2 GB / 1 vCPU compute, and a 500 MB Python bundle limit on its functions limits page. The standard functions filesystem has a temporary writable scratch area (the platform documents up to 500 MB). Local job state and multi-file processing are therefore placed outside Vercel.

See the official [Functions limits](https://vercel.com/docs/functions/limitations), [runtime documentation](https://vercel.com/docs/functions/runtimes), [payload limit](https://vercel.com/docs/errors/function_payload_too_large), [memory configuration](https://vercel.com/docs/functions/configuring-functions/memory) and [Hobby plan](https://vercel.com/docs/plans/hobby). See the official docs for [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports), [Uvicorn deployment with FastAPI](https://fastapi.tiangolo.com/deployment/manually/), [FFmpeg protocols](https://ffmpeg.org/ffmpeg-protocols.html), and [Python version support](https://devguide.python.org/versions/).

## Costs and capacity

- **Local use.** No cloud hosting charge. Disk, CPU and network use are assumed to come from the local machine and its existing connection.
- **Vercel frontend.** A personal, non-commercial Hobby deployment is expected to cost $0 if eligible and within the account quota. The frontend serves HTML, CSS and JavaScript. Media traffic goes directly to the worker. Check the account dashboard for current limits before deployment.
- **Hosted worker.** Cost is undetermined until a host and plan are selected. Base compute needs include 1–2 vCPUs as a starting point plus memory, temporary storage, and ingress/egress capacity. As an example usage assumption, 100 results of 50 MB each are about 5 GB worker egress. Approved media may also consume outbound source bandwidth and inbound worker bandwidth.
- **Remote object storage.** Optional for a future distributed architecture. This release has no object storage or managed database bills.

No infrastructure, production hostname or current hosting bill was provisioned.
