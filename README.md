# Bagel Angle

A small website for an imaginary bagel shop, **Bagel Angle**, with a tiny API behind it.

I built it as part of a home assignment so I'd have something real to play with. The shop is made up, and the app is kept small on purpose. What I want to show is everything around it: how it's built, tested, packaged and deployed to EKS through ArgoCD, across dev, staging and production.

## What's inside

| Folder | What it is |
|---|---|
| [`api/`](api/) | The API (Python, FastAPI): `/api/healthz`, `/api/version` and `/api/menu`. The menu is sample data in [`api/app/menu.json`](api/app/menu.json). See [api/README.md](api/README.md). |
| [`local/`](local/) | Settings used only when running on a laptop. Nothing secret. |

## Prerequisites

| Tool | Why | Install |
|---|---|---|
| [Git](https://git-scm.com/) | To clone the repo | — |
| [uv](https://docs.astral.sh/uv/) | Runs the API on Python 3.13 with the exact package versions locked in `api/uv.lock`. | Windows: `winget install astral-sh.uv`<br>macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

## Run the API locally

```sh
cd api
uv run --env-file ../local/api.env uvicorn app.main:app --port 8080 --reload
```

The first run takes a few seconds while uv sets things up. Then open:

- <http://localhost:8080/api/menu>: the menu.
- <http://localhost:8080/api/version>: shows `local` for the environment, commit and image tag.
- <http://localhost:8080/api/docs>: interactive docs for every endpoint.

Stop it with `Ctrl+C`.

## Test and lint

```sh
cd api
uv run pytest
uv run ruff check
uv run ruff format --check
```

## How it runs

In the cloud, the load balancer sends every `/api/*` request to the API and everything else to the nginx site. That's why all API routes start with `/api`. The page asks the API for the menu and for the running version.

The full architecture diagram is in [bagel-terraform](https://github.com/Ziv-Vek/bagel-terraform).

## Related repositories

| Repo | Role |
|---|---|
| [bagel-terraform](https://github.com/Ziv-Vek/bagel-terraform) | The AWS and Cloudflare infrastructure, and the **main README** for the whole assignment |
| [bagel-helm-charts](https://github.com/Ziv-Vek/bagel-helm-charts) | The Helm chart that packages this app for Kubernetes |
| [bagel-argo-configs](https://github.com/Ziv-Vek/bagel-argo-configs) | What runs where: which version of this app each environment gets |
