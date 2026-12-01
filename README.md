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
| [`.github/workflows/`](.github/workflows/) | CI: lint, test, build and scan both images, and push them to ECR. See [CI](#ci). |
| [`loadtest/`](loadtest/) | The k6 load test, run as a Job inside the cluster, and the raw results of each run. |
| [`docs/load-test.md`](docs/load-test.md) | How the load test was run, what it measured, and how the requests, limits and autoscaling values follow from it. |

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

## CI

[`ci.yaml`](.github/workflows/ci.yaml) runs on every pull request to `main` and every push to `main`.

| Job | What it does |
|---|---|
| Lint and test | ruff and pytest for the API, htmlhint for the site |
| Image (web, api) | hadolint; a build with layer caching per image; `nginx -t` for the site; a smoke test with a read-only filesystem and no capabilities; a check that `/api/version` reports the commit; a Trivy scan that fails on fixable critical or high vulnerabilities |
| | On a push to `main` only: push the image to ECR as `sha-<first 7 characters of the commit>` |
| Deploy to dev | On a push to `main` only, after both images: write the new tag into `bagel/values-dev.yaml` in [bagel-argo-configs](https://github.com/Ziv-Vek/bagel-argo-configs). ArgoCD deploys it to dev within a minute. |

- **No stored AWS key:** the push assumes the `bagel-ci` role through GitHub OIDC (its ARN is the `AWS_ROLE_ARN` repository variable). Pull requests never get AWS access. The role is defined in [bagel-terraform](https://github.com/Ziv-Vek/bagel-terraform).
- **One build per commit:** ECR tags are immutable, so a re-run for the same commit keeps the image already there.
- **Pinned actions:** every action is pinned to a commit SHA, with its version in a comment, and the Trivy scanner to an explicit version. Tags can be moved: in March 2026 the trivy-action tags were force-pushed to credential-stealing code.

## Promotion

The images built for a commit move to staging and production by tagging that commit. Nothing is rebuilt. [`promote.yaml`](.github/workflows/promote.yaml) runs on the tag:

| Tag | Checks | Then |
|---|---|---|
| `stag_<anything>` | The commit is on `main`; both images exist in ECR | Writes the image tag into `values-staging.yaml`. ArgoCD deploys it. |
| `prod_<version>`, e.g. `prod_1.2.0` | The same, plus: the commit also has a `stag_*` tag, and staging's values in bagel-argo-configs hold this commit's image. (Staging is for the team only, so CI can't ask it directly; the release manager checks staging in ArgoCD before syncing production.) | Adds the release tag `v<version>` to both images in ECR, and writes the image tag into `values-production.yaml`. Production syncs by hand in ArgoCD. |

```sh
git tag stag_2026-12-01 <commit> && git push origin stag_2026-12-01
git tag prod_1.0.0 <commit> && git push origin prod_1.0.0
```

- **Writing to bagel-argo-configs:** the deploy jobs use an SSH deploy key with write access to that one repo (the `ARGO_CONFIGS_DEPLOY_KEY` secret). The shared script [`set-image-tag.sh`](.github/scripts/set-image-tag.sh) changes one line, commits as `github-actions[bot]`, and retries the push after a rebase. A re-run that finds the tag already set changes nothing.
- **One writer at a time:** the dev deploy and the promotions share a concurrency group.
- **Rollback:** `git revert` the image-tag commit in bagel-argo-configs (then sync production by hand), or promote an older commit with a new tag.

## How it runs

In the cloud, the load balancer sends every `/api/*` request to the API and everything else to the nginx site. That's why all API routes start with `/api`. The page asks the API for the menu and for the running version.

One API pod serves about 1000 requests a second and one nginx pod at least 4000; their sizes and autoscaling come from the [load test](docs/load-test.md).

## Related repositories

| Repo | Role |
|---|---|
| [bagel-terraform](https://github.com/Ziv-Vek/bagel-terraform) | The AWS and Cloudflare infrastructure, and the main README for the whole project (architecture, setup, decisions) |
| [bagel-helm-charts](https://github.com/Ziv-Vek/bagel-helm-charts) | The Helm chart that packages this app for Kubernetes |
| [bagel-argo-configs](https://github.com/Ziv-Vek/bagel-argo-configs) | What runs where: which version of this app each environment gets |

## Credits

The display font is [Shrikhand](https://github.com/google/fonts/tree/main/ofl/shrikhand) by Jonny Pinhorn, under the SIL Open Font License ([`web/site/fonts/OFL.txt`](web/site/fonts/OFL.txt)). It is served from the site itself, subset to Latin characters.
