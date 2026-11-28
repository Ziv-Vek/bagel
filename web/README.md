# Bagel Angle web

nginx serving the one-page site in [`site/`](site/). It serves only the site: the load balancer sends `/api/*` straight to the API.

| Path | What it returns |
|---|---|
| `/` | The site. HTML is revalidated on every visit; CSS, JavaScript, images and the font are cached for an hour. Every page carries a Content-Security-Policy that allows only same-origin resources. |
| `/healthz` | `ok`. Used by the probes and the load balancer. Never cached. |

The config is [`nginx/bagel.conf`](nginx/bagel.conf). The container runs with a read-only filesystem; nginx writes only to `/tmp` (its pid file and temporary buffers).
