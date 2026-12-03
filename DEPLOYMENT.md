# Deployment options

RepoChat is a backend (FastAPI, long-lived process, SSE streaming) + a static frontend (React/Vite
build) + a vector store (Qdrant, local-disk or server mode). This doc lists where each piece can run,
from free to paid/scalable, and the constraints that rule platforms in or out.

## Constraints that shape every option below

- **Backend needs a long-lived process, not classic serverless.** It holds local embedding +
  reranker models in memory and streams tokens over SSE. Lambda-style FaaS (AWS Lambda, Vercel/Netlify
  *functions*) will cold-start-kill or buffer the stream — don't deploy the backend there. The
  frontend is just static files, so Vercel/Netlify/Cloudflare Pages are fine for *it*.
- **~1–2GB RAM minimum** for the backend, to hold the sentence-transformers embedding model and the
  cross-encoder reranker in memory. This rules out the smallest free-tier instance sizes on several
  platforms (e.g. Fly.io's 256MB default, some free Render/Railway tiers before upgrading).
- **SSE streaming needs a non-buffering proxy.** Most modern PaaS (Render, Railway, Fly.io, Cloud
  Run) handle this fine out of the box. Older/naive reverse-proxy setups (some shared hosting, misconfigured
  nginx without `proxy_buffering off;`) will stall the stream until it's fully buffered — check this if
  answers appear "all at once" instead of streaming.
- **Outbound internet access is required**: cloning GitHub repos, downloading embedding/reranker
  models from Hugging Face on first run, and calling the LLM provider's API. Fully air-gapped/offline
  environments won't work without pre-baking models into the image and hosting your own LLM.
- **Qdrant needs a place to live.** Either run it as a sidecar/second service (as `docker-compose.yml`
  does), or point `QDRANT_URL` at a managed instance (Qdrant Cloud).

## Free-tier options

| Platform | What it hosts | Notes |
|---|---|---|
| **Render** (free Web Service) | backend | Free tier spins down when idle — first request after a cold start takes 30-60s+ while models load. Fine for a portfolio demo, not for "always responsive." |
| **Railway** (free usage credit) | backend + Qdrant | Credit-based, not indefinitely free, but no cold-start penalty while credit lasts. Can run `qdrant/qdrant` as a second service in the same project. |
| **Fly.io** (free allowance) | backend + Qdrant | Needs a `fly.toml`; bump the VM to at least 1GB RAM (`fly scale memory 1024`) — the default 256MB will OOM loading the models. |
| **Vercel / Netlify / Cloudflare Pages** | frontend only | Static build (`npm run build` → `dist/`), framework preset "Vite". None of these can run the backend (see serverless constraint above) — use one of these *for the frontend* alongside a backend host from this list. |
| **Hugging Face Spaces** (Docker Space) | entire stack | A Docker Space can run `docker-compose`-equivalent multi-container setups (or a single combined Dockerfile). Good fit since HF Spaces already expect to download HF models — this is the path with the least friction for the embedding/reranker downloads specifically. Free tier CPU Spaces are modest; fine for light demo traffic. |
| **Qdrant Cloud** (free tier) | vector store only | Managed alternative to local on-disk mode or a self-hosted container — swap `QDRANT_URL`/`QDRANT_MODE=server` and skip running Qdrant yourself anywhere. Useful paired with any backend host above that doesn't want to also run Qdrant. **Unlike the docker-compose Qdrant service, Qdrant Cloud requires `QDRANT_API_KEY`** (from the cluster's dashboard) — set it alongside `QDRANT_URL` on whichever platform hosts the backend. |
| **Oracle Cloud "Always Free" VM** | entire stack | Genuinely free indefinitely, and the Ampere ARM shapes offer up to 24GB RAM / 4 OCPUs — generously more than this app needs. Run `docker-compose.yml` as-is on the VM. Most setup effort of the free options (you're managing a real VM: Docker install, firewall rules, a reverse proxy/TLS cert), but no platform-specific limits once it's running. |

## Paid / scalable options

| Platform | What it hosts | Notes |
|---|---|---|
| **Plain VPS** (DigitalOcean, Linode, Hetzner — ~$5-12/mo) | entire stack | Closest to zero extra adaptation work: SSH in, install Docker, `docker-compose up -d --build`, point a domain + reverse proxy (Caddy/nginx) at it with TLS. Same deployment artifact as local dev. |
| **DigitalOcean App Platform** | backend + frontend (+ managed Qdrant via a VPS/droplet, or Qdrant Cloud) | PaaS layer over the VPS option — less server management, app-platform pricing instead of raw VPS pricing. |
| **AWS** | backend: ECS/Fargate (container, no server management) or a plain EC2 instance running docker-compose; frontend: S3 + CloudFront (static hosting + CDN); vector store: Qdrant on the same EC2/Fargate task, or Qdrant Cloud | Most control and most AWS-specific setup (task definitions, security groups, IAM, CloudFront invalidation on frontend redeploys). Reasonable choice if you're already in the AWS ecosystem or want it on a resume. |
| **GCP** | backend: Cloud Run (container, scales to zero *but* keep min-instances ≥1 if cold starts loading the models are unacceptable); frontend: Cloud Storage + Cloud CDN; vector store: a Compute Engine VM, or Qdrant Cloud | Cloud Run's scale-to-zero defeats the "long-lived process" preference unless you pin `--min-instances=1` — otherwise every cold request re-loads the embedding/reranker models. |
| **Azure** | backend: Container Apps; frontend: Static Web Apps; vector store: a VM, or Qdrant Cloud | Similar shape to Cloud Run — watch for the same scale-to-zero cold-start tradeoff on Container Apps' consumption plan; use a dedicated/minimum-replica plan if cold starts matter. |

## Recommended paths

- **Fastest free demo:** Hugging Face Spaces (whole stack in one place) or Render (backend) + Vercel
  (frontend) + Qdrant Cloud free tier. For this combo specifically: on Render, set `QDRANT_MODE=server`,
  `QDRANT_URL`, and `QDRANT_API_KEY` from the Qdrant Cloud cluster dashboard, plus `CORS_ORIGINS` to the
  Vercel deployment's URL; on Vercel, set `VITE_API_BASE_URL` to the Render service's URL before building.
- **Free and always-on:** Oracle Cloud Always Free VM running `docker-compose.yml` directly.
- **Paid and simplest:** a $6-12/mo VPS (DigitalOcean/Hetzner) running `docker-compose.yml` as-is —
  no code changes needed beyond setting real env vars and a domain/TLS in front of it.
- **Paid and "enterprise-looking" for a portfolio:** AWS (ECS/Fargate + S3/CloudFront) or GCP (Cloud
  Run with `min-instances=1` + Cloud Storage/CDN) if you want that specific platform experience on your
  résumé — otherwise the VPS path gets the same result with far less setup.

Across every option: set `CORS_ORIGINS` on the backend to the deployed frontend's exact origin, and
set the frontend's `VITE_API_BASE_URL` to the deployed backend's URL *before* running `npm run build`
(it's baked into the static bundle at build time, not read at runtime).
