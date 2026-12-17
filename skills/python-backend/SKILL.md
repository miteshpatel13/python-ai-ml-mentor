---
name: python-backend
description: Build production Python backends (curriculum Level 3) — FastAPI routing, dependencies and lifespan, Pydantic v2 models and settings, SQLAlchemy 2.0 ORM with sync and async sessions, PostgreSQL/MySQL, Alembic migrations, Redis caching and rate limiting, REST design and correct HTTP status codes, OAuth2/JWT authentication and resource-level authorization, background jobs, structured logging, error handling, OpenAPI docs, API testing and Docker. Use when building or reviewing a Python API or service, or serving a model behind an API.
---

# Python Backend Engineering

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Build Python services with the same production bar as a mature NestJS service: validated input, explicit authorization, correct status codes, transactional data access, observability and tests — using FastAPI, Pydantic and SQLAlchemy idiomatically.

## Scope

**In scope:** HTTP APIs with FastAPI, data access with SQLAlchemy/Alembic, caching, background work, auth, errors, logging, API tests, containers.

**Out of scope:** project layout and DI patterns (`python-project-architecture`); model-serving specifics such as batching and model loading (`model-deployment`); infrastructure (`mlops`); LLM endpoints' prompt/RAG logic (`llm-engineering`, `rag-development`).

## When to Use

- Creating or reviewing a FastAPI service or endpoint.
- Database access, migrations, transactions, async sessions.
- Authentication, authorization, rate limiting, error mapping.

## Prerequisites

`python-advanced` (async), `python-project-architecture`. Node/NestJS experience maps well: routers ≈ controllers, `Depends` ≈ providers/guards, Pydantic ≈ DTO + class-validator, SQLAlchemy ≈ TypeORM.

## Learning Objectives

1. Structure a FastAPI app with an app factory, lifespan, routers and dependencies.
2. Validate requests and shape responses with Pydantic v2 models.
3. Use SQLAlchemy 2.0 sessions with clear transaction boundaries, and write migrations with Alembic.
4. Implement authentication and per-resource authorization (no IDOR).
5. Return correct status codes and a consistent error body.
6. Test endpoints with dependency overrides, including failure and authorization cases.

## Core Concepts

**`def` vs `async def` handlers.** FastAPI runs `def` handlers in a thread pool and `async def` handlers on the event loop. Use `async def` only when everything awaited inside is async (async DB driver, `httpx.AsyncClient`); otherwise use `def`. Blocking inside `async def` stalls every request (`rules/architecture.md` AR-21).

**Dependencies (`Depends`)** provide sessions, the current user, settings and services per request; `yield` dependencies clean up after the response. They are the DI mechanism and the authorization hook.

**Lifespan** (`@asynccontextmanager` passed as `lifespan=`) creates shared resources at startup (engine, Redis pool, loaded model) and disposes them on shutdown (AR-04).

**Pydantic v2**: request models validate and coerce input; response models (`response_model`) filter output so internal fields never leak. Configure strictness (`extra="forbid"`) for input.

**SQLAlchemy 2.0**: typed models (`Mapped[...]`, `mapped_column`), `select()` statements, a session per request, transactions owned by the service (`with session.begin():`). The async API (`create_async_engine`, `AsyncSession`) requires an async driver (asyncpg, aiomysql/asyncmy) and care with lazy loading (use `selectinload`).

**Status codes** (`rules/security.md` SE-32, user standards): 200/201/204 for success; 400 malformed; 401 unauthenticated; 403 authenticated but forbidden; 404 missing (or hidden to avoid disclosure); 409 conflict; 422 validation (FastAPI default); 429 rate-limited; 500 unexpected with a safe body.

## Implementation

Settings, engine and lifespan:

```python
# src/app/main.py
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import notes
from app.config import Settings
from app.errors import register_error_handlers


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings.database_url, pool_pre_ping=True, pool_size=10, max_overflow=5)
        app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
        yield
        engine.dispose()

    app = FastAPI(title="Notes API", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.include_router(notes.router, prefix="/notes", tags=["notes"])
    register_error_handlers(app)
    return app
```

Models and schemas:

```python
# src/app/db/models.py
from datetime import datetime

from sqlalchemy import ForeignKey, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# src/app/api/schemas.py
from pydantic import BaseModel, ConfigDict, Field


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(max_length=20_000)


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    body: str
```

