# Test report — Genuine divergent-history `pg_rewind` reconciliation and standby rejoin

## Identity

| Field | Value |
|---|---|
| **Test ID** | `17-T7` — divergent-history rewind and rejoin |
| **Acceptance criterion** | From a fresh two-node PostgreSQL 19 topology, fence and stop the old primary, promote the standby, write a new-primary-only marker, restart the old primary in isolation and create a controlled divergent write, stop it cleanly, prove the two nodes have genuinely divergent WAL histories, run `pg_rewind` against the old primary using the new primary as source, verify that `pg_rewind` performed real reconciliation (not "no rewind required"), reconfigure and restart it as a standby, confirm streaming replication, confirm the new-primary-only marker is present, confirm the old-primary-only divergent marker is absent everywhere, and verify final row counts and replication positions. |
| **Result** | **PASS** |
| **Test date** | 2026-12-21 (UTC container timestamps 00:23–00:28) |
| **Commit under test** | `da0e38e5c55a4182e8c971570e356b143fe0123d` |
| **Working-tree provenance** | `git status --porcelain` empty at execution; branch `docs/topic-based-curriculum-structure`. This report and the evidence files were added by the subsequent commit on the same branch. |
| **PostgreSQL version** | PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1) on both nodes; `postgres:19` image (`sha256:4ea94de574c1…`) |
| **Runtime** | Windows host, Docker Desktop 29.8.2, Git Bash / Docker CLI |

> **Sanitization:** lab role passwords were supplied via the container environment or `PGPASSWORD` and are redacted below. No secrets or production credentials are included.

## Environment and identities

- Isolated Docker network `lab19_accept_net` (`172.30.0.0/24`), **no published host ports**, disposable containers and volumes. No production database or credentials involved.
- **Node A (old/fenced primary → rewind target → standby):** `lab19_rewind_a`, IP `172.30.0.4`, volume `lab19_rewind_a_data`.
- **Node B (standby → promoted new primary / rewind source):** `lab19_rewind_b`, IP `172.30.0.5`, volume `lab19_rewind_b_data`.
- Both nodes share system identifier `7721546274559578155` (B was built from A via `pg_basebackup`).
- Backend settings on the cluster: `wal_level=replica`, `max_wal_senders=10`, `max_replication_slots=10`, `hot_standby=on`, `full_page_writes=on`, `wal_log_hints=on`, `data_checksums=on`.
- Least-privilege roles (created on A before the base backup, so replicated to B):
  - `replicator` (LOGIN, REPLICATION) for streaming.
  - `rewind_user` (LOGIN, no superuser/REPLICATION) with the 8 PostgreSQL 19 `pg_ls_dir` / `pg_stat_file` / `pg_read_binary_file` overload `EXECUTE` grants applied **in database `postgres`** (the database named by `--source-server`).
  - `pg_hba.conf` restricted to `172.30.0.0/24` for `host all all` and `host replication replicator`.
- **Isolation rule:** A was never reachable by application clients: no published port and no application traffic. All writes were controlled operator `psql` sessions via `docker exec`. B was the only application-writable primary after promotion.

### Prerequisites verified

| Prerequisite | Observed |
|---|---|
| Same major version | Both `19.0` |
| Target stopped before rewind | `lab19_rewind_a` `Exited (0)` |
| Checksums or `wal_log_hints` | `data_checksums=on` **and** `wal_log_hints=on` |
| `full_page_writes` | `on` |
| Common WAL/timeline history retained | Same system identifier; retained WAL/slot, no WAL removal |
| Least-privilege source grants in `--source-server` database | Applied in `postgres`; all 8 overloads |
| `-R` conninfo reviewed | Rewritten to `replicator` + `application_name=standby_a` before start |

## Sequence executed and actual results

1. **Started A as primary** (`lab19_rewind_a`, `app`, `repl_probe` table; baseline rows `baseline-1`, `baseline-2`).
2. **Built B with `pg_basebackup`** using slot `replica1` and `application_name=standby_b`; `rc=0`. `primary_conninfo` contained `application_name=standby_b`.
3. **Streaming replication and consistency:** on A, `pg_stat_replication` showed `standby_b | 172.30.0.5 | streaming | async`; on B, `pg_is_in_recovery()=t` and both baseline rows were present. A live pre-failover write `pre-failover-write` propagated to B (3 rows). A timeline 1, LSN `0/04050D08`.
4. **Fenced and stopped A:** `docker stop lab19_rewind_a` → `Exited (0)`. A split-brain write attempt against A failed (`container ... is not running`, `rc=1`).
5. **Promoted B:** `SELECT pg_promote(true, 10)` → `t`; `pg_is_in_recovery()=f`; after `CHECKPOINT`, `pg_control_checkpoint().timeline_id=2`.
6. **Wrote new-primary-only marker on B:** `INSERT INTO repl_probe (note) VALUES ('new-primary-only-marker')` → row id `36`. B now had 4 rows and **0** divergent markers.
7. **Restarted A in isolation:** A came up as primary on timeline 1 (`pg_is_in_recovery()=f`) with no clients and no published port.
8. **Created controlled divergent write on A:** `INSERT INTO repl_probe (note) VALUES ('old-primary-divergent-marker')` → row id `4`; `CHECKPOINT`; A timeline 1, LSN `0/04051250`.
9. **Stopped A cleanly:** `docker stop lab19_rewind_a` → `Exited (0)`.
10. **Confirmed genuine divergence:** A timeline 1 at LSN `0/04051250` with a row absent from B; B timeline 2 with the new-primary-only row absent from A.
11. **Ran real `pg_rewind`** from a disposable helper container mounting A's stopped data volume:

