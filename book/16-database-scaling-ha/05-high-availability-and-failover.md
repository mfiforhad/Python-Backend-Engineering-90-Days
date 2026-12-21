# 16.5 — High Availability and Failover

Design database HA boundaries and practice promotion, fencing, reconnection, and failover verification.

## Part E — 🟡 High availability and failover

### E.1 The pieces of HA

- **Redundancy**: more than one database node or a managed multi-AZ service.
- **Detection**: health checks that distinguish “slow” from “dead”.
- **Leadership**: consensus so only one primary accepts writes.
- **Fencing**: guarantee the old primary is out before the new one is in.
- **Reconnection**: clients find the new primary (DNS/VIP/proxy) and retry.
- **Recovery**: rebuild the failed node and rejoin it as a standby.
- **Testing**: a failover drill, not a diagram.

### E.2 Managed vs self-managed

| Option | What you get | What you still own |
|---|---|---|
| Managed PostgreSQL (RDS/Cloud SQL/Render) | automated failover, backups, PITR | schema, queries, connection pooling, data correctness |
| Patroni / `pg_auto_failover` | automated cluster failover | consensus config, fencing, upgrades, monitoring |
| Manual primary/standby | full control | everything, including split-brain risk |

For most teams, a managed service is the correct default. Self-managed HA is a specialization; do not invent it during an incident.

### E.3 Health checks for databases

- **Process**: `pg_isready`.
- **Role**: `SELECT pg_is_in_recovery()`.
- **Lag**: `pg_last_wal_replay_lag()` on the standby; `replay_lag` on the primary.
- **Writability**: a write probe only on the primary, with a disposable table.
- **Read-only**: `SHOW transaction_read_only`.

Do not make a **liveness** check depend on replication lag; a lagging replica should be removed from read rotation, not killed. Route by role and lag.

### E.4 Failover drill

```bash
# RUN IN: WSL2 (Bash) / platform control plane
# Fence the old primary FIRST. For a reachable lab primary:
pg_ctl stop -m fast -D "$OLD_PGDATA"
# For an unreachable node, use out-of-band fencing (STONITH, network isolation,
# or the provider API). Do not continue until the old node cannot accept writes.

# Only after fencing is confirmed, promote the selected standby.
pg_ctl promote -D "$PGDATA"

# RUN IN: Any shell, against the new primary
psql "$NEW_PRIMARY_URL" -c "SELECT pg_is_in_recovery();"   # f
```

Then:

1. Confirm fencing is still effective.
2. Point the app/proxy at the new primary.
3. Confirm writes succeed.
4. Rebuild the old node as a standby.
5. Record the drill: detection time, promotion time, data loss (RPO), and errors.

**EXECUTED (2026-12-21, PostgreSQL 19.0):** pre-failover LSN `0/090000E8` with 9 rows; the old primary was fenced with `docker stop` (write attempt failed: container not running); `pg_promote(true, 10)` returned `t`, timeline became 2, and the new primary accepted `post-failover-write` (10 rows). A split-brain write against the fenced node was rejected, and the old node rejoined via `pg_rewind` as a streaming standby with all 10 rows. A failover you have not practiced is a hypothesis, and hypotheses fail at the worst time; evidence: `docs/evidence/chapter-16/replication-report.md` and `docs/evidence/chapter-17/disaster-recovery-report.md`.

### E.5 Checkpoint

- [ ] HA roles (detection/leadership/fencing/reconnect/recovery) are named.
- [ ] You know whether a managed service handles failover.
- [ ] Lag removes a replica from read rotation without killing it.
- [ ] A failover drill has been run and timed.

---
