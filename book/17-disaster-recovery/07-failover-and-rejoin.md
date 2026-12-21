# 17.7 — Failover and Rejoin

Safely promote a standby, fence the old primary, rejoin it, and verify post-failover state.

## Part G — 🟡 Failover and rejoin (continuing Chapter 16)

### G.1 Failover is part of DR, not all of it

Chapter 16 covered promotion and fencing. In a DR context, add the **recovery** step: the old primary must rejoin safely.

### G.2 Rejoin the old primary

After promoting a standby, the old primary may have committed writes the new primary never saw. Blindly restarting it as a standby can fork history. Fence and stop the old primary first. Before the incident, enable `wal_log_hints = on` **or** data checksums, keep `full_page_writes = on`, and ensure the required WAL/common timeline history is retained. The target must be stopped, both nodes must be on the same PostgreSQL major version, and the source connection must have the required privileges. For a least-privilege source role, create the following on the new primary (or use a superuser only for a disposable lab):

```sql
CREATE ROLE rewind_user LOGIN;
-- PostgreSQL 19 pg_rewind calls several overloads; grant the ones it uses.
GRANT EXECUTE ON FUNCTION pg_catalog.pg_ls_dir(text, boolean, boolean) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_ls_dir(text) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_stat_file(text, boolean) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_stat_file(text) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_read_binary_file(text) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_read_binary_file(text, boolean) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_read_binary_file(text, bigint, bigint) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_read_binary_file(text, bigint, bigint, boolean) TO rewind_user;
```

**Verified gotcha (PostgreSQL 19.0):** function `EXECUTE` grants are **per-database**. Run these grants while connected to the database named in `--source-server` (the example uses `dbname=postgres`); granting them while connected to `app` leaves `pg_rewind` failing with `permission denied for function pg_read_binary_file`. Also include the `(text)`, `(text, boolean)`, and `(text, bigint, bigint)` overloads of `pg_read_binary_file` and the `(text)` overloads of `pg_stat_file`/`pg_ls_dir`; the shorter grant list is not enough on PostgreSQL 19.

`--restore-target-wal` (`-c`) asks the target's configured `restore_command` to retrieve missing pre-divergence WAL from the archive; it only works when that archive/restore command is configured and complete. `--write-recovery-conf` (`-R`) writes `standby.signal` and the source connection settings to `postgresql.auto.conf`; review the copied configuration before starting the node. **Verified gotcha:** `-R` puts the `--source-server` user (`rewind_user`) into the generated `primary_conninfo`. That role has no REPLICATION privilege and is not allowed by the replication `pg_hba` rule, so the node cannot stream; rewrite `primary_conninfo` to use the replication role (e.g. `user=replicator ... application_name=replica1`) before starting it. **Verified gotcha (PostgreSQL 19.0):** `pg_rewind -R` does not create a replication slot on the new primary, and replication slots are not copied by a base backup; if `primary_slot_name` is kept in `primary_conninfo`, create a new physical slot on the new primary before starting the rewound node. In a controlled divergent-history drill, `pg_rewind` reported `servers diverged at WAL location ...`, copied the changed blocks (52 MB of a 79 MB data directory) and finished with `Done!`; after the standby reconfiguration the old primary streamed on timeline 2 with the divergent row removed. See the [PostgreSQL 19 pg_rewind documentation](https://www.postgresql.org/docs/19/app-pgrewind.html). `pg_rewind` makes the old primary's data files consistent with the new primary before it streams:

```bash
# RUN IN: WSL2 (Bash) on the old primary, stopped
pg_rewind --progress --restore-target-wal --write-recovery-conf \
  --target-pgdata=/var/lib/postgresql/data \
  --source-server="host=new-primary port=5432 user=rewind_user dbname=postgres"
```

Then configure it as a standby (`primary_conninfo`, `standby.signal`) and start it. It replays the new primary's WAL and catches up.

### G.3 Post-failover checks

- [ ] The new primary accepts writes; `pg_is_in_recovery()` is `false`.
- [ ] The old primary cannot accept writes (fenced) until rewound.
- [ ] Replicas stream from the new primary.
- [ ] App pools reconnect (`pool_pre_ping`) and workers resume.
- [ ] Idempotency prevents duplicate side effects during retries (Chapters 10, 19).
- [ ] Monitoring is green; the incident timeline is being recorded.

### G.4 Split-brain is the failure to refuse

Two writers that both accept traffic diverge, and merging them is manual and lossy. Prevent, do not repair:

- Consensus leadership (Patroni, `pg_auto_failover`, managed service).
- Fencing (STONITH, endpoint revocation) before promotion.
- Idempotent, replay-safe business operations so a retry after a false failover does not double-charge.

**EXECUTED (2026-12-21, PostgreSQL 19.0).** Two drills were run. First, the old primary was fenced before promotion; `pg_rewind --progress --restore-target-wal --write-recovery-conf` reported "servers diverged at WAL location 0/0A0000A8 on timeline 1; no rewind required" (it was fenced before any divergent write), then `-R` still wrote `standby.signal`/`primary_conninfo`. After correcting `primary_conninfo` to the replication role and `application_name=replica1`, the old node rejoined as a standby, streamed from the new primary, and held all 10 rows including the post-failover write. Second, a fresh two-node topology intentionally created a divergent write on the restarted, isolated old primary after promoting the standby: `pg_rewind` reported "servers diverged at WAL location 0/04050D88 on timeline 1", rewound from the common checkpoint, copied 54,152 kB (52 MB) of changed blocks and exited 0 with `Done!`. After rewriting `primary_conninfo` and creating a new slot (`standby_a`) on the new primary, the rejoined node was in recovery, streamed timeline 2 with zero lag, held the new-primary-only marker, and did not contain the old-primary divergent marker. Rehearse on disposable infrastructure; evidence: `docs/evidence/chapter-17/rewind/pg-rewind-rejoin.txt` and `docs/evidence/chapter-17/rewind-divergence/report.md`.

### G.5 Checkpoint

- [ ] You can promote, fence, and rejoin in order.
- [ ] `pg_rewind` is part of the rejoin step.
- [ ] Post-failover checks are a checklist, not a memory.
- [ ] You can explain why split-brain prevention beats repair.

---
