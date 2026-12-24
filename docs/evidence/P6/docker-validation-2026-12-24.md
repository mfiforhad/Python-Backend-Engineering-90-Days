# P6 asynchronous analytics — bounded Docker validation (2026-12-24)

## 1. Git commit SHA

- Runtime validation base: `44f1a72` (`Correct partial-record resume assertion`) on branch `docs/topic-based-curriculum-structure` (PR #2, draft).
- During validation, small fixes were committed separately:
  - `7b414ebfc1d9a4505f617532ad4844615c60d4f0` — `fix(p6): retry analytics services on Redis outages`
    - `parse_edge_event` now raises `TypeError` for non-object JSON; the shipper catches it.
    - Removed an unused local variable (Ruff `F841`).
    - Shipper and analytics worker catch `redis.exceptions.RedisError` and retry instead of crash-looping.
    - Windows-portable byte-offset fixture in `test_edge_log_shipper.py` plus a non-object test.
- Runtime scenarios A–F were exercised on `44f1a72` plus the pre-Docker shipper/test fixes (the container mounted the current `app/` working tree). The Redis outage graceful-retry change (`7b414eb`) was added **after** the memory-driven stop and was only host-tested (4 unit tests, Ruff, syntax), not re-run in Docker.

## 2. Docker and host environment

- Host: Windows, 7.71 GB visible RAM. Baseline available memory was roughly 546–843 MB; host CPU was roughly 33–57% idle-period baseline.
- Docker: Engine `29.8.2`, Compose `v5.5.1`, BuildKit `v0.33.1`; Docker VM allocation: 8 CPUs, 3,954,876,416 bytes RAM (~3.68 GiB).
- Before start: no running containers (36 existing containers, all stopped/exited), no P6 ports listening, existing unrelated volumes present including `p6-url-shortener_p6_pgdata`.
- Compose project name: `p6-validation-20261224` (unique). No existing project containers/volumes matched.
- Existing local image reused: `p6-url-shortener-api:latest` (created `2026-12-23T18:53:38Z`). Dependencies were unchanged since that build; current `app/` was bind-mounted read-only and import paths were verified inside a capped disposable container. **No local image build was executed** (the build CLI exposed only a memory cap, not a CPU cap).

## 3. Resource limits

A temporary Compose override was used; the repository Compose file itself has no resource limits. Sum of CPU limits: **1.90 cores**; sum of memory limits: **1,184 MiB (~1.16 GiB)**; max per container **384 MiB**.

| Service | CPUs | Memory limit |
|---|---:|---:|
| postgres | 0.40 | 384 MiB |
| redis | 0.15 | 96 MiB |
| api | 0.65 | 320 MiB |
| nginx | 0.20 | 64 MiB |
| analytics-shipper | 0.20 | 128 MiB |
| analytics-worker | 0.30 | 192 MiB |

All container runs and the one disposable `nginx -t` run used explicit `--cpus`/`--memory`; Compose starts used `--no-build --pull never --wait`.

## 4. Commands executed (key commands)

Pre-Docker host checks, from `capstones/p6-url-shortener`:

```bash
uv sync
uv run pytest -q tests/test_edge_log_shipper.py
uv run ruff check .
uv run python -m py_compile app/main.py app/analytics_worker.py app/edge_log_shipper.py tests/test_acceptance.py tests/test_edge_log_shipper.py
docker compose -p p6-validation-20261224 -f docker-compose.yml config --quiet
docker run --rm --pull=never --network none --memory 64m --cpus 0.25 \
  --add-host api:127.0.0.1 --tmpfs /var/log/nginx/p6 --tmpfs /var/cache/nginx/p6 \
  -v "<abs>/nginx/default.conf:/etc/nginx/conf.d/default.conf:ro" \
  nginx:1.27-alpine nginx -t
```

Docker runtime, using `-f docker-compose.yml -f <temp>/p6-validation-limits.yml`:

```bash
docker compose -p p6-validation-20261224 ... up -d --no-build --pull never --wait --wait-timeout 90 postgres redis
DATABASE_URL=... ADMIN_DATABASE_URL=... REDIS_URL=... uv run pytest -q
docker compose -p p6-validation-20261224 ... up -d --no-build --pull never --wait --wait-timeout 90
curl -sS -i -X POST http://127.0.0.1:8006/api/v1/links -H 'Content-Type: application/json' \
  -d '{"target_url":"https://93.184.216.34/docs?token=supersecret&user=bob","custom_code":"val2026"}'
curl -sS -o /dev/null -D - http://127.0.0.1:8006/val2026              # 302 MISS then HIT
curl -sS -o /dev/null -D - http://127.0.0.1:8006/nope9999             # 404
for i in $(seq 1 20); do curl -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8006/val2026; done
# State helper queried Redis stream/cursor and PostgreSQL click_events/link_stats.
docker compose ... stop analytics-shipper                               # crash-window simulation
# Manual deterministic XADD of the exact accepted log event without advancing cursor.
docker compose ... start analytics-shipper                              # replay
# Partial log line appended via docker exec ... sh -c 'cat >> /var/log/nginx/p6/clicks.jsonl'
# Redis outage:
docker compose ... stop -t 5 redis
# two cached 302 HIT requests
docker compose ... start redis
docker compose ... down --timeout 5
docker volume rm p6-validation-20261224_p6_edge_logs p6-validation-20261224_p6_pgdata
```

## 5. Test results

| Check | Verdict | Evidence |
|---|---|---|
| New shipper unit tests (initial) | FAIL then fixed | 1 failed, 2 passed on Windows: test expected LF byte offset but `Path.write_text` produced CRLF. Fixture switched to explicit bytes; no acceptance criterion changed. |
| New shipper unit tests (after fixes) | PASS | `4 passed` (3 original + non-object case). |
| Existing P6 test suite | PASS | `10 passed, 1 warning in 19.73s` against bounded Postgres/Redis on base runtime tree. |
| Ruff | FAIL then fixed | Initially 2 errors (`TRY004`, unused `start`); fixed; `All checks passed!`. |
| Python syntax (`py_compile`) | PASS | Exit 0. |
| Compose configuration | PASS | `docker compose ... config --quiet` exit 0; limits rendered. |
| Nginx config (disposable capped container) | PASS | `nginx: configuration file /etc/nginx/nginx.conf test is successful` (exit 0). |

## 6. Runtime scenarios and event reconciliation

### A. Basic functionality — PASS

- Stack started: PostgreSQL, Redis, API healthy; nginx, shipper, worker running. Only Postgres/Redis/API define Compose healthchecks; the other three have none.
- `POST /api/v1/links` returned `201` with code `val2026`.
- First redirect: `302`, `location: https://93.184.216.34/docs?token=supersecret&user=bob`, `X-Cache-Status: MISS`, `cache-control: public, max-age=30`.
- Second redirect: `302`, `X-Cache-Status: HIT`.
- Invalid code `/nope9999`: `404` and produced no click event.
- After drain: 2 `click_events`, 2 `link_stats.clicks`, 2 unique IDs, pending 0, stream length 2, cursor offset 174 = log bytes 174.

### B. Controlled 20-redirect batch — PASS

- 20/20 serial redirects returned `302`.
- Stream length grew 2 → 22; `click_events` 2 → 22; `link_stats.clicks` 2 → 22; unique event IDs 22; pending 0; lag 0; cursor offset 1914 = log bytes 1914.
- `GET /api/v1/links/val2026/stats` reported `{"clicks":22,"pending_click_events":0,"stream_length":22}`.

### C. Crash/replay window — PASS via deterministic crash-state injection (live mid-instruction kill NOT TESTED)

Method: with shipper stopped, one redirect was generated (`302`), producing log line event ID `db36ac51f9a8a147f9e64212def24b62` (bytes 1914 → 2001). The cursor remained at 1914. That exact event was manually `XADD`ed (`1798079715379-0`) to simulate "Redis accepted the event, cursor not persisted", then the shipper was restarted.

- Before restart: stream 23, DB 23, cursor still 1914, injected event materialized once.
- After shipper restart: cursor advanced to 2001; stream had **two** entries for the same event ID (`1798079715379-0`, `1798079731615-0`); PostgreSQL had **1** row for that event ID; total DB count stayed 23 and `link_stats.clicks` stayed 23.
- Exact DB event ID (uuid formatting): `db36ac51-f9a8-a147-f9e6-4212def24b62`.
- Limitation: this did not kill the process between real `XADD` and `SET`; it reproduced the exact crash-consistent persistent state instead.

### D. Partial log record — PASS

- Partial record appended without newline: `{"event_id":"11111111-2222-3333-4444-555555555555","code":"val2026"`.
- File grew 2001 → 2068 bytes, but cursor stayed **2001**, stream stayed 24, DB stayed 23.
- After completing with `,"at":"1798100099.999"}` + newline: file 2092 bytes, cursor 2092 (= EOF), stream 25, DB 24, `link_stats.clicks` 24; partial event has 1 DB row.

### E. Redis outage and recovery — PASS for integrity/recovery on base tree; defect found and fixed post-stop

Baseline before outage: log 2266 bytes / 26 lines; cursor 2266; stream 27; DB `click_events` 26; clicks 26.

- Stopped Redis for a short window; two cached redirects returned `302` with `X-Cache-Status: HIT`; log grew to 2440 bytes / 28 lines.
- During outage shipper and worker raised uncaught `redis.exceptions.ConnectionError` and relied on Docker restart; by recovery shipper restart count was 5 and worker 3. API briefly unhealthy but no API restarts.
- After Redis restart: cursor 2440 (= EOF); stream 29 (+2); `click_events` 28 (+2); `link_stats.clicks` 28; pending 0; lag 0. Both queued events were eventually processed without loss or duplication.
- Post-stop fix `7b414eb` catches `RedisError` in both loops. Its graceful-retry runtime behaviour was **NOT TESTED** because validation was stopped for host memory safety (see §10).

### F. Privacy — PASS

Actual generated log records inspected. Sample lines:

```json
{"event_id":"f8d533464f761c2e77d151efca1856ef","code":"val2026","at":"1798079629.774"}
{"event_id":"43127e3a67c615b2d3d85c7e363056b7","code":"val2026","at":"1798079629.862"}
```

Only `event_id`, `code`, `at` are present. No destination URL, query string, authorization header, cookie, credentials, or client IP appeared.

## 7. Resource usage observations

- Peak container memory observed (separate snapshots): postgres 82.68 MiB / 384 MiB, api 76.55 / 320, worker 60.45 / 192, shipper 21.36 / 128, nginx 9.38 / 64, redis 14.11 / 96. Sum of per-container observed peaks ≈ 264.5 MiB, well under the 2 GiB project cap and 1 GiB per-container cap.
- Container CPU snapshots stayed low (max seen: api ~11.5%, postgres ~6.6%, redis ~9.1%, shipper ~2.4%, worker ~1.8%, nginx 0%) with the project cap at 1.90 cores.
- Host CPU peaked at 81.7% in one sample around Redis recovery, but did not remain >85% for 30 seconds; subsequent samples were 31–64%.
- **Safety stop:** host available memory dropped to **202 MB** after the outage/recovery work (after a failed concurrent-suite attempt while the live worker was running). This crossed the critical-low threshold, so the validation project was stopped immediately. Post-cleanup available memory recovered to ~406 MB.
- Docker runtime scenario window was short (first link creation `02:33:49Z`; teardown completed before `02:43:50Z`).

## 8. Cleanup confirmation — PASS

- `docker compose ... down --timeout 5` exited 0; all six project containers removed; project network `p6-shortener-net` removed.
- The two volumes created exclusively by this run (`p6-validation-20261224_p6_pgdata`, `p6-validation-20261224_p6_edge_logs`) were removed by exact name.
- No `p6-validation-20261224` containers, volumes, or network remain.
- Existing `p6-url-shortener_p6_pgdata` volume still present. Unrelated containers remain (36 total, all stopped; e.g. `p6-k6-load`, `p4-saas-nginx-1`, `p7-prom-alert` still present).
- No P6 process or container is running.

## 9. Failed, skipped, and unverified checks

- **Resolved during validation:** Windows CRLF unit-test offset failure; Ruff `TRY004`/`F841`; Redis outage crash-loop defect.
- **NOT TESTED (runtime):** post-fix (`7b414eb`) graceful `RedisError` retry in Docker; blocked by the memory-safety stop.
- **NOT TESTED (runtime):** live process kill exactly between `XADD` and cursor `SET`; deterministically simulated instead.
- **NOT TESTED (runtime):** file rotation/new-inode in Docker (unit test only); malformed *complete* log record poison handling; malformed Redis stream event handling (worker has no dead-letter path); production log-rotation draining procedure.
- **NOT TESTED:** local image rebuild (avoided to respect the no-unrestricted-build rule); CI workflow image build must cover this.
- **Discarded invalid attempt:** a post-fix full-suite host pytest run was accidentally attempted while the live analytics worker shared the same Redis stream. The worker stole test events; the command timed out and was terminated. It is not a code verdict; the authoritative full-suite result remains the earlier `10 passed`.
- **NOT TESTED intentionally:** Locust/k6/stress/pgbench/10K-RPS load. The prior 10K-RPS acceptance remains **FAIL**; P6 acceptance remains withheld. No load threshold or prior evidence was modified.
- **Gap:** `nginx`, `analytics-shipper`, and `analytics-worker` have no Compose healthchecks (`health=none` observed); only postgres/redis/api are healthchecked.
