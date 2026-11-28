"""Runtime settings, read once from environment variables.

In Kubernetes the chart sets them:
- APP_ENV: the environment name (dev, staging, production), from a ConfigMap.
- GIT_SHA: the commit the image was built from, baked into the image at build time.
- IMAGE_TAG: the image tag that is deployed, from the chart's values.
"""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    environment: str
    commit: str
    image_tag: str


@lru_cache
def get_settings() -> Settings:
    return Settings(
        environment=os.environ.get("APP_ENV", "unknown"),
        commit=os.environ.get("GIT_SHA", "unknown"),
        image_tag=os.environ.get("IMAGE_TAG", "unknown"),
    )
