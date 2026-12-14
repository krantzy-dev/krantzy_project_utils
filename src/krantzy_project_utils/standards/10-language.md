# 10 Language: Rules for every `.py` file

Applies to all Python code. Python `>=3.12`.

## Enforced by tools

These are checked in CI and not repeated as prose (see META-009). Config: the reference
ruff ruleset shipped with this package (`30-tooling.md`) and mypy `strict = true`.

| Concern | Tool / rule set |
|---|---|
| Types complete and consistent | mypy strict |
| Format, imports sorted | ruff format, `I` |
| Absolute imports only | `TID` |
| No boolean flag parameters | `FBT` |
| No mutable defaults, common bugs | `B` |
| `pathlib` over `os.path` | `PTH` |
| Timezone-aware `datetime` | `DTZ` |
| Security (`eval`, `shell=True`, `yaml.load`, `pickle`, ...) | `S` |
| Lazy log formatting | `G`, `LOG` |
| Broad except, `raise ... from` | `BLE`, `TRY`, `B904` |
| No blocking calls in async code | `ASYNC` |
| Naming conventions, no shadowed builtins | `N`, `A` |
| No unused args, commented-out code, `print` | `ARG`, `ERA`, `T20` |
| Docstring presence and Google format | `D` (google convention) |

## Typing

### LANG-001 · MUST · `Any` appears only where untyped data enters, and is narrowed immediately.
Why: `Any` switches off type checking for everything it touches.
Narrow by validating into a pydantic schema or with `isinstance`. Use `object` when a value
is truly arbitrary but not used.

### LANG-002 · SHOULD · Use `Protocol` for interfaces. Use an ABC only to share implementation.
Why: Protocols match by shape, so adapters and test fakes need no inheritance (ARCH-014).

### LANG-003 · MUST · Use current syntax: `X | None`, built-in generics (`list[int]`), `type` aliases and PEP 695 generics.
Why: one consistent style; `Optional`, `List` and `TypeVar` boilerplate are legacy.

    type Json = dict[str, Json] | list[Json] | str | int | float | bool | None
    def first[T](items: Sequence[T]) -> T | None: ...

## Data structures

### LANG-004 · MUST · Choose data structures by this table.
Why: the type tells the reader which role and guarantees a structure has.

| Use | When |
|---|---|
| `@dataclass(frozen=True)` | Domain models and feature config (ARCH-010, ARCH-019) |
| pydantic `BaseModel` | Data crossing a boundary: API, files, external services, env |
| `TypedDict` | Typing a dict you don't control (third-party payloads, `**kwargs`) |
| `enum.Enum` / `StrEnum` | A fixed set of values. Never magic strings or ints. |
| `NamedTuple` | Only when tuple behaviour (unpacking, indexing) is required |

Plain `dict` / `tuple` are for homogeneous collections, never for records with named fields.

## Errors

### LANG-005 · MUST · Each project has one base error, each feature one error class below it, specific errors below that.
Why: `except <ProjectError>` separates expected failures from bugs; callers can catch at any level.

    # core/errors.py
    class ShopError(Exception): ...
    # orders/errors.py
    class OrderError(ShopError): ...
    class OrderNotFoundError(OrderError, LookupError): ...   # builtin base is optional (MAY)

### LANG-006 · MUST · Errors carry their data as attributes, not only in the message.
Why: handlers and logs use the data without parsing strings.

    class OrderNotFoundError(OrderError):
        def __init__(self, order_id: OrderId) -> None:
            super().__init__(f"Order {order_id} not found")
            self.order_id = order_id

### LANG-007 · MUST · Catch only errors you can handle at that point. Broad catches exist only in the central handler of an entrypoint, and log the traceback.
Why: everything else is a bug and must surface, not be swallowed.
Central handler mapping: specific domain error → specific response; project base error →
generic client error; anything else → server error with `log.exception`.

## Naming

### LANG-008 · MUST · Names use the project's domain vocabulary, one name per concept.
Why: if orders are "orders" in the domain, they are not "purchases" in the adapter.

