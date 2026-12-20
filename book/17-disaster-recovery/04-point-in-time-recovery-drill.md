# 17.4 — Point-in-Time Recovery Drill

Restore a base backup, replay WAL to a target time, and cut over only after verification.

## Part D — 🟡 The PITR drill

### D.1 The scenario

Someone ran `DELETE FROM tasks;` at 10:42 on staging. It replicated to the standby within milliseconds. You need the database as it was at **10:41**, and you must prove it.

### D.2 Restore and replay

On a **separate host or container running the same PostgreSQL major version**, restore the most recent verified base backup from before 10:42 into a **new, empty** data directory. Do not run the target server yet. For the plain-format backup from Part C:

```bash
# RUN IN: WSL2 (Bash) on the restore target; PGDATA must be empty
install -d -m 0700 "$PGDATA"
cp -a /backups/base-2026-12-13/. "$PGDATA"/
# Run as the PostgreSQL service account; adjust ownership for your platform.
chown -R postgres:postgres "$PGDATA"
```

Confirm that the backup's required WAL is available in the archive before starting recovery. Then configure recovery:

```text
# FILE: /var/lib/postgresql/data/postgresql.conf (restore target)
restore_command = 'cp /archive/%f %p'
recovery_target_time = '2026-12-13 10:41:00+00'
recovery_target_action = 'promote'
recovery_target_timeline = 'latest'
```

Create the recovery signal and start:

```bash
# RUN IN: WSL2 (Bash) on the restore target
touch "$PGDATA/recovery.signal"
pg_ctl start -D "$PGDATA" -l /tmp/pitr.log
tail -f /tmp/pitr.log
```

PostgreSQL 12+ uses `recovery.signal` and recovery settings in `postgresql.conf`; do not create the obsolete `recovery.conf`. PostgreSQL replays WAL until the target time, then promotes. Watch for `recovery stopping before ...` and `database system is ready to accept connections`.

Useful target options:

| Option | Meaning |
|---|---|
| `recovery_target_time` | stop at a wall-clock timestamp |
| `recovery_target_lsn` | stop at a WAL position |
| `recovery_target_xid` | stop after a transaction id |
| `recovery_target_name` | stop at a named restore point |
| `recovery_target_inclusive` | include/exclude the target transaction |

`pg_waldump` lets you inspect the archive around the target when a timestamp is ambiguous:

```bash
# RUN IN: Any shell
pg_waldump /archive/0000000100000000000000A1 | tail -40
```

### D.3 Create restore points on purpose

Before a risky migration or bulk change, mark a recovery point:

```sql
-- RUN IN: psql
SELECT pg_create_restore_point('before_price_migration');
```

Now you can target `recovery_target_name = 'before_price_migration'` instead of guessing a timestamp.

### D.4 Verify, then cut over

A restore is not done when PostgreSQL starts. Run the validation in Part E. Only then redirect traffic.

**NOT YET RUN** (no server/archive). Practise on a disposable copy until the steps are boring. The first time you run PITR should not be during an incident.

### D.5 Checkpoint

- [ ] You can describe base backup + WAL + target.
- [ ] You have restored to a timestamp and to a named restore point.
- [ ] You know `recovery_target_inclusive` and the timezone the target uses.
- [ ] You validated the restored data before any cutover.

---
