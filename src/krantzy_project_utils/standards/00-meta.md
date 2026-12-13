# 00 Meta: How these standards work

These guides define how Python code is written in krantzy's projects. They are written for
humans and coding agents alike, so every rule must be unambiguous and checkable by either.

## Guide map

| File | Scope | ID prefix | Read |
|---|---|---|---|
| `00-meta.md` | Format, precedence, deviations, usage | `META` | always |
| `10-language.md` | Every `.py` file | `LANG` | always |
| `20-architecture.md` | Roles, placement, dependency direction | `ARCH` | always |
| `30-tooling.md` | uv, layout, tests, CI, git, releases | `TOOL` | always |
| `archetypes/<name>.md` | One kind of project (library, cli, service, ...) | `LIB`, `CLI`, `SVC`, ... | if declared |
| `frameworks/<name>.md` | One framework or library | `FASTAPI`, `PYDANTIC`, ... | if declared |

Generic guides (00 to 30) define principles. Archetype and framework guides only map those
principles to concrete files and idioms; they do not invent new architecture.

## Rule format

### META-001 · MUST · Every rule is a heading of the form `ID · LEVEL · rule in one sentence`.
Why: scanning the headings alone shows every rule, and each rule is linkable.

### META-002 · MUST · Every rule has exactly one `Why:` line directly below its heading.
Why: a rule without a reason cannot be weighed when it conflicts with another one.

### META-003 · MAY · A rule has an example, only when the rule is ambiguous without it.
Why: short guides get followed. Prefer a few lines of code or pseudocode, `# bad` / `# good`.

### META-004 · MUST · Levels follow RFC 2119 with these meanings.
Why: every reader needs to know how hard a rule is.
- **MUST**: no exceptions without a documented deviation (see META-010).
- **SHOULD**: the default. Deviate only with a reason stated in a comment or the PR.
- **MAY**: allowed, at the author's discretion.

### META-005 · MUST · Rule IDs are stable: never renumbered, never reused.
Why: code comments, ADRs and overrides reference IDs.
A removed rule keeps its heading with the text `Removed in vX.Y.Z: <reason>`.

## Precedence

### META-006 · MUST · The more specific source wins, in this order.
Why: specific guides know the context better than generic ones.

    project (CLAUDE.md, ADRs) > frameworks/ > archetypes/ > 30 > 20 > 10 > 00

### META-007 · MUST · An override names the ID of the rule it overrides.
Why: silent overrides look like contradictions.

    # good (frameworks/fastapi.md)
    ### FASTAPI-003 · MUST · Route handlers use plain prose docstrings. Overrides LANG-020.

### META-008 · MUST · If two sources of equal rank conflict, ask the project owner instead of choosing.
Why: e.g. two archetypes in one project; the resolution belongs in the project's CLAUDE.md.

## Tools before prose

### META-009 · MUST · A rule a tool can check lives in the tool config (ruff, mypy, import-linter, pre-commit), not in a guide.
Why: tools enforce, prose drifts. Guides cover judgment calls and may only reference the config.

## Deviations

### META-010 · MUST · A deviation from a MUST rule, or one that spans more than one file, is documented in an ADR.
Why: without a record, a deliberate deviation looks like a bug and gets "fixed".

ADRs live in `docs/adr/NNNN-short-title.md`, numbered from `0001`:

```markdown
# NNNN Short title
Status: accepted | superseded by NNNN
Rules: ARCH-004
## Context
Problem, and why the rule does not fit here.
## Decision
What we do instead.
## Consequences
What we accept, and when to revisit.
```

### META-011 · MUST · A single-line deviation uses the tool's suppression comment with the specific code and a reason.
Why: a bare suppression hides the reason and every other error on that line.

    # bad
    def f(x=Depends(get_db)):  # noqa
    # good
    def f(x=Depends(get_db)):  # noqa: B008  # FastAPI DI pattern
    value = cast_untyped(x)  # type: ignore[no-any-return]  # lib has no stubs

## Using the standards in a project

### META-012 · MUST · Projects get the guides via `uvx krantzy-project-utils standards sync`, not by hand-copying.
Why: the synced copy matches a released version and can be updated in one command.
The command writes the guides to `.claude/standards/`. Do not edit the synced files; deviate
via the project's CLAUDE.md or an ADR.

### META-013 · MUST · The project's CLAUDE.md declares which guides apply.
Why: everyone working on the project reads 00 to 30, plus only the declared specific guides.

```markdown
## Coding standards
Standards version: 0.3.0
Archetypes: service
Frameworks: fastapi, pydantic

@.claude/standards/00-meta.md
@.claude/standards/10-language.md
@.claude/standards/20-architecture.md
@.claude/standards/30-tooling.md
@.claude/standards/archetypes/service.md
@.claude/standards/frameworks/fastapi.md
@.claude/standards/frameworks/pydantic.md
```

## Versioning

### META-014 · MUST · Changes to the guides use these commit types.
Why: the version bump then tells a project whether it needs to act.
- New or stricter rule, removed rule: `feat(standards): ...` (minor bump).
- Clarification, wording, examples: `docs(standards): ...` (patch bump).

To update a project: read the `CHANGELOG.md` entries since the declared version, re-run
`standards sync`, fix or ADR new violations, bump `Standards version` in CLAUDE.md.

## When no rule fits

### META-015 · SHOULD · If no rule covers a case, follow the closest rule, name it, and propose a new rule if the case recurs.
Why: keeps decisions consistent and grows the guides from real cases.
