# Bagel Angle

A small website for an imaginary bagel shop, **Bagel Angle**, with a tiny API behind it.

I built it as part of a home assignment so I'd have something real to play with. The shop is made up, and the app is kept small on purpose. What I want to show is everything around it: how it's built, tested, packaged and deployed to EKS through ArgoCD, across dev, staging and production.

## What's inside

| Folder | What it is |
|---|---|
| [`api/`](api/) | The API (Python, FastAPI): `/api/healthz`, `/api/version` and `/api/menu`, plus `/api/secret`, which exists only to have a secret to deliver from AWS Secrets Manager (the shop itself needs none). The menu is sample data in [`api/app/menu.json`](api/app/menu.json). See [api/README.md](api/README.md). |
| [`web/`](web/) | The one-page site ([`web/site/`](web/site/)): plain HTML, CSS and JavaScript, no build step. It loads the menu from `/api/menu` and shows the running version from `/api/version`. Served by nginx. See [web/README.md](web/README.md). |
| [`local/`](local/) | Settings used only when running locally: the API's environment file, and the nginx snippet that stands in for the load balancer's `/api` rule. Nothing secret. |
| [`compose.yaml`](compose.yaml) | Runs the site and the API together locally. |

## Prerequisites

| Tool | Why | Install |
|---|---|---|
| [Git](https://git-scm.com/) | To clone the repo | — |
| [uv](https://docs.astral.sh/uv/) | Runs the API on Python 3.13 with the exact package versions locked in `api/uv.lock`. | Windows: `winget install astral-sh.uv`<br>macOS / Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| [Docker](https://docs.docker.com/get-docker/) | Builds and runs the container images | — |

## Run the site and the API in containers

```sh
docker compose up --build
```

Then open <http://localhost:8080>. nginx serves the site and passes `/api/*` to the API container, the same split the load balancer makes in the cloud. Both containers run with a read-only filesystem and no Linux capabilities, as they will on Kubernetes. Stop with `Ctrl+C`.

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

## Run the API in a container

```sh
docker build -t bagel-api:local --build-arg GIT_SHA=$(git rev-parse --short HEAD) api
docker run --rm -p 8080:8080 --read-only --cap-drop ALL -e APP_ENV=local bagel-api:local
```

The same URLs work, and `/api/version` now shows the commit the image was built from. The flags run it the way Kubernetes will: a read-only filesystem and no Linux capabilities. The image itself runs as a non-root user (uid 10001), and its base images are pinned by digest.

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

## Credits

The display font is [Shrikhand](https://github.com/google/fonts/tree/main/ofl/shrikhand) by Jonny Pinhorn, under the SIL Open Font License ([`web/site/fonts/OFL.txt`](web/site/fonts/OFL.txt)). It is served from the site itself, subset to Latin characters.
