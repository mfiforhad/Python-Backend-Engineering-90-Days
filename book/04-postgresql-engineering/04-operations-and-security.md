# 04/04 — Operations and Security

> **You are here:** [04 overview](README.md) → [03 Transactions and concurrency](03-transactions-and-concurrency.md) → **04 Operations and security**

Correct and fast is not enough. A production database must also stay healthy, survive failures, and limit the damage of a bug. This file covers the small set of operational queries and security boundaries you will actually use.

## What you will build

- Operational queries for sessions, slow statements, table activity, cache hit ratio, and transaction ID age.
- A backup and a tested restore.
- Online bloat removal with PostgreSQL 19 `REPACK (CONCURRENTLY)`.
- Least-privilege roles and a row-level security policy.
- The rules for pooling, timeouts, TLS, and SQL injection defense.

## Why it matters

Operations and security fail quietly. A table bloats for months, transaction IDs creep toward wraparound, a backup has never been restored, and the application connects as a superuser with no row-level security. None of those break a demo. All of them break production.

Three analogies:

- **A backup is an emergency plan.** It is only real if you have rehearsed it.
- **Least privilege is a key ring with only the keys a person needs.** The application should not hold the master key.
- **Row-level security is a building where each tenant can open only its own floor.** Even a bug in one query cannot read another tenant's rows.

## New terms

| Term | Meaning |
|---|---|
| **Role** | A database user or group. Roles own privileges. |
| **Least privilege** | Give each role only the permissions it needs. |
| **RLS** | Row-level security. PostgreSQL filters rows by policy. |
| **`pg_stat_activity`** | Live view of sessions and queries. |
| **`pg_stat_statements`** | Aggregated query performance statistics. Requires configuration. |
| **Connection pool** | A small set of reusable database connections shared by many requests. |
| **Bloat** | Space used by dead rows or old index entries that has not been reclaimed. |
| **WAL** | Write-ahead log. PostgreSQL writes changes there before changing data files. |
| **PITR** | Point-in-time recovery. Restore a base backup and replay WAL to a target time. |
| **RPO** | Recovery point objective. How much data you can afford to lose. |
| **RTO** | Recovery time objective. How long recovery may take. |
| **`statement_timeout`** | Maximum time a single statement may run before PostgreSQL cancels it. |
| **`pg_hba.conf`** | PostgreSQL host-based authentication configuration. |
| **`REPACK`** | PostgreSQL 19 online table/index rewrite; the concurrent form avoids a long `ACCESS EXCLUSIVE` lock. |
| **Autovacuum** | Background process that runs `VACUUM` and `ANALYZE` automatically. |

## Before you start

The lab from [00 Mental model and lab](00-mental-model-and-lab.md) must exist, and you should have run the role-independent parts of [01](01-data-types-and-advanced-sql.md) and [02](02-indexes-and-query-plans.md) so the tables and indexes are present.

SQL blocks run at the `psql` prompt (**RUN IN: psql**). Connect as the lab owner first:

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

> **Warning:** These commands create roles, take backups, and can change visibility. Run them on the lab database only.

---

## Part I — Operations

You do not need to be a database administrator to operate PostgreSQL well. You need a small set of queries and habits.

### I1. What to monitor

At minimum:

- Active connections and connection saturation.
- Long-running queries.
- Locks and blocked queries.
- Cache hit ratio.
- Disk usage for data, WAL, and backups.
- Autovacuum activity and dead tuples.
- Replication lag, if you have replicas.
- Error rate and slow query count.

> **Analogy:** Monitoring is the dashboard in a car. You do not stare at it instead of driving, but you check speed, fuel, and warning lights before a breakdown.

### I2. `pg_stat_activity`

See current sessions.

**RUN IN: psql**

```sql
SELECT pid,
       usename,
       state,
       wait_event_type,
       wait_event,
       now() - query_start AS query_age,
       left(query, 80) AS query
FROM pg_stat_activity
WHERE datname = current_database()
ORDER BY query_age DESC NULLS LAST
LIMIT 10;
```

Important states:

- `active`: running a query.
- `idle`: connected, not running anything.
- `idle in transaction`: inside a transaction but not running a query. This is often a bug.
- `idle in transaction (aborted)`: a failed transaction that was not rolled back.

Cancel a query.

**RUN IN: psql**

```sql
SELECT pg_cancel_backend(pid);
```

Terminate a connection.

**RUN IN: psql**

```sql
SELECT pg_terminate_backend(pid);
```

`pg_cancel_backend` is gentler. `pg_terminate_backend` closes the connection and should be used carefully.

### I3. `pg_stat_statements`

`pg_stat_statements` aggregates query performance. It requires `shared_preload_libraries` and a restart.

> **Analogy:** `pg_stat_statements` is an itemized receipt for your database. It groups thousands of purchases into “this query cost the most,” so you know where the money went.

For Docker Compose, add this to the `db` service:

**FILE: compose.yaml**

```yaml
services:
  db:
    image: postgres:19
    command:
      - postgres
      - -c
      - shared_preload_libraries=pg_stat_statements
```

Then restart.

**RUN IN: Any shell**

```bash
docker compose up -d db
```

Create the extension.

**RUN IN: psql**

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

Find the queries that consume the most time.

**RUN IN: psql**

```sql
SELECT calls,
       round(total_exec_time::numeric, 2) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       rows,
       left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

Expected output shape:

```text
 calls | total_ms | mean_ms |  rows  |                     query