Dependencies, authorization by ownership, and a router:

```python
# src/app/api/notes.py
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import CurrentUser, get_current_user
from app.api.schemas import NoteCreate, NoteOut
from app.db.models import Note

router = APIRouter()


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
UserDep = Annotated[CurrentUser, Depends(get_current_user)]


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, session: SessionDep, user: UserDep) -> Note:
    with session.begin():
        note = Note(owner_id=user.id, **payload.model_dump())   # owner from token, never from body
        session.add(note)
    return note


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, session: SessionDep, user: UserDep) -> Note:
    note = session.scalar(select(Note).where(Note.id == note_id, Note.owner_id == user.id))
    if note is None:   # 404 for missing *and* not-owned: does not reveal existence
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="note not found")
    return note


@router.get("", response_model=list[NoteOut])
def list_notes(session: SessionDep, user: UserDep,
               limit: Annotated[int, Query(ge=1, le=100)] = 20,
               offset: Annotated[int, Query(ge=0)] = 0) -> list[Note]:
    stmt = select(Note).where(Note.owner_id == user.id).order_by(Note.id).limit(limit).offset(offset)
    return list(session.scalars(stmt))
```

Consistent error handling (no internals leaked):

```python
# src/app/errors.py
import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class DomainConflict(Exception):
    pass


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainConflict)
    async def conflict(_: Request, exc: DomainConflict) -> JSONResponse:
        return JSONResponse(status_code=409, content={"error": "conflict", "message": str(exc)})

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception) -> JSONResponse:
        error_id = str(uuid.uuid4())
        logger.exception("unhandled error %s on %s %s", error_id, request.method, request.url.path)
        return JSONResponse(status_code=500, content={"error": "internal_error", "error_id": error_id})
```

JWT authentication dependency (PyJWT shown; pin algorithm and claims, SE-31):

```python
# src/app/api/auth.py
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token")


@dataclass(frozen=True)
class CurrentUser:
    id: int


def get_current_user(request: Request, token: Annotated[str, Depends(oauth2)]) -> CurrentUser:
    settings = request.app.state.settings
    try:
        claims = jwt.decode(token, settings.jwt_secret.get_secret_value(), algorithms=["HS256"],
                            audience=settings.jwt_audience, issuer=settings.jwt_issuer)
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token",
                            headers={"WWW-Authenticate": "Bearer"}) from None
    return CurrentUser(id=int(claims["sub"]))
```

(`create_app` stores `settings` on `app.state`, which is what this dependency reads.)

Alembic migration workflow:

```bash
alembic init migrations                 # once; set target_metadata = Base.metadata in env.py
alembic revision --autogenerate -m "add notes"   # then READ and edit the generated file
alembic upgrade head
```

## Advanced Topics

- **Async SQLAlchemy:** `create_async_engine("postgresql+asyncpg://...")`, `async_sessionmaker`, `async with session.begin()`, eager loading with `selectinload` (lazy loads raise in async).
- **Redis** (`redis.asyncio`) for cache-aside with TTL and explicit invalidation, rate limiting with atomic counters, and distributed locks only with expiry.
- **Background work:** `BackgroundTasks` for short best-effort work in-process; a job queue (Celery or an RQ/arq-style queue) for durable, retryable work with idempotency keys (AR-22).
- **Idempotent POSTs** with an `Idempotency-Key` header stored with a unique constraint.
- **Optimistic concurrency** with a version column and `409` on mismatch.
- **Zero-downtime migrations:** expand → migrate data → contract; never drop a column the running version reads (`rules/production-readiness.md` PR-34).
- **OpenAPI:** `response_model`, `responses={404: {...}}`, tags and examples generate accurate docs; export the schema in CI to detect breaking changes.
- **Observability:** structured JSON logs with request IDs (middleware + `contextvars`), OpenTelemetry instrumentation for FastAPI, SQLAlchemy and HTTPX.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Blocking DB driver inside `async def` | Use `def` handlers or an async driver |
| Owner/tenant ID taken from the request body | Take it from the authenticated principal (SE-30) |
| Fetch by ID without ownership filter (IDOR) | Filter by owner/tenant in the query |
| Returning ORM objects without `response_model` | Declare response models to filter fields |
| `except Exception: return 200 {"ok": false}` | Raise; map to the right status |
| SQL built with f-strings | Bound parameters / ORM (SE-02) |
| `autogenerate` migrations applied unread | Review every migration; test upgrade and downgrade |
| One global `Session` shared across requests | Session per request via dependency |
| N+1 queries from lazy relationships | `selectinload`/`joinedload`; check SQL logs |
| Unbounded list endpoints | Pagination with `le=` limits |