### LANG-009 · SHOULD · Put the unit in names of numeric quantities.
Why: the unit is otherwise invisible at the call site.
`timeout_s`, `size_bytes`, `price_cents`, `rate_per_min`.

### LANG-010 · MUST · No abbreviations except widely known ones (`id`, `url`, `db`, `http`, `io`, `llm`, `config`).
Why: `calc_ord_tot` saves 6 characters and costs every reader time.

## Functions

### LANG-011 · SHOULD · Parameters after the first one or two are keyword-only (`*`).
Why: call sites stay readable and arguments can be reordered safely.

    def place_order(repo: OrderRepository, cart: Cart, *, now: datetime) -> Order: ...

### LANG-012 · MUST · A function returns one type. `X | None` is allowed only to mean "absent".
Why: callers should not branch on the return type. Signal failure with an exception.

### LANG-013 · SHOULD · Prefer pure functions. Pass time and randomness in as parameters.
Why: pure code is testable without patching. `now: datetime` and `rng: random.Random`
instead of calling `datetime.now()` or `random.random()` inside.

## Standard choices

### LANG-014 · MUST · Datetimes are timezone-aware and UTC inside the program. Convert to local time only for display.
Why: mixing naive and aware or local and UTC times causes silent off-by-hours bugs.

### LANG-015 · MUST · Never build SQL, shell commands or file paths from user input with string formatting.
Why: injection. Use query parameters, argument lists and `Path` with validation.

### LANG-016 · MUST · Secrets come only from `Settings` and are typed `SecretStr`.
Why: `SecretStr` hides the value in logs, reprs and tracebacks.

### LANG-017 · MUST · Circular imports are resolved by moving code, never by function-local imports.
Why: a cycle means two modules share a concept that belongs in a third (ARCH-003).
`if TYPE_CHECKING:` imports for annotations only are allowed.

## Logging

### LANG-018 · MUST · Modules log via `log = logging.getLogger(__name__)`. Only the composition root configures logging.
Why: one config point; libraries never decide where their users' logs go.
Configure with `krantzy_project_utils.configure_logging()` (readable locally, JSON in production).

### LANG-019 · MUST · Use log levels with these meanings.
Why: alerting and filtering depend on consistent levels.
- `DEBUG`: details for diagnosing, off in production.
- `INFO`: business events (order placed, run started, model saved).
- `WARNING`: something unexpected that was handled (retry, fallback).
- `ERROR`: an operation failed. Use `log.exception` inside `except` to include the traceback.

### LANG-020 · MUST · Structured values go into `extra={...}`, never formatted into the message.
Why: aggregators group by message template and filter by fields.

    log.info("order placed", extra={"order_id": order.id, "total_cents": order.total_cents})

### LANG-021 · MUST · Never log secrets, tokens or personal data.
Why: logs are copied to more places and kept longer than any database.

## Async

### LANG-022 · MUST · Code is sync by default. Use async only when the entrypoint is async (e.g. FastAPI, an async agent loop) or for many concurrent I/O calls.
Why: async spreads to every caller and makes debugging harder; it only pays off with concurrency.
Domain logic is always sync.

### LANG-023 · MUST · In async code, every external call has a timeout, and concurrent tasks run in an `asyncio.TaskGroup`.
Why: a missing timeout hangs forever; `TaskGroup` cancels siblings when one task fails.

    async with asyncio.timeout(60), asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(llm.complete(d.text)) for d in docs]

## Docstrings

### LANG-024 · MUST · Public modules, classes and functions have a Google-style docstring. Private ones only when non-obvious. Tests are exempt.
Why: callers read docstrings in the editor; private code is read next to its implementation.

### LANG-025 · MUST · Document `Raises:` for domain errors. Add `Args:` / `Returns:` only when they say more than the name and type hint.
Why: errors are invisible in the signature; repeating type hints adds noise that drifts.

    def place_order(repo: OrderRepository, cart: Cart, *, now: datetime) -> Order:
        """Create an order from a cart and persist it.

        Raises:
            EmptyCartError: If the cart has no items.
        """