-------+----------+---------+--------+-----------------------------------------------
     2 |   694.93 |  347.46 |      1 | CREATE EXTENSION IF NOT EXISTS pg_stat_st...
     1 |     2.70 |    2.70 |      1 | SELECT calls, round(total_exec_time::numer...
     1 |     0.02 |    0.02 |      1 | SHOW shared_preload_libraries
(3 rows)
```

Your queries will be different. The point is to sort by `total_exec_time`, not by a single slow run.

On PostgreSQL 12 and older, the columns are named `total_time` and `mean_time` instead of `total_exec_time` and `mean_exec_time`.

Reset statistics after a deployment or before a benchmark.

**RUN IN: psql**

```sql
SELECT pg_stat_statements_reset();
```

`pg_stat_statements` adds some overhead. It is usually worth it.

### I4. Table and index statistics

Table activity:

**RUN IN: psql**

```sql
SELECT relname,
       seq_scan,
       idx_scan,
       n_live_tup,
       n_dead_tup,
       last_autovacuum,
       last_autoanalyze
FROM pg_stat_user_tables
WHERE relname = 'tasks';
```

Expected output shape:

```text
 relname | seq_scan | idx_scan | n_live_tup | n_dead_tup | last_autovacuum | last_autoanalyze
---------+----------+----------+------------+------------+-----------------+------------------
 tasks   |       29 |       24 |     100005 |          5 |                 |
(1 row)
```

I/O activity:

**RUN IN: psql**

```sql
SELECT relname,
       heap_blks_read,
       heap_blks_hit,
       idx_blks_read,
       idx_blks_hit
FROM pg_statio_user_tables
WHERE relname = 'tasks';
```

Expected output shape:

```text
 relname | heap_blks_read | heap_blks_hit | idx_blks_read | idx_blks_hit
---------+----------------+---------------+---------------+--------------
 tasks   |           2227 |        353459 |           537 |       731048
(1 row)
```

A high `seq_scan` count on a large table is a hint, not proof. It may be a legitimate reporting query. Pair it with `EXPLAIN`.

Cache hit ratio for the database.

**RUN IN: psql**

```sql
SELECT datname,
       blks_read,
       blks_hit,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 2) AS cache_hit_pct
FROM pg_stat_database
WHERE datname = current_database();
```

Expected output shape:

```text
  datname   | blks_read | blks_hit | cache_hit_pct
------------+-----------+----------+---------------
 taskapi    |      3493 |  1766127 |         99.80
(1 row)
```

A high cache hit ratio is good, but it does not prove queries are fast. A bad plan can hit the cache and still do too much work.

### I5. VACUUM, ANALYZE, and bloat

`VACUUM` reclaims dead tuples. `ANALYZE` refreshes statistics.

> **Analogy:** `VACUUM` is the janitor clearing old furniture; `ANALYZE` is the inspector updating the floor plan. Skip either and the planner starts giving directions to rooms that no longer exist.

**RUN IN: psql**

```sql
VACUUM (ANALYZE) tasks;
```

Expected output:

```text
VACUUM
```

`VACUUM` does not shrink the table file. It marks space as reusable. `VACUUM FULL` rewrites the table and takes an `ACCESS EXCLUSIVE` lock. Do not run `VACUUM FULL` on a busy production table without a plan.

`REINDEX` rebuilds an index.

**RUN IN: psql**

```sql
REINDEX INDEX CONCURRENTLY tasks_status_created_idx;
```

Expected output:

```text
REINDEX
```

PostgreSQL 19 adds `REPACK`, which replaces `VACUUM FULL` and `CLUSTER` for reclaiming space. The concurrent form keeps the table readable and writable for most of the rewrite:

**RUN IN: psql**

```sql
REPACK (CONCURRENTLY) tasks;
```

`EXPECTED:` `REPACK`. The table needs a primary key or an index-based replica identity, and the command cannot run inside a transaction block. It also needs free disk for a second copy of the table and its indexes. The final file swap takes a brief `ACCESS EXCLUSIVE` lock, and the operation is not MVCC-safe for snapshots taken before it started. On PostgreSQL 18 and earlier, use the `pg_repack` extension instead.

Autovacuum runs automatically. For a large table, tune it per table.

**RUN IN: psql**

```sql
ALTER TABLE tasks SET (autovacuum_vacuum_scale_factor = 0.02);
```

Monitor transaction ID age.

**RUN IN: psql**

```sql
SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY age(datfrozenxid) DESC
LIMIT 5;
```

Expected output shape:

```text
  datname  | xid_age
-----------+---------
 postgres  |     459
 template1 |     459
 template0 |     459
 taskapi   |     459
(4 rows)
```

If `xid_age` approaches the wraparound limit (about 2 billion), PostgreSQL will force aggressive vacuuming. Do not ignore warnings.

Bloat is dead space that has not been reclaimed. Exact measurement needs the `pgstattuple` extension, but `n_dead_tup` and table size trends are enough to start.

### I6. Configuration that matters

| Setting | What it does | Starting point |
|---|---|---|
| `shared_buffers` | PostgreSQL's own cache. | About 25% of RAM. |
| `effective_cache_size` | Planner's estimate of OS + PostgreSQL cache. | About 50–75% of RAM. |
| `work_mem` | Memory per sort or hash operation. | 4–16 MB; tune per query. |
| `maintenance_work_mem` | Memory for vacuum and index builds. | 64–256 MB. |
| `max_connections` | Maximum client connections. | Keep modest; use a pooler. |
| `random_page_cost` | Planner cost for a random page read. | 1.1 on SSD; 4 on spinning disk. |
| `effective_io_concurrency` | Expected parallel I/O. | 200 on SSD; 2 on spinning disk. |
| `wal_level` | WAL detail. | `replica` for replication/PITR. |
| `synchronous_commit` | Wait for WAL flush on commit. | `on`; `off` risks losing recent commits. |
| `statement_timeout` | Cancel long statements. | 5s for web roles; higher for analytics. |
| `idle_in_transaction_session_timeout` | Kill idle transactions. | 30s–5min. |
| `log_min_duration_statement` | Log slow statements. | 500ms–1s to start. |

Do not copy a tuning guide blindly. Use `pgtune` as a starting point, then measure with `EXPLAIN`, `pg_stat_statements`, and real load.

### I7. Connection pooling

Opening a PostgreSQL connection is expensive. A pool keeps a small number of connections open and reuses them.

> **Analogy:** A connection pool is a taxi stand. Reusing a waiting cab is cheaper than calling a new one for every passenger, but the stand has a finite number of spaces.

Without a pool, each request opens a connection. Under load, you hit `max_connections`, memory pressure, and context-switch overhead.

Use:

- A pool in the application (SQLAlchemy's `QueuePool` or `AsyncAdaptedQueuePool`).
- PgBouncer in front of PostgreSQL when many app instances connect.
- A modest pool size per instance.

PgBouncer modes:

- **Session**: one server connection per client session. Safest, least efficient.
- **Transaction**: one server connection per transaction. Good for most web apps.
- **Statement**: one server connection per statement. Rarely appropriate.

Transaction mode has caveats:

- Session-level `SET` can leak to another client. Use `SET LOCAL` inside a transaction.
- Prepared statements may need configuration.
- Advisory session locks do not work as expected.
- `LISTEN`/`NOTIFY` is not supported across transactions.

Size the pool from the database side:

```text
pool_size_per_instance * number_of_instances + admin_connections < max_connections
```

Start small. More connections do not mean more throughput.

### I8. Backups and restore

A backup you have never restored is not a backup.

> **Analogy:** An untested backup is a spare key you have never tried in the lock. It looks reassuring in the drawer, but you do not know it works until the door is closed.

Logical backup with `pg_dump`.

**RUN IN: Any shell**

```bash
docker compose exec db pg_dump -U app -d taskapi -Fc -f /tmp/taskapi.dump
docker compose cp db:/tmp/taskapi.dump ./taskapi.dump
```

The `-Fc` format is compressed and supports selective restore with `pg_restore`.

Restore into a scratch database.

**RUN IN: Any shell**

```bash
docker compose exec db createdb -U app taskapi_restore
docker compose exec db pg_restore -U app -d taskapi_restore /tmp/taskapi.dump
docker compose exec db psql -U app -d taskapi_restore -c "SELECT count(*) FROM tasks;"
```

Expected output:

```text
  count
