# Bagel Angle API

A small FastAPI service. Every route is under `/api`, because the load balancer sends `/api/*` here and everything else to the nginx site.

| Endpoint | What it returns |
|---|---|
| `GET /api/healthz` | `{"status": "ok"}`. Used by the probes and the load balancer. Checks nothing else on purpose. |
| `GET /api/version` | The environment, git commit and image tag. |
| `GET /api/menu` | The menu: sample data from [`app/menu.json`](app/menu.json), loaded once at startup. |
| `GET /api/docs` | Interactive API docs. |

## Settings

All come from environment variables:

| Variable | Default | Set by, in Kubernetes |
|---|---|---|
| `APP_ENV` | `unknown` | ConfigMap |
| `GIT_SHA` | `unknown` | the image, at build time |
| `IMAGE_TAG` | `unknown` | the chart's values |

## Run, test and lint

See the [main README](../README.md#prerequisites): prerequisites, how to run the API locally, and the test and lint commands.
