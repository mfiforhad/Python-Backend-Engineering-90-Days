# Python Backend Engineering

A hands-on course that takes you from zero to a working Python backend: PostgreSQL, SQLAlchemy, FastAPI, testing, and deployment. Windows-first.

**Start here: [book/README.md](book/README.md)**

## How long it takes

The repository name says 90 days, but plan for more. These are estimates at 15–20 hours a week and have not yet been tested with a pilot reader.

| Route | Time |
|---|---|
| Core | About 13 weeks |
| Professional | About 11 more weeks |

## What is in this repository

| Folder | Contents |
|---|---|
| [`book/`](book/README.md) | Course chapters, optional topics, revision cards |
| [`sqlalchemy-lab/`](sqlalchemy-lab/) | Runnable lab for [chapter 05](book/05-python-sqlalchemy-alembic/README.md) |
| [`docs/`](docs/) | Planning and progress files |
| [`archive/`](archive/) | The earlier roadmap, kept for reference |

The later Task API project is published separately: [github.com/mfiforhad/task-api](https://github.com/mfiforhad/task-api). Build it alongside the chapters.

## Run the lab

You need Docker and [uv](https://docs.astral.sh/uv/). From the repository root:

```bash
docker compose up -d db
cd sqlalchemy-lab
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run python -m app.main
uv run pytest -q
```

If you ran the lab before timestamps became time zone aware, recreate its tables first. **This deletes the lab data:**

```bash
uv run alembic downgrade base
uv run alembic upgrade head
```