--------
 100005
(1 row)
```

Back up roles and global objects separately.

**RUN IN: Any shell**

```bash
docker compose exec db pg_dumpall -U app --globals-only > roles.sql
```

`pg_dump` is logical: it exports SQL/Custom-format data. It does not back up the WAL stream. For point-in-time recovery, use a physical base backup plus WAL archiving.

Physical backup and PITR:

- Set `wal_level = replica`.
- Set `archive_mode = on`.
- Set `archive_command` to copy WAL files to durable storage.
- Take a base backup with `pg_basebackup`.
- Restore the base backup and replay WAL to the target time.
- Test the restore regularly.

Backup rules:

- Keep at least three copies.
- Keep one copy off-site.
- Encrypt backups at rest and in transit.
- Restrict who can restore.
- Test restore time, not just backup success.
- Document the recovery point objective (RPO) and recovery time objective (RTO).

### Checkpoint I

You can:

- Find active and blocked sessions.
- Find the most time-consuming queries with `pg_stat_statements`.
- Check table and index activity.
- Run `VACUUM (ANALYZE)`.
- Take a `pg_dump` backup and restore it into a scratch database.
- Explain why a backup must be tested.

---

## Part J — Security and multi-tenancy

Security is not a feature you add at the end. It is a set of boundaries.

### J1. Roles and least privilege

Use separate roles:

| Role | Purpose | Permissions |
|---|---|---|
| `app_rw` | Application runtime. | `SELECT`, `INSERT`, `UPDATE`, `DELETE` on app tables. No DDL. |
| `app_migrator` | Migrations. | DDL on the schema. Used only during deploy. |
| `analytics_reader` | Reporting. | `SELECT` only. |
| `backup_role` | Backups. | `SELECT` and replication permissions as needed. |

> **Analogy:** Roles are hotel keycards. The runtime card opens guest rooms, the migration card opens the maintenance closet, and the reporting card only reads the lobby directory.

Create an application role. Run the `CREATE ROLE` line once; if the role already exists, skip it. The `GRANT` lines are safe to repeat.

**RUN IN: psql**

```sql
CREATE ROLE app_rw LOGIN PASSWORD 'app_rw_dev_password';
GRANT CONNECT ON DATABASE taskapi TO app_rw;
GRANT USAGE ON SCHEMA public TO app_rw;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_rw;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_rw;
```

Test that it can read and write.

**RUN IN: Any shell**

```bash
docker compose exec -e PGPASSWORD=app_rw_dev_password db psql -U app_rw -d taskapi -c "SELECT count(*) FROM tasks;"
```

Expected output:

```text
  count
--------
 100005
(1 row)
```

Test that it cannot create tables. This command connects as `app_rw`.

**RUN IN: Any shell**

```bash
docker compose exec -e PGPASSWORD=app_rw_dev_password db psql -U app_rw -d taskapi -c "CREATE TABLE should_fail (id int);"
```

Expected error:

```text
ERROR:  permission denied for schema public
```

Create a read-only role. Again, run `CREATE ROLE` only if the role does not exist.

**RUN IN: psql**

```sql
CREATE ROLE analytics_reader LOGIN PASSWORD 'analytics_dev_password';
GRANT CONNECT ON DATABASE taskapi TO analytics_reader;
GRANT USAGE ON SCHEMA public TO analytics_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
```

Test that writes fail. This command connects as `analytics_reader`.

**RUN IN: Any shell**

```bash
docker compose exec -e PGPASSWORD=analytics_dev_password db psql -U analytics_reader -d taskapi -c "DELETE FROM tasks WHERE id = 'c0000002-0000-4000-8000-000000000002';"
```

Expected error:

```text
ERROR:  permission denied for table tasks
```

Make future tables readable by the analytics role.

**RUN IN: psql**

```sql
ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT ON TABLES TO analytics_reader;
```

Revoke public schema creation from everyone.

**RUN IN: psql**

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
```

Since PostgreSQL 15 (including the PostgreSQL 19 baseline), the `public` schema is already safer by default, but the explicit revoke documents the intent.

### J2. Row-level security

RLS lets PostgreSQL filter rows by policy. It is a defense-in-depth layer for multi-tenant data.

> **Analogy:** RLS is the mailroom in an apartment building. Every tenant can use the same address, but the clerk only hands over envelopes with that tenant's unit number.

Enable it.

**RUN IN: psql**

```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tasks_tenant_isolation ON tasks;

CREATE POLICY tasks_tenant_isolation ON tasks
USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
```

