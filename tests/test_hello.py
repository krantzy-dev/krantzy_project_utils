from krantzy_project_utils import hello


def test_hello_returns_greeting() -> None:
    assert hello() == "Hello from krantzy-project-utils!"
