# syntax=docker/dockerfile:1

FROM nginxinc/nginx-unprivileged:1.30.6-alpine3.24-slim@sha256:5d8bb9437d74a600ec5dbf90c035451c724dc33eac8d3a71078f6f8612c345f6

# Remove the stock server block and welcome pages; our template replaces them.
USER root
RUN rm /etc/nginx/conf.d/default.conf /usr/share/nginx/html/*
USER 101

COPY nginx/bagel.conf.template /etc/nginx/templates/
COPY site /usr/share/nginx/html

# Basic auth is off by default, so the image also runs without a password file.
# The filter limits template rendering to our variables, so nginx's own $variables stay untouched.
ENV BASIC_AUTH=off \
    NGINX_ENVSUBST_FILTER=^BASIC_AUTH