Set the tenant for the transaction.

**RUN IN: psql**

```sql
BEGIN;
SET LOCAL app.tenant_id = '99999999-9999-4999-8999-999999999999';
SELECT count(*) AS tenant_a FROM tasks;
COMMIT;
```

Test as a non-superuser role. In the Docker development setup, the `app` user is a superuser, and **superusers bypass RLS**. That is a common trap.

Use `analytics_reader`.

**RUN IN: Any shell**

```bash
docker compose exec -e PGPASSWORD=analytics_dev_password db psql -U analytics_reader -d taskapi
```

Run these in the same interactive `psql` session. A session-level `SET` lasts until you disconnect.

**RUN IN: psql**

```sql
SET app.tenant_id = '99999999-9999-4999-8999-999999999999';
SELECT count(*) AS tenant_a FROM tasks;

SET app.tenant_id = '88888888-8888-4888-8888-888888888888';
SELECT count(*) AS tenant_b FROM tasks;
```

Expected output:

```text
 tenant_a
----------
    50004
(1 row)

 tenant_b
----------
    50001
(1 row)
```

The counts differ because the five chapter 03 tasks are not split evenly. The point is that each tenant sees only its rows.

Without a tenant setting, open a new `psql` session. Quit the current session with `\q`, reconnect as `analytics_reader`, and run:

**RUN IN: psql (new session)**

```sql
SELECT current_setting('app.tenant_id', true) AS tenant,
       count(*) AS no_tenant
FROM tasks;
```

Expected output:

```text
 tenant | no_tenant
--------+-----------
        |         0
(1 row)
```

`current_setting('app.tenant_id', true)` returns `NULL` when the setting is missing, so no rows match. Do not use `RESET` in the same session to demonstrate this: `RESET` sets a custom setting to an empty string, and the `::uuid` cast then fails.

RLS rules:

- Superusers and roles with `BYPASSRLS` bypass policies.
- Table owners bypass RLS unless you use `ALTER TABLE ... FORCE ROW LEVEL SECURITY`.
- `USING` filters rows for `SELECT`, `UPDATE`, and `DELETE`.
- `WITH CHECK` validates rows for `INSERT` and `UPDATE`.
- Use `SET LOCAL` inside a transaction. A session-level `SET` can leak to the next request when a connection is reused by a pool.
- Index `tenant_id` so the policy does not turn every query into a scan.
- Test with the same role the application uses, not as a superuser.

Add the tenant index.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_tenant_id_idx ON tasks (tenant_id);
```

`WITH CHECK` is what rejects a row for another tenant on `INSERT` or `UPDATE`. If the role has `INSERT` permission and tries to write a row for a different tenant, PostgreSQL returns:

```text
ERROR:  new row violates row-level security policy for table "tasks"
```

Clean up the lab policy when you are done.

**RUN IN: psql**

```sql
ALTER TABLE tasks DISABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tasks_tenant_isolation ON tasks;
```

### J3. SQL injection

SQL injection happens when user input becomes SQL code.

Never build SQL with string concatenation:

```python
# Do not do this.
query = f"SELECT * FROM users WHERE email = '{email}'"
```

Use parameters.

**RUN IN: psql**

```sql
PREPARE find_task (uuid) AS
SELECT id, title FROM tasks WHERE id = $1;

EXECUTE find_task('c0000001-0000-4000-8000-000000000001');
```

Expected output:

```text
                  id                  |         title
--------------------------------------+------------------------
 c0000001-0000-4000-8000-000000000001 | Draft launch checklist
