# krantzy-project-utils

Small, reusable helpers shared across my Python projects.

> **Status:** alpha (`0.x`). The API may change between minor versions.

## Installation

```bash
uv add krantzy-project-utils
```

or with pip:

```bash
pip install krantzy-project-utils
```

Requires Python 3.12 or newer.

## Usage

```python
from krantzy_project_utils import hello

print(hello())
```

## Development

```bash
uv sync                  # create the venv with dev dependencies
uv run pytest            # run tests
uv run ruff check .      # lint
uv run ruff format .     # format
uv run mypy              # type-check
```

### Commits and releases

Commits follow [Conventional Commits](https://www.conventionalcommits.org/)
(`<type>(<scope>): <description>`). Releases are fully automated with
[release-please](https://github.com/googleapis/release-please):

1. Every push to `main` opens or updates a **Release PR** that bumps the version in
   `pyproject.toml` and `uv.lock` and adds the new commits to `CHANGELOG.md`.
   - `fix:` → patch, `feat:` → minor, `feat!:` / `BREAKING CHANGE` → major
     (minor while the version is below 1.0).
2. Merging the Release PR tags the release and creates a GitHub Release.
3. The GitHub Release triggers the build and the upload to PyPI via Trusted Publishing.

Never edit the version or `CHANGELOG.md` by hand.

## License

[MIT](LICENSE)
