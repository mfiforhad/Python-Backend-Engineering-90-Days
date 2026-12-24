# Environment report

**Generated:** 2026-12-21 (local Windows time; lab timestamps are UTC 2026-12-20)
**Course repo:** `mfiforhad/Python-Backend-Engineering-90-Days`
**Branch:** `docs/topic-based-curriculum-structure`
**Starting HEAD SHA:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`  
**Evidence-bearing commit:** `da0e38e5c55a4182e8c971570e356b143fe0123d` (reports and execution-driven lesson corrections were committed after the execution baseline).
**PR:** #2 (kept draft and unmerged)
**Runtime kind:** local Docker Desktop on Windows (containers are Linux/x86_64).
No production system, credential, or database was used.

## Software and versions

| Tool | Version | Notes |
|---|---|---|
| OS | Windows (win32) | Docker Desktop backend |
| Git | 2.50.1.windows.1 | |
| Python (host) | 3.13.7 | |
| Python (Task API venv) | 3.12.14 | `.venv` in the local `task-api` project |
| uv | 0.12.7 | |
| Docker Engine | 29.8.2 | server linux/x86_64 |
| Docker Compose | v5.5.1 | |
| PostgreSQL server image | `postgres:19` | sha256:`4ea94de574c17f0372722806c949757050fbb1cd7648410fe45d6bba275cc00e` |
| PostgreSQL server version | 19.0 (Debian 19.0-2.pgdg13+1) | all lab servers |
| Host psql/pg_basebackup/pg_rewind/pg_verifybackup | 18.1 | host client only; lab operations ran inside `postgres:19` containers |
| Locust | 2.48.0 | isolated temp venv |
| k6 | v2.4.0 | `grafana/k6:latest` container |
| Redis | 7-alpine | Task API cache/rate-limit |
| Task API | local project `projects/backend-journey/task-api` @ `d764bd3` | gitignored by the course repo (`/projects/`) |

## Required environment variable names (values never recorded here)

- Course tests / CI: `DATABASE_URL`
- PostgreSQL containers: `POSTGRES_PASSWORD`, `POSTGRES_USER`, `POSTGRES_DB`
- libpq replication/backup/rewind: `PGPASSWORD` (lab-local; not committed)
- Task API runtime: `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`
- Load generators: `PERF_TOKEN`, `PERF_OWNER_ID`, `BASE_URL`

## Isolation and safety

- All PostgreSQL labs used dedicated Docker networks/volumes
  (`pg_lab_net`, `lab_pg_*`, `lab17_*`). No host database was modified.
- Replication/failover used two containers. The old primary was fenced
  (stopped) before promotion; split-brain writes were rejected while fenced.
- Backup/PITR used a dedicated primary (`lab17_pg`) plus fresh restore
  containers (`lab17_restore`, `lab17_restore2`).
- Load tests targeted a local Task API on an isolated `perf_load` database
  (50,000 seeded tasks), never production.
- Secrets (replication/rewind passwords, bearer token) were kept only in local
  files under a temp directory and are redacted from all committed evidence.

## Blockers / limitations recorded during execution

- Locust and k6 were not preinstalled; Locust was installed into an isolated
  temp venv and k6 was run from the `grafana/k6` container. Both were executed.
- k6 ran inside Docker and reached the host via `host.docker.internal`; the
  Windows `localhost` name adds ~200 ms connect overhead (IPv6 fallback), so the
  Locust run used `127.0.0.1`.
- The `pg_rewind` invocation reported `no rewind required`; the run verified rejoin/configuration but did not test divergent data-file reconciliation.
- The load generator, API server, PostgreSQL, and Redis shared one host
  (Docker Desktop). This violates the lesson's "generator on a separate
  machine" guidance and limits any throughput conclusion to this environment.
- Host memory percentage could not be captured reliably in the sampling loop;
  database/Redis container CPU and memory were captured instead.
