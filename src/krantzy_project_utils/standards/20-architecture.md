# 20 Architecture: Roles and placement

Applies to every project with more than one module. Single-file scripts are exempt.
Archetype guides map these roles to concrete files; they do not change the rules.

## Roles

Every module has exactly one role.

| Role | Responsibility | Default file |
|---|---|---|
| Entrypoint | Receives input (HTTP, CLI, schedule), calls orchestration, returns output. Thin. | per archetype (`router.py`, `cli.py`) |
| Composition root | Loads config, builds adapters and services, wires them together. | `main.py` / `__main__.py` |
| Orchestration | Sequences the steps of a use case. | `service.py` |
| Ports | `Protocol`s describing the adapters orchestration needs. | `ports.py` |
| Domain logic | Rules and computations. Pure, no I/O. | `logic.py` |
| Domain models | Internal data structures. | `models.py` |
| Domain errors | Exceptions raised by domain and orchestration. | `errors.py` |
| Boundary schemas | Data formats at the edges (own API, files, external services). | `schemas.py` |
| Adapters | All I/O: DB, HTTP, filesystem, LLM calls, tracking. | `repository.py`, `integrations/<system>/` |
| Config | Settings sections. | `config.py` |

### ARCH-001 · MUST · Every module has exactly one role from the table above.
Why: a module with two roles cannot be placed, tested or replaced cleanly.

## Placement

### ARCH-002 · MUST · Organize by feature first, then by role.
Why: everything about one feature is in one folder; roles become files inside it.
Features sit directly in the package. `core/`, `shared/` and `integrations/` are reserved names.

    src/shop/
    ├── main.py                 # composition root
    ├── core/config.py          # Settings
    ├── orders/                 # feature
    │   ├── router.py  service.py  ports.py  logic.py
    │   ├── models.py  errors.py  schemas.py  repository.py  config.py
    ├── shared/pagination.py    # used by 2+ features
    └── integrations/stripe/    # adapter for an external system

### ARCH-003 · MUST · Code lives with the feature that uses it until a second feature needs it.
Why: speculative sharing creates abstractions nobody needs. Promote to `shared/` (or `core/`
for infrastructure) only on actual second use.

### ARCH-004 · MUST · No `utils.py`, `helpers.py`, `common.py` or `misc.py`.
Why: catch-all modules grow without limit. Name modules after what they do (`slugify.py`).

### ARCH-005 · SHOULD · Split a module into a package when it exceeds ~400 lines or covers 2+ separate topics.
Why: large mixed modules hide structure and cause merge conflicts.

### ARCH-006 · SHOULD · A feature uses another feature only through that feature's `service.py`.
Why: models, adapters and logic of a feature are its internals and may change.

### ARCH-007 · MUST · Tests mirror `src/`.
Why: the test for any module is found without searching.
`src/shop/orders/logic.py` → `tests/orders/test_logic.py`.

## Dependency direction

### ARCH-008 · MUST · Imports point inward: entrypoint → orchestration → domain ← adapters.
Why: domain logic stays independent of frameworks and I/O, so it is testable and reusable.
Domain (`logic`, `models`, `errors`) imports only the stdlib and other domain modules. It never
imports entrypoints, adapters, schemas, config, or frameworks (fastapi, sqlalchemy, httpx, ...).

### ARCH-009 · MUST · ARCH-008 is enforced with import-linter contracts in `pyproject.toml`, checked in CI.
Why: agents and humans copy existing code; one violation spreads unless a tool stops it.
See the template in `30-tooling.md`.

## Data across boundaries

### ARCH-010 · MUST · Domain models are frozen dataclasses using only the stdlib. Pydantic is for everything entering or leaving the program.
Why: the domain stays dependency-free and fast; validation happens once, at the edge.
Pydantic belongs to boundary schemas, config and adapters, never to `models.py` or `logic.py`.

### ARCH-011 · MUST · Boundary schemas and domain models are separate classes, even when their fields match today.
Why: the API shape and the internal shape must be able to change independently.