```bash
docker run --rm --network lab19_accept_net --user postgres \
  -v lab19_rewind_a_data:/var/lib/postgresql \
  -e PGPASSWORD=<redacted> postgres:19 \
  pg_rewind --progress --write-recovery-conf \
    --target-pgdata=/var/lib/postgresql/19/docker \
    --source-server="host=lab19_rewind_b port=5432 user=rewind_user dbname=postgres"
```

**Actual output (exit code 0):**

```text
pg_rewind: connected to server
pg_rewind: servers diverged at WAL location 0/04050D88 on timeline 1
pg_rewind: rewinding from last common checkpoint at 0/04050D08 on timeline 1
pg_rewind: reading source file list
pg_rewind: reading target file list
pg_rewind: reading WAL in target
pg_rewind: need to copy 52 MB (total source directory size is 79 MB)
    0/54152 kB (0%) copied
 2689/54152 kB (4%) copied
54083/54152 kB (99%) copied
54152/54152 kB (100%) copied
pg_rewind: creating backup label and updating control file
pg_rewind: syncing target data directory
pg_rewind: Done!
pg_rewind_rc=0
```

This proves **real reconciliation**: it detected divergence at `0/04050D88`, rewound from common checkpoint `0/04050D08`, and copied 52 MB (54,152 kB) of changed blocks to the target. It did **not** report "no rewind required".

12. **Reviewed and fixed `-R` recovery configuration:** `pg_rewind -R` wrote `standby.signal` and a `primary_conninfo` using `rewind_user` (and left an obsolete entry from the original base backup). Because `pg_rewind` does not copy replication slots, a fresh slot `standby_a` was created on B. A's `postgresql.auto.conf` was rewritten to a single connection using `replicator` with `application_name=standby_a` and `primary_slot_name='standby_a'`.
13. **Started A as a standby** and verified `pg_is_in_recovery()=t`, `pg_stat_wal_receiver` status `streaming` from `lab19_rewind_b` via slot `standby_a`, `received_tli=2`, and on B `pg_stat_replication` showed `standby_a | 172.30.0.4 | streaming | async` with zero byte lag.
14. **Post-rejoin data assertions (all passed):**
    - A row count = 4 initially; `new-primary-only-marker` present on both A and B; `old-primary-divergent-marker` count = 0 on both A and B.
    - A post-rejoin write on B (`post-rejoin-write`) streamed to A; both had 5 rows and identical notes.
15. **Final replication position:** on B `sent_lsn = replay_lsn = 0/0405B368` for `standby_a`; on A `pg_last_wal_receive_lsn() = pg_last_wal_replay_lsn() = 0/0405B368`; slot `standby_a` active at `0/0405B368`.

## Before/after data assertions

| Assertion | Before rewind | After rejoin | Result |
|---|---|---|---|
| A in recovery | `false` (isolated primary, timeline 1) | `true` (streaming from B, `received_tli=2`) | PASS |
| B in recovery / timeline | `false`, timeline 2 | `false`, timeline 2 | PASS |
| `new-primary-only-marker` on B | present (1) | present (1) | PASS |
| `new-primary-only-marker` on A | absent | present (1) | PASS |
| `old-primary-divergent-marker` on A | present (1) | **absent (0)** | PASS |
| `old-primary-divergent-marker` on B | absent (0) | absent (0) | PASS |
| Row count A / B | A: 4 (incl. divergent), B: 4 | 5 / 5 after post-rejoin write | PASS |
| Replication streaming | n/a | `standby_a` streaming, replay lag 0 bytes | PASS |
| Final LSN | A `0/04051250` (tli 1), B tli 2 | both `0/0405B368` (tli 2) | PASS |

## Timing and artifact sizes

- `pg_rewind` progress reported **54,152 kB (~52 MB) copied** out of a **79 MB** source data directory; **exit code 0**. A separate wall-clock timer was not captured for the rewind command.
- `pg_basebackup` completed with `rc=0`; slot `replica1` used (no separate timer captured).
- Backup/rewind artifacts are disposable Docker volumes, not committed. Only sanitized outputs and the seed/test SQL are recorded.

## Limitations and scope

- Docker container stop is the lab fencing mechanism; production requires STONITH/network isolation/credential revocation.
- This drill proves `pg_rewind` behavior for a controlled divergent write on a disposable two-node cluster. It does not replace a production DR game day, RPO/RTO measurement, or off-site backup verification.
- Replication slots are not copied by `pg_basebackup`; the rejoined standby used a newly created slot on the new primary (`standby_a`).
- No production database, credentials, or published ports were involved.
