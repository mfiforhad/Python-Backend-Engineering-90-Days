# 17.7 — Failover and Rejoin

Safely promote a standby, fence the old primary, rejoin it, and verify post-failover state.

## Part G — 🟡 Failover and rejoin (continuing Chapter 16)

### G.1 Failover is part of DR, not all of it

Chapter 16 covered promotion and fencing. In a DR context, add the **recovery** step: the old primary must rejoin safely.

### G.2 Rejoin the old primary

After promoting a standby, the old primary may have committed writes the new primary never saw. Blindly restarting it as a standby can fork history. Fence and stop the old primary first. Before the incident, enable `wal_log_hints = on` **or** data checksums, keep `full_page_writes = on`, and ensure the required WAL/common timeline history is retained. The target must be stopped, both nodes must be on the same PostgreSQL major version, and the source connection must have the required privileges. For a least-privilege source role, create the following on the new primary (or use a superuser only for a disposable lab):

```sql
CREATE ROLE rewind_user LOGIN;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_ls_dir(text, boolean, boolean) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_stat_file(text, boolean) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_read_binary_file(text) TO rewind_user;
GRANT EXECUTE ON FUNCTION pg_catalog.pg_read_binary_file(text, bigint, bigint, boolean) TO rewind_user;
```

`--restore-target-wal` (`-c`) asks the target's configured `restore_command` to retrieve missing pre-divergence WAL from the archive; it only works when that archive/restore command is configured and complete. `--write-recovery-conf` (`-R`) writes `standby.signal` and the source connection settings to `postgresql.auto.conf`; review the copied configuration before starting the node. See the [PostgreSQL 19 pg_rewind documentation](https://www.postgresql.org/docs/19/app-pgrewind.html). `pg_rewind` makes the old primary's data files consistent with the new primary before it streams:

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

**NOT YET RUN** (no multi-node environment). Rehearse on disposable infrastructure.

### G.5 Checkpoint

- [ ] You can promote, fence, and rejoin in order.
- [ ] `pg_rewind` is part of the rejoin step.
- [ ] Post-failover checks are a checklist, not a memory.
- [ ] You can explain why split-brain prevention beats repair.

---
