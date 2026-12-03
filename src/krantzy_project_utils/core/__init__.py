"""Standard project setup: environments, project paths and settings."""

from krantzy_project_utils.core.settings import (
    FALLBACK_ENV_PREFIX,
    Environment,
    ProjectSettings,
    default_env_prefix,
)

__all__ = [
    "FALLBACK_ENV_PREFIX",
    "Environment",
    "ProjectSettings",
    "default_env_prefix",
]