(1 row)
```

The `$1` placeholder is sent separately from the SQL text. The driver treats it as data, not code.

Rules:

- Use parameterized queries in application code.
- Do not trust ORMs to protect raw SQL you write yourself.
- Use `quote_ident()` for identifiers, not for values.
- Use least privilege so a successful injection has less to steal.
- Do not log secrets, tokens, or full connection strings.
- Validate input at the boundary, but keep database constraints as the final guard.

### J4. TLS and network exposure

In production:

- Enable TLS on PostgreSQL.
- Use `sslmode=verify-full` in the application.
- Do not expose port `5432` to the public internet.
- Restrict `pg_hba.conf` to the app network.
- Use `scram-sha-256` password authentication.
- Rotate credentials.
- Put secrets in a secret manager, not in Git.

A local Docker database on `localhost` is fine for development. It is not a production security model.

### J5. Auditing and retention

Log:

- DDL changes.
- Failed logins.
- Slow queries.
- Permission changes.
- Backups and restores.

Optional tools:

- `pgaudit` for detailed audit logs.
- `log_statement = 'ddl'` for schema changes.
- `log_min_duration_statement = '500ms'` for slow queries.

Retain logs long enough to investigate an incident, but not forever. Know your privacy and compliance requirements.

### Checkpoint J

You can:

- Create an application role and a read-only role.
- Prove that the read-only role cannot write.
- Enable RLS and test it as a non-superuser.
- Explain why a superuser bypasses RLS.
- Use `SET LOCAL` instead of `SET` for tenant context.
- Explain parameterized queries.

---

## What just happened

You made the database operable and harder to abuse:

- You learned which signals to monitor.
- You used `pg_stat_activity` and `pg_stat_statements` to find slow and blocked work.
- You checked table activity, cache hit ratio, and transaction ID age.
- You ran `VACUUM (ANALYZE)` and tuned autovacuum for a large table.
- You learned the configuration knobs that matter, without copying a tuning guide.
- You sized a connection pool from the database side.
- You took a `pg_dump` backup and restored it.
- You created least-privilege roles and proved their limits.
- You enabled RLS and tested it as a non-superuser.
- You used parameterized queries and learned the production network rules.

## Production considerations

- A backup is not a backup until a restore is tested. Automate restore drills and point-in-time recovery.
- Monitor transaction ID age, bloat, replication lag, connection saturation, disk, and long-running transactions.
- Tune autovacuum per table. Do not disable it globally to avoid a busy-table problem.
- Use a connection pooler and cap connections from the database side, not only the application side.
- Run major upgrades with `pg_upgrade` or logical replication, and test extensions such as `pgaudit` and `btree_gist`.
- Keep `pg_stat_statements`, sampled `auto_explain`, and a log budget. Logs are part of the system, not an afterthought.
- Practice failover and role changes before an incident.

## Security notes

- Use separate roles for schema ownership, migrations, application writes, read-only access, and analytics.
- Enable RLS for multi-tenant data, force it for table owners, and test as a non-superuser.
- Rotate credentials, use `scram-sha-256`, require TLS for remote connections, and restrict `pg_hba.conf`.
- Use `pgaudit` for compliance-sensitive workloads and protect the logs from tampering.
- Patch PostgreSQL and extensions promptly. Subscribe to security announcements.
- Defend against SQL injection with parameterized queries, least privilege, and no dynamic SQL built from user input.
- Treat `SECURITY DEFINER` functions, extensions, and superuser access as privileged code paths.

## Common errors

### 1. `permission denied for table tasks`

```text
ERROR:  permission denied for table tasks
```

**Cause:** The role lacks the required privilege.

**Fix:** `GRANT SELECT, INSERT, UPDATE, DELETE ON tasks TO app_rw;` and check `\dp tasks`.

### 2. `new row violates row-level security policy`

```text
ERROR:  new row violates row-level security policy for table "tasks"
```

**Cause:** The inserted or updated row does not satisfy the RLS `WITH CHECK` policy.

**Fix:** Set the tenant with `SET LOCAL app.tenant_id = ...` inside the transaction. Verify the row's `tenant_id`.

### 3. `VACUUM cannot run inside a transaction block`

```text
ERROR:  VACUUM cannot run inside a transaction block
```

**Cause:** You ran `VACUUM` inside `BEGIN`.

**Fix:** Run `VACUUM` as a standalone command.

### 4. `too many connections`

```text
FATAL:  sorry, too many clients already
```

**Cause:** The application opened more connections than `max_connections`.

**Fix:** Use a connection pool, reduce per-instance pool size, or add PgBouncer.

### 5. `pg_stat_statements must be loaded via shared_preload_libraries`

```text
ERROR:  pg_stat_statements must be loaded via "shared_preload_libraries"
```

**Cause:** The extension is installed but not preloaded.

**Fix:** Add `shared_preload_libraries=pg_stat_statements`, restart PostgreSQL, then `CREATE EXTENSION`.

### 6. `canceling statement due to user request`

```text
ERROR:  canceling statement due to user request
```

**Cause:** Someone ran `pg_cancel_backend(pid)`.

**Fix:** This is expected when cancelling a runaway query. Investigate why the query was cancelled.

### More errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `canceling statement due to statement timeout` | Query exceeded `statement_timeout` | Optimize query, add index, or raise timeout for specific role |
| `canceling statement due to lock timeout` | Waited longer than `lock_timeout` | Find blocker with `pg_blocking_pids`; shorten transaction |
| `canceling statement due to idle_in_transaction_session_timeout` | Session idle in transaction too long | Fix application to not leave transactions open; set timeout |
| `ERROR:  deadlock detected` on DDL | Migration blocked by long query | Use `CREATE INDEX CONCURRENTLY`; set `lock_timeout`; use `pg_repack` |
| `could not obtain lock` on DDL | `ACCESS EXCLUSIVE` blocked by readers/writers | Use `SET lock_timeout = '2s'`; schedule maintenance window |
| Backup restore fails with missing roles/extensions | `pg_dump` does not include globals by default | Use `pg_dumpall --globals-only` and restore globals first |
| `SSL connection has been closed unexpectedly` | TLS misconfiguration or cert mismatch | Verify `sslmode`, server cert, CA; check `pg_hba.conf` |

## Practice

Do the exercises before opening any hint. Use the lab database.

### Exercise 1 — Create a read-only role

Create `analytics_reader`, grant `SELECT`, and prove that `DELETE` fails.

<details>
<summary>Hint 1 — direction</summary>

A role needs `CONNECT` on the database, `USAGE` on the schema, and `SELECT` on the tables.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Connect as the new role and run a `DELETE`. You want `permission denied`, not a successful delete.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
CREATE ROLE analytics_reader LOGIN PASSWORD 'analytics_dev_password';
GRANT CONNECT ON DATABASE taskapi TO analytics_reader;
GRANT USAGE ON SCHEMA public TO analytics_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
```

Connect:

**RUN IN: Any shell**

```bash
docker compose exec -e PGPASSWORD=analytics_dev_password db psql -U analytics_reader -d taskapi
```

Read:

**RUN IN: psql**

```sql
SELECT count(*) FROM tasks;
```

Delete:

**RUN IN: psql**

```sql
DELETE FROM tasks WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Expected error:

```text
ERROR:  permission denied for table tasks
```

</details>

### Exercise 2 — Add RLS for tenants

Enable RLS on `tasks`, add a policy for `tenant_id`, and test as `analytics_reader` with two different tenants.

<details>
<summary>Hint 1 — direction</summary>

The policy compares `tenant_id` to a session setting. Use `current_setting('app.tenant_id', true)`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Enable RLS, create a policy with both `USING` and `WITH CHECK`, then `SET app.tenant_id` as the non-superuser role.

</details>

<details>
<summary>Solution</summary>

As the owner:

**RUN IN: psql**

```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tasks_tenant_isolation ON tasks;

CREATE POLICY tasks_tenant_isolation ON tasks
USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE INDEX IF NOT EXISTS tasks_tenant_id_idx ON tasks (tenant_id);
```

As `analytics_reader`:

**RUN IN: psql**

```sql
SET app.tenant_id = '99999999-9999-4999-8999-999999999999';
SELECT count(*) FROM tasks;

