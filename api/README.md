# Bagel Angle API

A small FastAPI service. Every route is under `/api`, because the load balancer sends `/api/*` here and everything else to the nginx site.

| Endpoint | What it returns |
|---|---|
| `GET /api/healthz` | `{"status": "ok"}`. Used by the probes and the load balancer. Checks nothing else on purpose. |
| `GET /api/version` | The environment, git commit and image tag. |
| `GET /api/menu` | The menu: sample data from [`app/menu.json`](app/menu.json), loaded once at startup. |
| `GET /api/secret` | Whether the demo secret is mounted, and the first 8 characters of its SHA-256. Never the value. |
| `GET /api/docs` | Interactive API docs. |

## The demo secret

The shop itself needs no secrets. `/api/secret` exists only for this assignment, so there is one real secret to deliver: it's stored in AWS Secrets Manager, External Secrets Operator syncs it into a Kubernetes Secret, and the pod mounts it as a file. The endpoint proves it arrived without revealing it, and a rotated secret shows a new fingerprint without a restart.

## Settings

All come from environment variables:

| Variable | Default | Set by, in Kubernetes |
|---|---|---|
| `APP_ENV` | `unknown` | ConfigMap |
| `GIT_SHA` | `unknown` | the image, at build time |
| `IMAGE_TAG` | `unknown` | the chart's values |
| `SECRET_FILE` | `/etc/bagel/secret/demo-secret` | the path where the chart mounts the Secret that ESO syncs from Secrets Manager |

## Run, test and lint

See the [main README](../README.md#prerequisites): prerequisites, how to run the API locally, and the test and lint commands.
