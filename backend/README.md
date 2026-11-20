# MediChain API (backend)

FastAPI + SQLAlchemy 2 (async) + Alembic. Spec: [Tech Spec §4–§7](../docs/foundation/03-Tech-Spec.md#4-backend-architecture). Rules: [AGENTS.md](../AGENTS.md).

## Run

```bash
cd backend
uv sync                      # Python 3.12+; creates .venv
cp .env.example .env         # then set SUPABASE_JWT_SECRET or SUPABASE_URL
uv run alembic upgrade head  # create / migrate the database
uv run uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/docs. Every route lives under `/api/v1`.

## Test

```bash
uv run pytest
```

Tests use an in-memory SQLite database and self-signed test tokens; no Supabase project is needed.

## Routes so far

| Method | Path | Who | What |
|:---|:---|:---|:---|
| `POST` | `/auth/session/exchange` | any signed-in user | Verifies the Supabase token, creates or updates the user, returns profile and role |
| `GET` / `PATCH` | `/me` | any signed-in user | Read or edit `full_name` and `phone` (role and id are never editable) |

Roles (`patient`, `doctor`, `lab`, `admin`) come only from the token's `app_metadata.role`, which Supabase lets the server set and the user cannot. Anything else maps to `patient`.

## Changing the schema

Edit `app/db/models.py`, then:

```bash
uv run alembic revision --autogenerate -m "<what changed>"
```

`tests/test_migrations.py` fails if a model changes without a migration.
