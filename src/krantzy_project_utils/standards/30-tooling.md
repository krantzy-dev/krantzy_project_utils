# 30 Tooling: Project setup and workflow

Applies to every project. Most of this guide points to config files; the configs are the
source of truth (META-009).

## Layout and environment

### TOOL-001 · MUST · Projects use the src layout and `uv` for everything: environments, dependencies, running, building.
Why: one tool, one lockfile, reproducible environments.

    my-project/
    ├── src/<package>/          # code (20-architecture)
    ├── tests/                  # mirrors src/ (ARCH-007)
    ├── docs/adr/               # deviations (META-010)
    ├── .claude/standards/      # synced guides and reference configs (META-012)
    ├── pyproject.toml  uv.lock  .python-version  .pre-commit-config.yaml
    ├── CLAUDE.md  README.md  CHANGELOG.md

### TOOL-002 · MUST · Daily commands are the same in every project.
Why: humans and agents never have to guess how to run things.

    uv sync                          # env with dev dependencies
    uv run pytest                    # all tests
    uv run pytest -m "not integration"
    uv run ruff check . && uv run ruff format .
    uv run mypy
    uv run lint-imports              # import-linter contracts (ARCH-009)

## Python versions

### TOOL-003 · MUST · Libraries support a version range; apps pin exactly one version.
Why: libraries must be usable by other projects, apps gain nothing from a test matrix.
- **Library:** `requires-python` minimum follows [SPEC 0](https://scientific-python.org/specs/spec-0000/)
  (drop a version 3 years after its release). CI tests every supported version, including
  each new stable release as soon as it is out.
- **App:** `.python-version` holds the latest stable version all dependencies support. Bump yearly.

## Dependencies

### TOOL-004 · MUST · Add dependencies only with `uv add` / `uv add --group <group>`, and commit `uv.lock`.
Why: CI runs `uv sync --locked`; a stale lockfile fails the build.
Groups: `dev` (lint, type-check, test tools). Add more groups only when a subset must be installable alone (e.g. `docs`).

### TOOL-005 · MUST · Libraries declare version ranges; apps rely on the exact versions in `uv.lock`.
Why: tight pins in a library cause conflicts for its users; apps need reproducible deploys.
Library ranges: lower bound = oldest tested version, no upper bound unless a known break exists.

### TOOL-006 · SHOULD · Update dependencies deliberately: `uv lock --upgrade`, run all checks, commit as `deps:` (runtime) or `chore(deps):` (dev only).
Why: updates happen in one reviewable commit; the commit type decides whether a release follows.

### TOOL-007 · MUST · A new runtime dependency is a deliberate decision, stated in the PR description.
Why: every dependency is a maintenance and security cost for every user.

## Tool configuration

### TOOL-008 · MUST · Ruff extends the reference config shipped in this package. Projects only add, never replace.
Why: one ruleset across all projects, updated with `standards sync`.

    # pyproject.toml
    [tool.ruff]
    extend = ".claude/standards/tooling/ruff.toml"

    [tool.ruff.lint]
    extend-select = []          # project additions
    extend-ignore = []          # project exceptions, each with a comment or ADR

### TOOL-009 · MUST · mypy runs with `strict = true` on `src/` and `tests/`.
Why: types are checked everywhere, including test fakes against their Protocols.

### TOOL-010 · MUST · Projects with more than one module define import-linter contracts in `pyproject.toml`.
Why: enforces ARCH-008. Template: `.claude/standards/tooling/importlinter.toml`.

## pre-commit

### TOOL-011 · MUST · pre-commit runs the fast checks on every commit. Install once per clone with `uvx pre-commit install`.
Why: formatting and lint issues are fixed before they reach CI or the history.
Hooks: `ruff-check --fix`, `ruff-format`, `uv-lock`, `check-yaml`, `check-toml`,
`end-of-file-fixer`, `detect-private-key`. Template: `.claude/standards/tooling/pre-commit-config.yaml`.
mypy, pytest and import-linter run in CI only.

## Testing

### TOOL-012 · MUST · New or changed domain logic and orchestration come with tests in the same commit.
Why: the parts with rules are the parts that break.

### TOOL-013 · MUST · Mock only at I/O boundaries. Prefer in-memory fakes of the ports (ARCH-014) over mock objects.
Why: fakes test behaviour; mocks test calls and break on refactoring.

### TOOL-014 · MUST · Tests that need external services (DB, network, files outside `tmp_path`) are marked `@pytest.mark.integration`.
Why: `pytest -m "not integration"` gives a fast, offline local run.
Markers are registered in `[tool.pytest.ini_options] markers` (`--strict-markers` is on).

### TOOL-015 · MUST · CI measures coverage (`pytest --cov --cov-report=term-missing`) without a `fail_under` threshold.
Why: coverage shows where tests are missing; a threshold rewards tests that check nothing.

### TOOL-016 · MAY · Use hypothesis for property-based tests of pure domain logic.
Why: finds edge cases that example-based tests miss (parsers, calculations, invariants).

## CI

### TOOL-017 · MUST · CI runs on every PR and push to main: `uv sync --locked`, ruff check, ruff format --check, mypy, lint-imports, pytest with coverage.
Why: the same checks as pre-commit plus the slow ones; nothing reaches main unchecked.

## Git and releases

### TOOL-018 · MUST · Commits follow Conventional Commits, subject line only: `<type>(<scope>): <description>`.
Why: release-please derives versions and the changelog from commit types.
Pick the type for its release effect: `feat` minor, `fix`/`perf`/`deps`/`docs`/`build` patch,
`chore`/`ci`/`test`/`refactor`/`style` no release.

### TOOL-019 · MUST · Never commit to main. Work on a branch, merge PRs with rebase. No merge commits, no squash merges.
Why: linear history where every commit on main passed CI and has a meaningful type.
Squash partial work on the branch before merging.

### TOOL-020 · MUST · Releases are automated with release-please. Never edit versions or `CHANGELOG.md` by hand.
Why: hand edits break the version derivation. Libraries publish to PyPI via Trusted Publishing.

### TOOL-021 · MUST · Libraries deprecate before removing: the old API emits a `DeprecationWarning` for at least one minor release, and the changelog says what replaces it.
Why: users get time to migrate instead of a broken upgrade.

## Docs

### TOOL-022 · MUST · README has these sections, in order: what it is (1 to 2 sentences), installation, usage example, development commands.
Why: everything else lives in docstrings, ADRs or the guides.
