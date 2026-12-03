import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from krantzy_project_utils.core import (
    FALLBACK_ENV_PREFIX,
    Environment,
    ProjectSettings,
    default_env_prefix,
)


class AppSettings(ProjectSettings):
    __module__ = "myapp.config"

    name: str = "default"


class ChildSettings(AppSettings):
    __module__ = "otherpkg.settings"


class CustomPrefixSettings(ProjectSettings):
    model_config = SettingsConfigDict(env_prefix="CUSTOM_")


ENV_VARS = ("MYAPP_ENV", "MYAPP_NAME", "OTHERPKG_ENV", "CUSTOM_ENV")


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ENV_VARS:
        monkeypatch.delenv(var, raising=False)


def test_environment_values() -> None:
    assert [env.value for env in Environment] == ["local", "test", "dev", "prod"]


@pytest.mark.parametrize(
    ("module", "expected"),
    [
        ("myapp", "MYAPP_"),
        ("myapp.config.settings", "MYAPP_"),
        ("my_app.config", "MY_APP_"),
        ("__main__", FALLBACK_ENV_PREFIX),
    ],
)
def test_default_env_prefix(module: str, expected: str) -> None:
    assert default_env_prefix(module) == expected


def test_subclass_gets_prefix_from_its_package() -> None:
    assert AppSettings.model_config["env_prefix"] == "MYAPP_"


def test_subclass_of_subclass_keeps_inherited_prefix() -> None:
    assert ChildSettings.model_config["env_prefix"] == "MYAPP_"


def test_explicit_prefix_is_kept() -> None:
    assert CustomPrefixSettings.model_config["env_prefix"] == "CUSTOM_"


def test_unset_variable_selects_local() -> None:
    assert AppSettings().env is Environment.LOCAL


@pytest.mark.parametrize("raw", ["", "   "])
def test_empty_variable_selects_local(
    monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    monkeypatch.setenv("MYAPP_ENV", raw)
    assert AppSettings().env is Environment.LOCAL


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("local", Environment.LOCAL),
        ("test", Environment.TEST),
        ("dev", Environment.DEV),
        ("prod", Environment.PROD),
        ("PROD", Environment.PROD),
        ("  Dev\n", Environment.DEV),
    ],
)
def test_package_variable_selects_environment(
    monkeypatch: pytest.MonkeyPatch, raw: str, expected: Environment
) -> None:
    monkeypatch.setenv("MYAPP_ENV", raw)
    assert AppSettings().env is expected


def test_other_fields_use_the_same_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYAPP_NAME", "custom")
    assert AppSettings().name == "custom"


def test_explicit_prefix_selects_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CUSTOM_ENV", "dev")
    monkeypatch.setenv("MYAPP_ENV", "prod")
    assert CustomPrefixSettings().env is Environment.DEV


def test_unknown_value_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYAPP_ENV", "production")
    with pytest.raises(ValidationError, match=r"'local', 'test', 'dev' or 'prod'"):
        AppSettings()


def test_env_can_be_passed_directly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYAPP_ENV", "prod")
    assert AppSettings(env=Environment.TEST).env is Environment.TEST


class NoTestSettings(ProjectSettings):
    __module__ = "myapp.config"

    allowed_environments = frozenset(
        {Environment.LOCAL, Environment.DEV, Environment.PROD}
    )


class ProdOnlySettings(ProjectSettings):
    __module__ = "myapp.config"

    allowed_environments = frozenset({Environment.PROD})


def test_all_environments_allowed_by_default() -> None:
    assert ProjectSettings.allowed_environments == set(Environment)


@pytest.mark.parametrize("raw", ["local", "dev", "prod"])
def test_allowed_environment_is_accepted(
    monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    monkeypatch.setenv("MYAPP_ENV", raw)
    assert NoTestSettings().env == raw


def test_disallowed_environment_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYAPP_ENV", "test")
    with pytest.raises(
        ValidationError,
        match=r"environment 'test' is not supported, allowed: local, dev, prod",
    ):
        NoTestSettings()


def test_disallowed_environment_passed_directly_raises() -> None:
    with pytest.raises(ValidationError, match="not supported"):
        NoTestSettings(env=Environment.TEST)


def test_default_local_raises_when_local_is_not_allowed() -> None:
    with pytest.raises(ValidationError, match=r"'local' is not supported"):
        ProdOnlySettings()


def test_prod_only_accepts_prod(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MYAPP_ENV", "prod")
    assert ProdOnlySettings().env is Environment.PROD


def test_empty_allowed_environments_is_rejected() -> None:
    with pytest.raises(TypeError, match="must not be empty"):

        class _Empty(ProjectSettings):
            allowed_environments = frozenset()


def test_unknown_allowed_environment_is_rejected() -> None:
    with pytest.raises(TypeError, match="not an Environment"):

        class _Unknown(ProjectSettings):
            allowed_environments = frozenset({"staging"})  # type: ignore[arg-type]