SET app.tenant_id = '88888888-8888-4888-8888-888888888888';
SELECT count(*) FROM tasks;
```

Each count is about half the table. In a fresh session with no setting, the count is `0`. Do not use `RESET` in the same session: it sets the custom value to an empty string, and the `::uuid` cast fails.

Remember: superusers bypass RLS. Test with a non-superuser role.

</details>

### Exercise 3 — Back up and restore

Take a custom-format backup of `taskapi`, restore it into `taskapi_restore`, and verify the task count.

<details>
<summary>Hint 1 — direction</summary>

Use `pg_dump -Fc` for the backup and `pg_restore` into a fresh database.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Copy the dump out of the container, create a scratch database, restore, then run `count(*)`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: Any shell**

```bash
docker compose exec db pg_dump -U app -d taskapi -Fc -f /tmp/taskapi.dump
docker compose cp db:/tmp/taskapi.dump ./taskapi.dump
docker compose exec db createdb -U app taskapi_restore
docker compose exec db pg_restore -U app -d taskapi_restore /tmp/taskapi.dump
docker compose exec db psql -U app -d taskapi_restore -c "SELECT count(*) FROM tasks;"
```

Expected count: about `100005`.

Git Bash rewrites `/tmp/...` arguments into Windows paths. In that shell, prefix the command with `MSYS_NO_PATHCONV=1`, or use `//tmp/taskapi.dump` for the container path.

If `taskapi_restore` already exists, drop it first with `docker compose exec db dropdb -U app taskapi_restore`.

</details>

### Exercise 4 — Find the most expensive query

Enable `pg_stat_statements`, run a few queries, and list the top three by total execution time.

<details>
<summary>Hint 1 — direction</summary>

The extension must be preloaded before you can create it.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Add `shared_preload_libraries=pg_stat_statements` to the `db` service, restart, then `CREATE EXTENSION` and query `pg_stat_statements`.

</details>

<details>
<summary>Solution</summary>

Add to the `db` service:

**FILE: compose.yaml**

```yaml
command:
  - postgres
  - -c
  - shared_preload_libraries=pg_stat_statements
```

Restart and create the extension.

**RUN IN: Any shell**

```bash
docker compose up -d db
```

**RUN IN: psql**

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

Run some queries, then:

**RUN IN: psql**

```sql
SELECT calls,
       round(total_exec_time::numeric, 2) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 3;
```

`total_exec_time` is the right column for "what costs the most overall." A single slow query and a million fast queries are different problems.

</details>

### Exercise 5 — Set timeouts for a web role

Give `app_rw` a 5-second statement timeout and a 30-second idle-transaction timeout. Verify the statement timeout cancels a sleep.

<details>
<summary>Hint 1 — direction</summary>

Use `ALTER ROLE ... SET ...` for defaults, or `SET` for the current session when testing.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Test with `SET statement_timeout = '100ms'; SELECT pg_sleep(1);` before changing the role.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
ALTER ROLE app_rw SET statement_timeout = '5s';
ALTER ROLE app_rw SET idle_in_transaction_session_timeout = '30s';
```

Test in your current session:

**RUN IN: psql**

```sql
SET statement_timeout = '100ms';
SELECT pg_sleep(1);
```

Expected error:

```text
ERROR:  canceling statement due to statement timeout
```

Reset:

**RUN IN: psql**

```sql
RESET statement_timeout;
```

The role settings apply to new sessions that connect as `app_rw`.

</details>

## Active recall

Answer with the book closed. Then check.

<details>
<summary>1. Why can RLS fail to protect you as a superuser?</summary>

Superusers bypass row-level security. Table owners also bypass it unless `FORCE ROW LEVEL SECURITY` is set. Test RLS with the same non-superuser role the application uses.

</details>

<details>
<summary>2. Why must you test a backup?</summary>

A backup is only useful if it can be restored within your recovery time objective. Untested backups often fail because of missing roles, extensions, permissions, or corruption.

</details>

<details>
<summary>3. Why should the application role not be able to run DDL?</summary>

Migrations and runtime have different risk. A runtime bug or injection that can run DDL can drop or alter tables. Use a separate migration role used only during deploy.

</details>

<details>
<summary>4. What does `VACUUM` do, and what does it not do?</summary>

It reclaims dead tuples for reuse and updates the visibility map. It does not shrink the table file. `VACUUM FULL` rewrites and shrinks the table but takes an `ACCESS EXCLUSIVE` lock.

</details>

<details>
<summary>5. Why is a high cache hit ratio not proof that queries are fast?</summary>

A bad plan can hit the cache and still read or sort too many rows. Use `EXPLAIN` and actual time, not the cache ratio alone.

</details>

<details>
<summary>6. Why size the connection pool from the database side?</summary>

Every instance adds connections. If the total exceeds `max_connections`, new connections fail. More connections also add memory and context-switch overhead without guaranteed throughput.

</details>

<details>
<summary>7. What does `REPACK (CONCURRENTLY)` solve, and what does it still require?</summary>

It rewrites a table and its indexes to reclaim bloat without holding a long `ACCESS EXCLUSIVE` lock. It still needs a primary key or replica identity, free disk for a second copy, and a brief exclusive swap; it is PostgreSQL 19 only and not MVCC-safe for snapshots taken before it started.

</details>

## Flashcards

Deck export: [`book/revision/04-postgresql-engineering.tsv`](../revision/04-postgresql-engineering.tsv), cards `04-04-001` to `04-04-013`.

| # | Front | Back |
|---|---|---|
| 1 | What is `VACUUM` for? | It marks dead tuples reusable and maintains the visibility map and statistics. |
| 2 | What does autovacuum automate? | `VACUUM` and `ANALYZE` based on thresholds and table activity. |
| 3 | Why is transaction ID wraparound dangerous? | If old transaction IDs are not frozen, PostgreSQL can stop accepting writes. |
| 4 | What is the tradeoff of `VACUUM FULL`? | It rewrites the table and takes an exclusive lock, so avoid it on busy tables. |
| 5 | What is point-in-time recovery (PITR)? | Restoring a base backup and replaying WAL up to a chosen moment. |
| 6 | When is a backup trustworthy? | Only after you have restored it and checked the data. |
| 7 | Why use a connection pooler? | To reuse connections and protect PostgreSQL from too many backends. |
| 8 | What is least privilege? | Grant the application only the permissions it needs, not superuser. |
| 9 | How does row-level security work? | Policies filter which rows a role can read or write; superusers bypass RLS. |
| 10 | How do you prevent SQL injection? | Use parameterized queries and never build SQL by concatenating user input. |
| 11 | What does `pg_stat_statements` provide? | Aggregated execution statistics for normalized queries. |
| 12 | Why set statement and lock timeouts? | To fail fast instead of letting a query or lock wait consume resources indefinitely. |

## Quick reference

### Commands

| Task | Command |
|---|---|
| Connect through Docker | `docker compose exec db psql -U app -d taskapi` |
| Connect locally | `psql -h localhost -p 5433 -U app -d taskapi` |
| Back up | `pg_dump -Fc -f backup.dump database` |
| Restore | `pg_restore -d database backup.dump` |
| Back up roles | `pg_dumpall --globals-only > roles.sql` |
| Reclaim dead tuples | `VACUUM (ANALYZE) tasks;` |
| Rewrite a bloated table online (PG19) | `REPACK (CONCURRENTLY) tasks;` |
| Rebuild an index online | `REINDEX INDEX CONCURRENTLY index_name;` |
| Cancel a query | `SELECT pg_cancel_backend(pid);` |
| Terminate a connection | `SELECT pg_terminate_backend(pid);` |

### Operations queries

**RUN IN: psql**

```sql
-- Active sessions
SELECT pid, usename, state, wait_event_type, wait_event,
       now() - query_start AS query_age, left(query, 80) AS query
