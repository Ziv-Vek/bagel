# syntax=docker/dockerfile:1

FROM nginxinc/nginx-unprivileged:1.30.6-alpine3.24-slim@sha256:5d8bb9437d74a600ec5dbf90c035451c724dc33eac8d3a71078f6f8612c345f6

# Remove the stock server block and welcome pages; ours replace them.
USER root
RUN rm /etc/nginx/conf.d/default.conf /usr/share/nginx/html/*
USER 101

COPY nginx/bagel.conf /etc/nginx/conf.d/
COPY site /usr/share/nginx/html
