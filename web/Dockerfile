# syntax=docker/dockerfile:1

FROM nginxinc/nginx-unprivileged:1.30.6-alpine3.24-slim@sha256:5d8bb9437d74a600ec5dbf90c035451c724dc33eac8d3a71078f6f8612c345f6

# Security fixes the pinned base image doesn't include yet: nginx from nginx.org (signature checked
# with the key already in the image), musl, zlib and OpenSSL from Alpine. Drop them once the base image
# has them. Then remove the stock server block and welcome pages; ours replace them.
# The @nginx tag matters: Alpine ships its own nginx with the same version string and a different layout.
USER 0
RUN apk add --no-cache -X "@nginx https://nginx.org/packages/alpine/v3.24/main" \
      nginx@nginx=1.30.8-r1 musl=1.2.6-r3 musl-utils=1.2.6-r3 zlib=1.4-r0 \
      libssl3=3.5.10-r0 libcrypto3=3.5.10-r0 \
 && find /etc/nginx -name '*.apk-new' -delete \
 && rm /etc/nginx/conf.d/default.conf /usr/share/nginx/html/*
USER 101

COPY nginx/bagel.conf /etc/nginx/conf.d/
COPY site /usr/share/nginx/html
