"""Standard environments and the base settings class every project inherits from."""

from collections.abc import Set as AbstractSet
from enum import StrEnum
from typing import Any, ClassVar

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

FALLBACK_ENV_PREFIX = "APP_"
"""Prefix for settings classes defined in a script run as `__main__`."""


class Environment(StrEnum):
    """An environment a project can run in."""

    LOCAL = "local"
    TEST = "test"
    DEV = "dev"
    PROD = "prod"


def default_env_prefix(module: str) -> str:
    """Return the env prefix for a settings class defined in `module`.

    The prefix is the top-level package name in upper case plus an underscore,
    so `myapp.config` gives `MYAPP_`.
    """
    package = module.partition(".")[0]
    if package == "__main__":
        return FALLBACK_ENV_PREFIX
    return f"{package.upper()}_"


class ProjectSettings(BaseSettings):
    """Base class for a project's settings.

    Subclass it and add the project's own fields::

        # myapp/config.py
        class Settings(ProjectSettings):
            api_url: str  # read from MYAPP_API_URL

    Every field is read from an environment variable named after the project's
    top-level package: `<PACKAGE>_<FIELD>`. The active environment therefore comes
    from `<PACKAGE>_ENV`, matched case-insensitively, and an unset or empty value
    selects `Environment.LOCAL`.

    Set `env_prefix` in the subclass's `model_config` to use another prefix.

    To support only some environments, set `allowed_environments`::

        class Settings(ProjectSettings):
            allowed_environments = frozenset({Environment.LOCAL, Environment.PROD})

    Any other environment then fails validation, including the `LOCAL` default
    when `LOCAL` is not allowed.
    """

    model_config = SettingsConfigDict(extra="ignore")

    allowed_environments: ClassVar[AbstractSet[Environment]] = frozenset(Environment)
    """Environments this project supports. All of them by default."""

    env: Environment = Field(default=Environment.LOCAL, validate_default=True)

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        super().__pydantic_init_subclass__(**kwargs)
        if not cls.model_config.get("env_prefix"):
            cls.model_config = {
                **cls.model_config,
                "env_prefix": default_env_prefix(cls.__module__),
            }
        if not cls.allowed_environments:
            msg = f"{cls.__name__}.allowed_environments must not be empty"
            raise TypeError(msg)
        unknown = [e for e in cls.allowed_environments if e not in Environment]
        if unknown:
            msg = (
                f"{cls.__name__}.allowed_environments holds values that are not "
                f"an Environment: {unknown!r}"
            )
            raise TypeError(msg)

    @field_validator("env", mode="before")
    @classmethod
    def _normalize_env(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().lower() or Environment.LOCAL
        return value

    @field_validator("env")
    @classmethod
    def _check_env_allowed(cls, value: Environment) -> Environment:
        if value not in cls.allowed_environments:
            allowed = ", ".join(
                e.value for e in Environment if e in cls.allowed_environments
            )
            msg = f"environment {value.value!r} is not supported, allowed: {allowed}"
            raise ValueError(msg)
        return value
