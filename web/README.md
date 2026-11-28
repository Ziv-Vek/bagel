# Bagel Angle web

nginx serving the one-page site in [`site/`](site/). It serves only the site: the load balancer sends `/api/*` straight to the API.

| Path | What it returns |
|---|---|
| `/` | The site. HTML is revalidated on every visit; CSS, JavaScript, images and the font are cached for an hour. Every page carries a Content-Security-Policy that allows only same-origin resources. |
| `/healthz` | `ok`. Used by the probes and the load balancer. No password, never cached. |

## Settings

| Setting | Default | Set by, in Kubernetes |
|---|---|---|
| `BASIC_AUTH` | `off` | ConfigMap (`on` or `off`) |
| `/etc/nginx/auth/htpasswd` | none | A Secret, mounted as a file. nginx reads it on every request, so a new password works without a restart. |

## Writable paths

The container runs with a read-only filesystem. nginx writes only to:

- `/tmp`: its pid file and temporary buffers.
- `/etc/nginx/conf.d`: the config rendered from [`nginx/bagel.conf.template`](nginx/bagel.conf.template) at startup.