## Best Practices

- Thin routers, logic in services (AR-02); dependency overrides for tests (TE-21).
- Input models `extra="forbid"`; explicit response models; consistent error schema.
- Transactions owned by services; short transactions; no network calls inside them.
- Timeouts on all outbound HTTP (PR-12); connection pool sizes matched to worker count.
- Health (`/health/live`, `/health/ready`) endpoints (PR-10).

## Performance

- Index columns used in `WHERE`, `JOIN` and `ORDER BY`; verify with `EXPLAIN ANALYZE`.
- Avoid N+1; batch queries; paginate with keyset pagination for deep pages.
- Cache read-heavy, slow-changing data with explicit invalidation.
- Run multiple worker processes (Uvicorn/Gunicorn workers) for CPU parallelism; tune pool size per process.

## Security

- Authentication on every non-public route; authorization per resource (SE-30).
- Password hashing with Argon2id or bcrypt (SE-22); JWT validation pins algorithm and checks `exp`/`iss`/`aud` (SE-31).
- CORS allow-list, not `*` with credentials; security headers at the proxy or middleware.
- Rate limit login and expensive endpoints (SE-33); request size limits.
- If `engineering-mentor` is installed, run `/engineering-mentor:api-review` and `/engineering-mentor:security-review` on new endpoints; otherwise review against `rules/security.md`.

## Testing

- API tests for each endpoint: success, 401, 403/404 for another user's resource, 422 validation, 409 conflicts (TE-20).
- Repository integration tests against a real PostgreSQL/MySQL in a container (TE-07).
- Migration tests: upgrade from empty and from the previous release; downgrade where supported.
- If `engineering-mentor` is installed, `/engineering-mentor:database-review` covers schema and migration risk; otherwise use `rules/production-readiness.md` PR-34 and this skill's Common Mistakes.

## Production

- Run with Uvicorn workers (or Gunicorn with Uvicorn workers) behind a reverse proxy; set `--proxy-headers` only with trusted proxies.
- Multi-stage Docker image, non-root, health check (SE-42).
- Migrations run as a separate release step before new code serves traffic.
- Structured logs, metrics, tracing, alerts (PR-20 to PR-23).

## Exercises

1. **(Beginner)** Build `GET/POST /todos` with validation and tests for 201, 422.
2. **(Intermediate)** Add JWT auth and per-user ownership; prove another user's ID returns 404.
3. **(Intermediate)** Add an Alembic migration that adds a non-null column safely to a table with data (expand/contract).
4. **(Advanced)** Convert to async SQLAlchemy with asyncpg; measure throughput vs the sync version under load and explain the result.

## Mini Projects

Notes API from Level 3 assignments, or the data analysis dashboard API (`context/projects/intermediate.md`, I4) with organization-level isolation and KPI performance targets.

## Official Documentation

- FastAPI: https://fastapi.tiangolo.com/ · tutorial: https://fastapi.tiangolo.com/tutorial/ · lifespan: https://fastapi.tiangolo.com/advanced/events/ · security: https://fastapi.tiangolo.com/tutorial/security/ · testing: https://fastapi.tiangolo.com/tutorial/testing/
- Pydantic: https://pydantic.dev/docs/validation/latest/get-started/
- SQLAlchemy: https://docs.sqlalchemy.org/ · asyncio: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html · Alembic: https://alembic.sqlalchemy.org/
- PostgreSQL: https://www.postgresql.org/docs/ · MySQL: https://dev.mysql.com/doc/ · Redis: https://redis.io/docs/latest/ · redis-py: https://redis.readthedocs.io/ · Celery: https://docs.celeryq.dev/
- OpenTelemetry Python: https://opentelemetry.io/docs/languages/python/ · OWASP API Security Top 10: https://owasp.org/www-project-api-security/

Last verified: FastAPI and Pydantic roots verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `python-project-architecture` — layering and DI the service sits in.
- `python-testing` — API, database and async tests.
- `model-deployment` — serving models behind these APIs.
- `ai-security` — LLM-specific API risks.
