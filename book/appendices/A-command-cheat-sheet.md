# Appendix A — Command Cheat Sheet

> **You are here:** Reference → [Book index](../README.md) → **Appendix A · Command Cheat Sheet**
>
> **Use for:** quick lookup while working. Every command appears in a chapter with context; this page is the condensed index.

Commands are grouped by tool. When a command differs by shell, the label says where to run it. For the full shell matrix see [Appendix I](I-shell-compatibility-card.md).

## Python and uv

```bash
# RUN IN: Any shell
uv init myapp
uv add fastapi "uvicorn[standard]" sqlalchemy asyncpg alembic pydantic-settings
uv add --dev pytest pytest-asyncio httpx ruff mypy pre-commit
uv sync
uv run fastapi dev app/main.py
uv run pytest -q
uv run ruff check . && uv run ruff format .
uv run mypy app
```

## Git

```bash
# RUN IN: Any shell
git status
git add -p
git commit -m "feat: add order checkout"
git switch -c feature/checkout
git push -u origin feature/checkout
git log --oneline --graph --decorate -20
git revert <sha>
git restore --staged file.py
git stash push -m "wip"
git stash pop
```

## PostgreSQL

```bash
# RUN IN: Any shell (psql client)
psql -h localhost -p 5433 -U app -d appdb
\dt
\d+ tasks
\di
\x auto
\timing on
```

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
SELECT * FROM pg_stat_activity WHERE state <> 'idle';
SELECT * FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;
VACUUM (ANALYZE) tasks;
```

## Alembic

```bash
# RUN IN: Any shell
alembic init -t async migrations
alembic revision --autogenerate -m "add orders"
alembic upgrade head
alembic downgrade -1
alembic history
alembic current
alembic check
```

## Docker and Compose

```bash
# RUN IN: Any shell
docker build -t app:local .
docker run --rm -p 8000:8000 --env-file .env app:local
docker compose up -d --build
docker compose logs -f api
docker compose exec api bash
docker compose down -v
docker image prune -f
docker version
```

## HTTP with curl

```bash
# RUN IN: Git Bash / WSL2 (use curl.exe in PowerShell)
curl -i https://api.example.com/health
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","priority":"high"}'
curl -H "Accept-Encoding: gzip" -I https://example.com
```

## Redis

```bash
# RUN IN: Any shell (redis-cli)
redis-cli
PING
SET task:1 '{"id":1}' EX 60
GET task:1
TTL task:1
INCR rate:user:1
ZADD leaderboard 100 user:1
```

## Celery

```bash
# RUN IN: Any shell
celery -A app.workers.celery_app worker -l info
celery -A app.workers.celery_app beat -l info
celery -A app.workers.celery_app inspect active
celery -A app.workers.celery_app purge
```

## Load testing

```bash
# RUN IN: Any shell
locust -f locustfile.py --headless -u 200 -r 20 -t 5m --host http://localhost:8000
k6 run --vus 100 --duration 2m script.js
```

## Linux (WSL2 / containers)

```bash
# RUN IN: WSL2 Bash
ps aux | grep uvicorn
ss -tulpn
df -h
du -sh *
journalctl -u myapp -f
chmod 640 .env
chown app:app /srv/app
```

## The four commands you will run most

```bash
# RUN IN: Any shell
uv run pytest -q                      # prove it works
uv run ruff check . && uv run mypy app # prove it is clean
docker compose up -d --build          # run the real stack
git commit -am "..."                  # save your work
```

## See also

- [00 — Setup](../00-setup.md) for install details.
- [Appendix I — Shell Compatibility Card](I-shell-compatibility-card.md) for per-shell syntax.