### ARCH-012 · MUST · Mapping between schema and domain happens on the schema (`from_domain()` / `to_domain()`) or in the entrypoint.
Why: the domain must not know its external representations.

    class OrderOut(BaseModel):
        id: str
        total: float

        @classmethod
        def from_domain(cls, o: Order) -> "OrderOut":
            return cls(id=str(o.id), total=o.total_cents / 100)

### ARCH-013 · MUST · Domain and orchestration raise domain errors, never framework errors. Translation to framework errors happens in one central place per entrypoint type.
Why: services stay usable from any entrypoint (API, CLI, tests).

    # bad (orders/service.py)
    raise HTTPException(404)
    # good
    raise OrderNotFoundError(order_id)   # mapped to 404 by the central handler

## Wiring

### ARCH-014 · SHOULD · Orchestration depends on `Protocol`s from `ports.py`, not on concrete adapters.
Why: tests use small in-memory fakes instead of mocks, and adapters can be swapped without
touching orchestration. Adapters match the Protocol by shape and do not inherit from it.

    # orders/ports.py
    class OrderRepository(Protocol):
        def save(self, order: Order) -> None: ...

    # orders/service.py
    def place_order(repo: OrderRepository, cart: Cart) -> Order: ...

    # tests: class InMemoryOrders with the same save() method

### ARCH-015 · MUST · Dependencies are wired by hand in the composition root. No DI libraries, no service locators, no module-level singletons.
Why: every call site shows exactly what a function receives, and mypy checks every connection.

    # main.py
    settings = Settings()
    db = Database(settings.db_url)
    orders = OrderService(SqlOrderRepository(db), config=settings.orders)

### ARCH-016 · MUST · No side effects at import time, and no logic in `__init__.py`.
Why: importing must be safe and fast; I/O or config loading on import breaks tests and tooling.
`__init__.py` contains at most re-exports and `__all__`.

### ARCH-017 · MUST · Private names start with `_`. Modules that form a public API declare `__all__`.
Why: makes the intended surface explicit to readers and tools.

## Config

### ARCH-018 · MUST · `Settings` (pydantic-settings) is created once in the composition root. It is never imported globally and never passed as a whole.
Why: code that receives only what it uses is explicit and trivially testable.

    # bad (orders/service.py)
    from shop.core.config import settings
    # bad
    OrderService(repo, settings)

### ARCH-019 · SHOULD · Pass up to ~4 config values individually. Beyond that, use a frozen dataclass per feature in `<feature>/config.py`, nested in `Settings`.
Why: keeps signatures short while still showing exactly what a feature can use.
Many parameters of different kinds usually mean the function does too much.

    # orders/config.py
    @dataclass(frozen=True)
    class OrderConfig:
        timeout_s: float = 10.0
        max_items: int = 50

    # core/config.py
    class Settings(BaseSettings):
        model_config = SettingsConfigDict(env_nested_delimiter="__", frozen=True)
        db_url: SecretStr
        orders: OrderConfig = OrderConfig()     # env: ORDERS__TIMEOUT_S

### ARCH-020 · MUST · Infrastructure settings (URLs, keys, connection options) are only used in the composition root to build adapters.
Why: features receive the adapter, never the credentials.

### ARCH-021 · SHOULD · Config shared by 2+ features goes in a section named after its topic (`commerce`, `storage`), never after the features that use it.
Why: sections grow with topics, not with feature combinations. A feature takes every topic
section it needs as a separate argument.

## Decision procedure

For any new piece of code, answer in order:

```
1. Which role does it have?            → file named after the role (table above)
2. Used by exactly one feature?        → that feature's folder
3. Used by 2+ features?                → shared/ (core/ if infrastructure)
4. Talks to an external system?        → integrations/<system>/ behind a Protocol in ports.py
5. Module > ~400 lines or 2+ topics?   → convert it into a package
```