FROM pg_stat_activity
WHERE datname = current_database()
ORDER BY query_age DESC NULLS LAST
LIMIT 10;

-- Blocked sessions
SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query, 60) AS query
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;

-- Table activity
SELECT relname, seq_scan, idx_scan, n_live_tup, n_dead_tup,
       last_autovacuum, last_autoanalyze
FROM pg_stat_user_tables
WHERE relname = 'tasks';

-- Index usage
SELECT relname, indexrelname, idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE relname = 'tasks'
ORDER BY idx_scan, indexrelname;

-- Largest tables
SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) AS total_size
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC
LIMIT 5;

-- Cache hit ratio
SELECT datname, blks_read, blks_hit,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 2) AS cache_hit_pct
FROM pg_stat_database
WHERE datname = current_database();

-- Transaction ID age
SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY age(datfrozenxid) DESC
LIMIT 5;
```

### Configuration reminders

| Setting | Reminder |
|---|---|
| `shared_buffers` | About 25% of RAM. |
| `effective_cache_size` | About 50–75% of RAM; planner hint. |
| `work_mem` | Per sort/hash; do not set globally huge. |
| `maintenance_work_mem` | For vacuum and index builds. |
| `max_connections` | Use a pool; more is not better. |
| `random_page_cost` | Lower for SSD (about 1.1). |
| `statement_timeout` | Protect the database from runaway queries. |
| `idle_in_transaction_session_timeout` | Kill idle transactions. |
| `log_min_duration_statement` | Log slow queries. |
| `wal_level` | `replica` for replication and PITR. |

### Security default

| Default | Why |
|---|---|
| Application role is not a superuser | Limits the blast radius of a bug. |
| Application role cannot run DDL | Schema changes happen only in migrations. |
| Separate migration role | DDL is used only during deploy. |
| Read-only role for reporting | Reports cannot change data. |
| RLS on multi-tenant tables | Defense in depth for tenant isolation. |
| `SET LOCAL` for tenant context | Session-level `SET` can leak through a pool. |
| TLS with `sslmode=verify-full` | Encrypts traffic and verifies the server. |
| Secrets in a secret manager | Keeps credentials out of Git and logs. |

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| `pg_stat_activity` monitoring | Every production deployment | As a replacement for distributed tracing |
| `pg_stat_statements` | Finding top time consumers | Low-traffic dev where overhead is not justified |
| `VACUUM (ANALYZE)` | Manual reclaim after bulk delete/update | Routine; autovacuum handles it |
| `VACUUM FULL` | Table shrink is necessary; downtime acceptable | Busy production tables; use `REPACK (CONCURRENTLY)` instead |
| `REPACK (CONCURRENTLY)` | Reclaim bloat without a long write lock (PostgreSQL 19+) | The table has no primary key/replica identity, or you are on PG18 or earlier |
| `REINDEX CONCURRENTLY` | Index rebuild without blocking writes | When downtime is acceptable; regular `REINDEX` is faster |
| Autovacuum tuning per table | Large tables with specific patterns | Default is fine for most tables |
| Connection pool (app-level) | Every web application | Tiny scripts; serverless with low concurrency |
| PgBouncer | Many app instances; connection churn | Single instance with stable pool |
| `pg_dump` / `pg_restore` | Logical backup, migration, testing restore | Very large DB where physical backup is faster |
| `pg_basebackup` + WAL archiving | PITR requirement | Logical backup is sufficient |
| Least-privilege roles | Every production database | Dev-only databases |
| Row-level security | Multi-tenant data in shared tables | Single-tenant or schema-isolated data |
| `SET LOCAL` for tenant context | RLS with connection pooling | Session-level `SET` is fine for dedicated connections |
| Parameterized queries | Every query with user input | Static queries with no parameters |
| TLS + `sslmode=verify-full` | Production and staging | Local development only |
| `pgaudit` / `log_statement` | Compliance or incident investigation | High-volume dev where logs are noise |
| `statement_timeout` / `idle_in_transaction_session_timeout` | All app roles | Long-running analytics (use replica) |

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Take a `pg_dump -Fc` backup, restore to a scratch DB, verify count. |
| Day 3 | Create `app_rw` and `analytics_reader` roles. Prove `analytics_reader` cannot write. |
| Day 7 | Enable RLS on a table, add a tenant policy, test as non-superuser with two tenants. |
| Day 14 | Run `pg_stat_activity` and `pg_stat_statements` queries. Identify top time consumer. |
| Day 30 | Set `statement_timeout`, `lock_timeout`, `idle_in_transaction_session_timeout` per role. |
| Day 60 | Design roles, RLS, backup, and monitoring for a multi-tenant app. List the first three failure modes. |

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL documentation — Monitoring](https://www.postgresql.org/docs/current/monitoring.html) | `pg_stat_activity`, `pg_stat_statements`, system views | Intermediate |
| [PostgreSQL documentation — Backup](https://www.postgresql.org/docs/current/backup.html) | `pg_dump`, `pg_basebackup`, PITR | Intermediate |
| [PostgreSQL documentation — Roles](https://www.postgresql.org/docs/current/user-manag.html) | Role management and privileges | Beginner–Intermediate |
| [PostgreSQL documentation — CREATE POLICY](https://www.postgresql.org/docs/current/sql-createpolicy.html) | RLS syntax and examples | Intermediate |
| [PostgreSQL documentation — Connection Pooling](https://www.postgresql.org/docs/current/runtime-config-connection.html#GUC-MAX-CONNECTIONS) | `max_connections` and poolers | Intermediate |
| [PgBouncer documentation](https://www.pgbouncer.org/) | PgBouncer modes and configuration | Intermediate |
| [pg_repack](https://github.com/reorg/pg_repack) | Online table reorganization | Advanced |
| [pgtune](https://pgtune.leopard.in.ua/) | Starting PostgreSQL configuration | Beginner |

## Per-File Recall Sets

### Basic (5)

1. **What does `VACUUM` do, and what does it not do?**
   - Answer: It reclaims dead tuples for reuse and updates the visibility map/statistics. It does NOT shrink the table file on disk.

2. **What is the difference between `pg_dump` and `pg_basebackup`?**
   - Answer: `pg_dump` is a logical backup (SQL/COPY data, portable, selective). `pg_basebackup` is a physical backup (binary copy of data directory, used for PITR and replication).

3. **Why must you test a backup restore?**
   - Answer: A backup is only useful if it can be restored within your RTO. Untested backups often fail due to missing roles, extensions, permissions, or corruption.

4. **What does `SET LOCAL` do differently from `SET` for a tenant context in RLS?**
   - Answer: `SET LOCAL` lasts only for the current transaction. `SET` lasts for the session and can leak to the next request when a connection pool reuses the connection.

5. **What is the SQLSTATE for a statement timeout, and how do you handle it in the application?**
   - Answer: `57014`. The application should log it, not retry blindly, and investigate the root cause (missing index, bad plan).

### Conceptual (5)

1. **Why does `VACUUM FULL` require an `ACCESS EXCLUSIVE` lock, and what is the alternative?**
   - Answer: It rewrites the entire table. Use `pg_repack` for online table reorganization without long locks.

2. **What is point-in-time recovery (PITR), and what two components does it require?**
   - Answer: Restoring a base backup and replaying WAL up to a chosen moment. Requires: (1) a base backup (`pg_basebackup`), (2) continuous WAL archiving (`archive_command`).

3. **Why is a connection pooler (PgBouncer or app-level) necessary when you have many application instances?**
   - Answer: Each instance holds a pool of connections. Without a pooler, total connections = instances × pool size, which can exceed `max_connections`. A pooler multiplexes many app connections over fewer DB connections.

4. **How does row-level security (RLS) provide defense in depth beyond application logic?**
   - Answer: Even if the application forgets to filter by `tenant_id`, the database enforces it. A bug or SQL injection cannot read another tenant's data. Superusers bypass RLS, so test with the app role.

5. **Why should the application role not have `CREATE` (DDL) privileges?**
   - Answer: Separates migration time (schema changes) from runtime (data changes). A runtime bug or injection cannot drop/alter tables if the role lacks DDL permissions.

### Coding (3)

1. **Write the `pg_dump` command to take a custom-format backup of database `taskapi` as user `taskapi` to file `backup.dump`.**
   ```bash
   pg_dump -U app -d taskapi -Fc -f backup.dump
   ```

2. **Write the SQL to create a read-only role `analytics_reader` with login, grant it `CONNECT`, `USAGE` on `public`, and `SELECT` on all tables in `public`.**
   ```sql
   CREATE ROLE analytics_reader LOGIN PASSWORD 'password';
   GRANT CONNECT ON DATABASE taskapi TO analytics_reader;
   GRANT USAGE ON SCHEMA public TO analytics_reader;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
   ```

3. **Write the SQL to enable RLS on `tasks` and create a tenant isolation policy using `app.tenant_id` session setting for both `USING` and `WITH CHECK`.**
   ```sql
   ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
   CREATE POLICY tasks_tenant_isolation ON tasks
   USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
   WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
   ```

### Real-World (2)

1. **Your production database hits `too many connections`. You increase `max_connections` from 100 to 500. Now the database uses more memory and CPU but throughput doesn't improve. Why?**
   - Answer: More connections = more memory per backend, more context switching, and more lock contention. The fix is a connection pooler (PgBouncer in transaction mode) to multiplex many app connections over fewer DB connections.

2. **A developer runs `DELETE FROM tasks WHERE created_at < now() - interval '1 year'` on a 50M-row table. It runs for 30 minutes, blocking other queries. How do you fix it?**
   - Answer: Delete in small batches (e.g., 1000 rows) with a short sleep between batches. Use a loop with `DELETE ... WHERE ctid IN (SELECT ctid FROM tasks WHERE ... LIMIT 1000) RETURNING 1` and `pg_sleep(0.1)`. This holds locks for milliseconds, not minutes.

### Explain-to-Child (1)

1. **Explain a database backup like you're talking to a 10-year-old who knows what a photocopy is.**
   - Answer: A backup is like making a photocopy of your entire notebook. If you spill juice on the original (the database crashes), you can grab the photocopy and copy it back. `pg_dump` is a careful photocopy—it writes down every page as text so you can read it anywhere. `pg_basebackup` is a perfect clone—it copies the actual paper and ink. If you want to go back to Tuesday at 3 PM (point-in-time recovery), you need the photocopy from Monday night plus a diary of every change since then (WAL logs).

## Next

Next chapter: [05-python-sqlalchemy-alembic.md](../05-python-sqlalchemy-alembic/README.md). You will connect Python to this database with SQLAlchemy, model the tables, manage sessions and transactions, and use Alembic to evolve the schema safely.
