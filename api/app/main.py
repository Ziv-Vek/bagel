"""Bagel Angle API.

Every route lives under /api, because the load balancer sends /api/* here and
everything else to the nginx site.
"""

import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI
from pydantic import BaseModel

from app.menu import MENU, Menu
from app.settings import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings)]


class Health(BaseModel):
    status: str


class VersionInfo(BaseModel):
    environment: str
    commit: str
    image_tag: str


class SecretInfo(BaseModel):
    loaded: bool
    sha256: str | None = None


router = APIRouter(prefix="/api")


@router.get("/healthz")
def healthz() -> Health:
    """Probes and the load balancer's health check. Checks nothing else, on purpose."""
    return Health(status="ok")


@router.get("/version")
def version(settings: SettingsDep) -> VersionInfo:
    """Which environment this is, and which commit and image it runs.

    Makes promotion visible: dev shows the new commit while production still
    shows the old one.
    """
    return VersionInfo(
        environment=settings.environment,
        commit=settings.commit,
        image_tag=settings.image_tag,
    )


@router.get("/menu")
def menu() -> Menu:
    """The menu and prices (sample data from menu.json)."""
    return MENU


@router.get("/secret")
def secret(settings: SettingsDep) -> SecretInfo:
    """Shows that the secret from Secrets Manager reached the pod, without revealing it.

    Returns only the first 8 characters of its SHA-256. The file is read on every
    request, so a rotated secret shows a new fingerprint without a restart.
    """
    try:
        value = settings.secret_file.read_bytes()
    except FileNotFoundError:
        return SecretInfo(loaded=False)
    return SecretInfo(loaded=True, sha256=hashlib.sha256(value).hexdigest()[:8])


app = FastAPI(
    title="Bagel Angle API",
    # Keep the docs under /api too, so they are reachable through the load balancer.
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
app.include_router(router)
