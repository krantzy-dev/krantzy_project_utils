# krantzy-project-utils

Small, reusable helpers shared across krantzy's Python projects, published to PyPI as
`krantzy-project-utils` (import name `krantzy_project_utils`).

- Repo: https://github.com/krantzy-dev/krantzy_project_utils
- PyPI: https://pypi.org/project/krantzy-project-utils/

## Layout

- `src/krantzy_project_utils/`: the package (src layout, built with `uv_build`). Ships
  `py.typed`, so every public function needs complete type hints.
- `tests/`: pytest tests, one `test_<module>.py` per module.
- Python `>=3.12`. CI tests 3.12, 3.13 and 3.14, so don't use syntax or stdlib APIs
  newer than 3.12.
- No runtime dependencies so far. Adding one is a deliberate decision: ask first.

## Commands

```bash
uv sync                    # venv with dev dependencies
uv run pytest              # tests
uv run ruff check .        # lint (add --fix to autofix)
uv run ruff format .       # format
uv run mypy                # strict type-check of src/ and tests/
uv build                   # sdist + wheel into dist/
```

Before every commit, all of these must pass: `ruff check`, `ruff format --check`, `mypy`
and `pytest`. CI runs the same checks on every PR and on pushes to main.

Use `uv add` / `uv add --dev` for dependencies and commit `uv.lock`. CI runs
`uv sync --locked`, so a stale lockfile fails the build.

## Git workflow

- Conventional commits, subject line only (`<type>(<scope>): <description>`), no body.
- Keep commits small enough to describe in one or two short sentences.
- Never commit directly to main. Work on a branch, open a PR and merge it with
  **rebase**. No merge commits and no squash merges.
- Every commit that reaches main must pass the checks above. Squash partial work on the
  branch before merging.

## Releases (automated, never by hand)

release-please (`.github/workflows/release.yml`) derives versions and `CHANGELOG.md` from
commit types. **Never edit `version` in `pyproject.toml`, `.release-please-manifest.json`
or `CHANGELOG.md` by hand.**

Pick the commit type for its release effect, not only its meaning:

| Type | Release effect | Changelog section |
|---|---|---|
| `feat` | minor bump (while < 1.0) | Features |
| `fix` | patch bump | Bug Fixes |
| `perf`, `revert`, `deps` | patch bump | shown |
| `build`, `docs` | patch bump (visible in changelog) | Build System / Documentation |
| `feat!` / `BREAKING CHANGE` | minor while < 1.0, then major | shown |
| `chore`, `ci`, `test`, `refactor`, `style` | no release | hidden |

Changes that don't affect package users (tooling, CI, these instructions) use a hidden
type such as `chore:` or `ci:`, so they don't trigger a release.

Flow:
1. A push to main makes release-please open or update a Release PR
   (`chore(main): release X.Y.Z`). A follow-up job re-runs `uv lock` on that branch,
   because `uv.lock` also records the package version.
2. Merging the Release PR creates the `vX.Y.Z` tag and the GitHub Release. The workflow
   then dispatches itself on the tag.
3. The tag run checks that a published GitHub Release exists and that the tag matches the
   version, then tests, builds and uploads to PyPI via Trusted Publishing. The `pypi`
   environment only allows `v*` tags.

Pitfalls:
- release-please only rewrites an open Release PR when its release notes change. A hidden
  `chore:` commit doesn't refresh the PR's files. To regenerate it, close the PR, remove
  the `autorelease: pending` label, delete its branch and re-run the Release workflow.
- PRs and releases created with `GITHUB_TOKEN` don't trigger other workflows, so CI does
  not run on Release PRs.
- A version number can never be re-uploaded to PyPI.
