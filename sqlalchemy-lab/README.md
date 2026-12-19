# SQLAlchemy + Alembic Lab

This is the standalone Chapter 05 lab. It builds the synchronous SQLAlchemy 2.x data layer used by later FastAPI chapters. Run commands from this directory unless a step says otherwise.

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL 19 (the course baseline)
- `psql` is useful for inspection; Python connects through Psycopg 3

## 1. Start PostgreSQL

The lab expects PostgreSQL at `localhost:5433`, database `app`, user `app`, password `app`. Start the course PostgreSQL service from the repository root, or use a dedicated local PostgreSQL 19 instance with these credentials. Never point this learning lab at production data.

```bash
psql -h localhost -p 5433 -U app -d app -c "SELECT version();"
```

Confirm PostgreSQL 19.x.

## 2. Configure the environment

```bash
cp .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

The default `DATABASE_URL` is `postgresql+psycopg://app:app@localhost:5433/app`. Edit `.env` if your credentials or port differ. Never commit real credentials.

## 3. Install and verify

```bash
uv sync --locked
uv run python --version
uv run python -c "from app.db.base import Base; import app.models; print(sorted(Base.metadata.tables))"
```

## 4. Apply migrations and seed

```bash
uv run alembic upgrade head
uv run python -m app.seed
```

Inspect the schema with `psql -h localhost -p 5433 -U app -d app` and `\\dt`.

## 5. Run checks

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run alembic check
```

Tests use transaction rollback isolation. Run them only against a disposable learning database.

## 6. Run the demo

```bash
uv run python -m app.main
```

Stop with `Ctrl+C`.

## 7. Reset and teardown

To recreate the schema:

```bash
uv run alembic downgrade base
uv run alembic upgrade head
uv run python -m app.seed
```

Stop PostgreSQL using the Compose command from the repository root. Avoid `docker compose down -v` unless you intentionally want to delete the entire local PostgreSQL volume; it may contain other learning databases.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Connection refused on 5433 | PostgreSQL stopped or mapped elsewhere | Start the DB service and confirm its published port |
| Password authentication failed | `.env` credentials differ from the DB role | Align `DATABASE_URL` and the local role password |
| Alembic cannot find a revision | Command run outside this directory or migration files missing | `cd sqlalchemy-lab`; inspect `migrations/versions/` |
| `alembic check` reports differences | Models and migrations are out of sync | Review the model change and create a migration; do not silence the diff |
| Tests leave rows behind | Rollback fixture changed | Restore transaction rollback teardown; use a disposable DB |
| `uv sync --locked` fails | `pyproject.toml` and `uv.lock` differ | Update dependencies intentionally and commit both files |

## Relationship to the book

- Chapter 05: [Python, SQLAlchemy, and Alembic](../book/05-python-sqlalchemy-alembic.md)
- Chapter 06 copies this data layer into the Task API; Chapter 09 later upgrades the API to async SQLAlchemy.
- This remains the sync-first reference lab, not the later async application.
