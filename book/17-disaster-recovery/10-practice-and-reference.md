# 17.10 — Practice and Reference

Consolidate recovery choices, troubleshooting, exercises, recall, flashcards, and resources.

## When to use / when not to

**Invest in PITR when:**
- losing even minutes of committed business data is unacceptable;
- you handle money, orders, or anything an audit will examine.

**Keep logical dumps when:**
- you need portability across versions/providers or selective restore;
- databases are small enough that dump/restore time fits the RTO.

**Add a warm standby when:**
- RTO is minutes, not hours, and you can afford a always-on copy.

**Use immutable, off-account backups when:**
- you are a target for ransomware or account compromise (almost everyone).

**Do not:**
- treat a replica as a backup;
- call a backup "verified" without restoring it;
- rely on a single copy in the same account/region as production;
- enable archiving and never check `failed_count`;
- promote a standby without fencing;
- write a DR plan that no one has executed;
- run `pg_restore --clean` against production to "fix" it.

## Production considerations

- **RPO/RTO are SLIs.** Alert when the newest good backup is older than RPO + margin.
- **Two base backups minimum**, so one corrupt backup does not erase the recovery window.
- **Monitor `pg_stat_archiver`**: `failed_count`, last archived WAL, and archive lag.
- **Pre-warm a restore target** so provisioning does not eat the RTO.
- **Automate the boring parts** (base backup, WAL upload, encryption, retention) with pgBackRest or wal-g rather than bespoke shell.
- **Test the full path** monthly: dump, base backup, PITR, invariants, app smoke.
- **Record every drill** with real timings; trends reveal rot.
- **Keep runbooks next to the code** and link them from alerts.
- **Keep secrets out of backups you cannot lock down**; rotate credentials that were in a leaked backup.

## Security notes

- **Backups contain the full dataset**, including PII and secrets; protect them at least as strictly as production.
- **Encrypt at rest and in transit** with a key separate from the app's data key.
- **Separate accounts/regions** for off-site copies to limit blast radius.
- **Immutable storage** (object lock/WORM) defeats ransomware and malicious deletion.
- **Least privilege**: write-only backup writers, restore-only readers, audited reads.
- **Never commit backup credentials or dumps** to Git; dumps are data exfiltration waiting to happen.
- **Retention vs privacy**: deleting expired backups is also a data-minimization obligation; honour legal holds explicitly.
- **Restore targets are production-grade data**: destroy a drill instance after use.

## Common errors and fixes

### 1. `pg_restore: error: could not execute query: ERROR: role "app" does not exist`

**Symptom:** a logical restore fails on ownership or grants.

**Cause:** roles are not included in a single-database `pg_dump`.

**Fix:** restore `pg_dumpall --globals-only` first, or use `--no-owner --no-privileges` when roles differ deliberately.

### 2. PITR fails with `could not find file ... in archive`

**Symptom:** restore stops during WAL replay; the database will not start.

**Cause:** a missing or pruned WAL segment, or the archive only starts after the base backup's end.

**Fix:** restore the **entire** WAL range the base backup requires; do not prune WAL ahead of base backups; verify archiving continuously.

### 3. Archiving silently stopped weeks ago

**Symptom:** `failed_count` climbing; your newest restorable point is older than you thought.

**Cause:** `archive_command` returning success without uploading, permissions change, disk full, or the archive path moved.

**Fix:** alert on `failed_count` and archived-WAL age; make the archive command fail loudly; use a tool that verifies uploads.

### 4. Restore is fast but the data is wrong

**Symptom:** the database starts, but counts or invariants fail.

**Cause:** restoring the wrong target time, an old base backup, or a partial logical dump.

**Fix:** always validate (Part E) before cutover; automate invariant checks; record the target time in the incident timeline.

### 5. Old primary rejoins and diverges

**Symptom:** after failover, two nodes disagree about committed rows.

**Cause:** the old primary was restarted as a standby without `pg_rewind` and had extra local writes.

**Fix:** fence first, then `pg_rewind` against the new primary before starting it as a standby; never let both accept writes.

### 6. `pg_restore --clean` dropped production data

**Symptom:** objects vanished from a live database during a "restore test."

**Cause:** `--clean` was run against the production connection string.

**Fix:** restore only into a new/disposable database; use separate credentials; require a confirmation step; keep production restore credentials out of operator shells by default.

### 7. Backup storage bill exploded / retention never ran

**Symptom:** storage grows without bound; old backups still exist.

**Cause:** retention policy documented but never implemented or never verified.

**Fix:** implement lifecycle rules and test both expiry and legal-hold override; alert on unexpected growth; track backup cost.

### 8. RTO measured only on a fast laptop

**Symptom:** drills pass locally; a real region restore misses the objective.

**Cause:** data volume, network transfer, and cold target provisioning were not included.

**Fix:** drill against production-sized data and a realistically cold target; measure each RTO phase (Part E), including DNS/TTL and connection drain.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — RPO/RTO budget (time-box: 25 minutes)

For an RPO of 5 minutes and an RTO of 30 minutes, design the mechanisms and split the RTO across detect/decide/provision/restore/verify/redirect so the total fits. State what breaks if the newest base backup is 20 hours old.

<details><summary>Hint 1 — direction</summary>
Bound RPO with WAL archiving every ≤60 seconds. Split the 30-minute RTO across phases and reserve headroom. A 20-hour-old base means longer WAL replay, which eats the restore phase.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `archive_timeout = 60s`, a nightly base backup plus an extra before risky changes, and `pg_create_restore_point` before migrations. Measure per-phase times in a drill and compare to the budget.
</details>

<details><summary>Full solution</summary>

```text
RPO mechanism: WAL archiving, archive_timeout=60s, base backups nightly.
RTO budget (target 30 min, keep 5 min headroom):
  detect        3 min
  decide        3 min
  provision     5 min  (pre-warmed target)
  restore      10 min
  verify        5 min
  redirect      2 min
  total        28 min
If the base backup is 20h old, WAL replay grows and the restore phase can
exceed 10 min — either take more frequent base backups or shorten retention
of long replay by adding a mid-day base backup before risky changes.
```

**Expected output:** an RPO/RTO table with a mechanism per objective and a per-phase budget that sums within the target. **NOT YET RUN** against a live system; the arithmetic is the deliverable.

**Common wrong turns:** claiming an RPO you cannot measure, forgetting detect/decide time, and assuming a cold target provisions instantly.
</details>

### Exercise 2 — Logical backup and restore (time-box: 45 minutes)

Take a custom-format `pg_dump`, restore it into a new database, run the counts and orphan checks, and compare the row totals with the source.

<details><summary>Hint 1 — direction</summary>
Use `pg_dump -Fc`, `createdb app_restore`, then `pg_restore --jobs`. Capture `pg_dumpall --globals-only` if roles matter.
</details>

<details><summary>Hint 2 — specific approach</summary>
Restore into a fresh DB, never over the source. Compare `count(*)` per key table and run the orphan query from Part E.2.
</details>

<details><summary>Full solution</summary>

```bash
# RUN IN: Any shell
pg_dump -Fc -d "postgresql://app:***@localhost:5433/app" -f backups/app.dump
createdb -h localhost -p 5433 -U app app_restore
pg_restore -d "postgresql://app:***@localhost:5433/app_restore" -j 4 backups/app.dump
```

```sql
-- RUN IN: psql (source and restore)
SELECT count(*) FROM users;
SELECT count(*) FROM tasks;
```

**Expected output:** the restore completes without errors and every compared count matches the source. **NOT YET RUN.**

**Common wrong turns:** restoring over the source, forgetting roles, and comparing counts while traffic writes to the source (freeze or accept drift).
</details>

### Exercise 3 — PITR to a timestamp (time-box: 90 minutes)

Enable WAL archiving, take a base backup, write rows, run `DELETE FROM tasks;`, then restore to one minute before the delete and show the rows are back.

<details><summary>Hint 1 — direction</summary>
Base backup + continuous WAL. Restore into a separate data directory, set `restore_command`, `recovery_target_time`, and `recovery_target_action='promote'`, then start.
</details>

<details><summary>Hint 2 — specific approach</summary>
Create the base backup just before the delete for a short replay. Record the exact UTC timestamps around the delete. Use `pg_waldump` if the target time is ambiguous.
</details>

<details><summary>Full solution</summary>

```bash
# RUN IN: WSL2 (Bash)
pg_basebackup -h primary -U replicator -D /backups/base -Ft -z -P -Xs
# ... traffic, then: DELETE FROM tasks; at 10:42 UTC ...
```

```text
# restore target postgresql.conf
restore_command = 'cp /archive/%f %p'
recovery_target_time = '2026-12-13 10:41:00+00'
recovery_target_action = 'promote'
```

```bash
# RUN IN: WSL2 (Bash)
touch "$PGDATA/recovery.signal"
pg_ctl start -D "$PGDATA" -l /tmp/pitr.log
```

**Expected output:** the restored database contains the rows deleted at 10:42 and stops replay before 10:41. **NOT YET RUN.**

**Common wrong turns:** missing WAL segments, wrong timezone, replaying past the delete, and forgetting `recovery_target_action` so the node stays in recovery.
</details>

### Exercise 4 — Restore validation and RTO timing (time-box: 45 minutes)

Write invariant checks (counts, orphans, ledger balance, invalid constraints) and run them against a restored copy. Record the restore duration per phase.

<details><summary>Hint 1 — direction</summary>
Use the SQL checklist in Part E.2 and the pytest shape in E.3. Time detect, decide, restore, verify, and redirect separately.
</details>

<details><summary>Hint 2 — specific approach</summary>
Run the checks as a single script that exits non-zero on any failure so it can gate a cutover. Put the timings in a Markdown table.
</details>

<details><summary>Full solution</summary>

```sql
-- RUN IN: psql (restored)
SELECT version_num FROM alembic_version;
SELECT count(*) FROM tasks t LEFT JOIN users u ON u.id = t.owner_id WHERE u.id IS NULL;
SELECT count(*) FROM (SELECT transfer_id FROM ledger_entries
  GROUP BY transfer_id HAVING sum(amount) <> 0) x;
```

**Expected output:** migrations at the expected head, zero orphans, zero unbalanced transfers, and a timing table whose total you can compare to RTO. **NOT YET RUN.**

**Common wrong turns:** checking only row counts (misses broken invariants) and excluding detect/decide time from the total.
</details>

### Exercise 5 — Harden backups (time-box: 40 minutes)

Turn the design into actions: enable encryption, place one copy in a separate account with object lock, define retention tiers, and add monitors for stale/failed backups.

<details><summary>Hint 1 — direction</summary>
3-2-1; encryption with a separate key; immutable bucket in another account; retention lifecycle rules; alerts on newest-backup age and `pg_stat_archiver.failed_count`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use the provider's managed backup/PITR if available; otherwise pgBackRest with S3 + object lock. Test that a delete attempt inside the lock window fails.
</details>

<details><summary>Full solution</summary>

```text
Copies: production, backup bucket A (same region), backup bucket B (other account, object lock)
Encryption: separate KMS key, rotate; backups unreadable without it
Retention: daily 14, weekly 12, monthly 12, legal hold overrides
Monitors: newest backup age > RPO+margin; archiver failed_count > 0; size drop > 30%
```

**Expected output:** a written policy plus a monitor that would fire if archiving stopped. **NOT YET RUN** (no cloud/backup target).

**Common wrong turns:** putting the immutable copy in the same account, and encrypting with the app's data key.
</details>

### Exercise 6 — Failover and rejoin (time-box: 60 minutes)

Promote a standby, fence the old primary, reconnect the app, then rejoin the old node with `pg_rewind` and confirm it streams as a standby.

<details><summary>Hint 1 — direction</summary>
Promotion and fencing from Chapter 16; rejoin with `pg_rewind` against the new primary, then `primary_conninfo` + `standby.signal`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Fence before promotion in a scripted drill. Verify `pg_is_in_recovery()` is `false` on the new primary and `true` on the rejoined node after it catches up.
</details>

<details><summary>Full solution</summary>

```bash
# RUN IN: WSL2 (Bash)
pg_ctl promote -D "$PGDATA"                 # on the standby
# fence old primary: stop it or revoke its endpoint
pg_rewind --target-pgdata="$OLD_PGDATA" \
  --source-server="host=new-primary user=replicator dbname=postgres"
pg_ctl start -D "$OLD_PGDATA"
```

```sql
-- RUN IN: psql
SELECT pg_is_in_recovery();   -- f on new primary, t on rejoined standby
```

**Expected output:** the app writes to the new primary; the rejoined node streams and reports `pg_is_in_recovery() = t`. **NOT YET RUN.**

**Common wrong turns:** restarting the old primary before rewinding it, and promoting without fencing.
</details>

### Exercise 7 — Run a game day and write the postmortem (time-box: 90 minutes)

Execute one scenario from Part I.2 on a disposable copy, measure RTO/RPO, and write a blameless postmortem with owned, dated action items.

<details><summary>Hint 1 — direction</summary>
Pick the PITR or failover scenario. Announce a window, assign roles (IC/comms/ops/scribe), and record timestamps as you go.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use the X1 template in Part I.3. Compare actual RTO to the objective and list what went well, what went poorly, and action items with owners/dates.
</details>

<details><summary>Full solution</summary>

```markdown
# Game day outcome
- Scenario: simulated DELETE on a staging copy
- RPO actual: 4 min (WAL archive)
- RTO actual: 34 min (target 30) — MISS
- Invariants: passed after restore
- Actions: [nightly restore drill], [runbook PITR example], [second responder]
```

**Expected output:** a completed postmortem with real timings, a pass/miss against the objective, and action items with owners and dates. **NOT YET RUN.**

**Common wrong turns:** declaring success without invariants, skipping the timeline, and writing action items with no owner.
</details>

## Active recall

Answer before opening the details.

**Basic (1–5)**

<details><summary>1. What is the difference between RPO and RTO?</summary>
RPO is the maximum acceptable data loss (how far back you may restore). RTO is the maximum acceptable downtime (how long until service is restored).
</details>

<details><summary>2. What is the difference between a backup and a replica?</summary>
A backup is an independent past copy you can restore from. A replica is a live mirror that copies the same changes, including mistakes, and reduces node-failure downtime rather than data loss.
</details>

<details><summary>3. What two components does PITR require?</summary>
A base backup plus the continuous WAL archive, replayed to a target time, LSN, xid, or named restore point.
</details>

<details><summary>4. What is `pg_dump` good for?</summary>
A logical, portable backup of one database: version/provider portability and selective restore. It does not provide point-in-time recovery by itself.
</details>

<details><summary>5. What does the 3-2-1 rule mean?</summary>
Three copies of the data, on two different media/providers, with one copy off-site or in a separate account/region.
</details>

**Conceptual (6–10)**

<details><summary>6. Why can archiving appear to work while RPO silently degrades?</summary>
`archive_command` can return success without uploading, or fail and only retry while `failed_count` climbs. Without monitoring archive health and newest-backup age, the effective RPO grows unnoticed.
</details>

<details><summary>7. Why must a restore be validated before cutover?</summary>
A backup can restore yet be wrong: wrong target time, old base, partial dump, or broken constraints. Validation proves integrity, data correctness, and app correctness before users depend on it.
</details>

<details><summary>8. What is split-brain and why is prevention better than repair?</summary>
Two nodes accept writes and diverge. Merging is manual and lossy. Consensus leadership and fencing prevent it; repair cannot reliably reconstruct intended history.
</details>

<details><summary>9. Why is object lock important for backups?</summary>
It makes copies immutable for a retention window, so ransomware or a stolen admin key cannot delete the recovery history your RPO/RTO depend on.
</details>

<details><summary>10. What is the RTO budget and why split it?</summary>
RTO is a time budget covering detect, decide, provision, restore, verify, and redirect. Splitting it shows which phase blows the target so you fix the right thing.
</details>

**Coding (11–13)**

<details><summary>11. How do you take a consistent logical backup?</summary>
`pg_dump -Fc -d "$URL" -f backup.dump`, which uses a repeatable-read snapshot so all tables are from one instant. Restore into a new DB with `pg_restore -j`.
</details>

<details><summary>12. How do you target a named restore point?</summary>
`SELECT pg_create_restore_point('before_price_migration');` then set `recovery_target_name = 'before_price_migration'` and `recovery_target_action = 'promote'`.
</details>

<details><summary>13. How do you rejoin an old primary after failover?</summary>
Fence it, stop it, run `pg_rewind` against the new primary, configure `primary_conninfo` and `standby.signal`, then start it as a standby.
</details>

**Real-world scenario (14–15)**

<details><summary>14. A developer deletes a table in production at 10:42. What do you do first?</summary>
Freeze writes to stop further damage and copying to replicas, notify the incident commander, identify the last good target time, then restore base + WAL to a separate instance and validate before redirecting.
</details>

<details><summary>15. Your newest base backup is 20 hours old and the RTO is 30 minutes. What is the risk?</summary>
Long WAL replay extends the restore phase and can miss the RTO. Mitigate with more frequent base backups, an extra backup before risky changes, and a pre-warmed target; measure in a drill.
</details>

**Explain it to a child (16)**

<details><summary>16. Explain disaster recovery <span aria-hidden="true">🧸</span></summary>
Disaster recovery is a fire drill for your app. You keep copies of your important papers in more than one place (backups), you know how to get back to how things looked this morning (PITR), you decide how many papers you can lose (RPO) and how long you can stay closed (RTO), and you practise the whole thing (game day) so the real emergency is not the first time.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Write the RPO/RTO budget; explain backup vs replica. |
| **Day 3** | Take a logical dump, restore into a new DB, run the invariant checks. |
| **Day 7** | Enable WAL archiving and verify `pg_stat_archiver`. |
| **Day 14** | Run the PITR drill to a timestamp and to a named restore point. |
| **Day 30** | Harden backups: encryption, object lock, retention, stale-backup alert. |
| **Day 60** | Run a game day (X1), measure RTO, and write the postmortem with action items. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 17-001 | Disaster recovery | Restoring service and data after a major failure |
| 17-002 | RPO | Maximum acceptable data loss, expressed as time |
| 17-003 | RTO | Maximum acceptable downtime before service returns |
| 17-004 | Backup vs replica | Backup is a restorable past copy; replica mirrors changes including mistakes |
| 17-005 | Logical backup | Object-level export via `pg_dump`; portable, selective |
| 17-006 | Physical backup | Byte-level copy of the data directory (`pg_basebackup`) |
| 17-007 | WAL archiving | Copying completed WAL segments to durable storage |
| 17-008 | PITR | Base backup + WAL replay to a chosen target |
| 17-009 | Recovery target | Time, LSN, xid, or named point where replay stops |
| 17-010 | `recovery_target_action` | Action at target end, e.g. `promote` |
| 17-011 | `pg_rewind` | Resync an old primary to a new one before rejoining |
| 17-012 | 3-2-1 rule | 3 copies, 2 media, 1 off-site |
| 17-013 | Object lock / WORM | Immutable storage resisting deletion or overwrite |
| 17-014 | Blast radius | Scope a failure or compromise can damage |
| 17-015 | Restore validation | Proving integrity, data invariants, and app correctness |
| 17-016 | RTO budget | Per-phase time split (detect/decide/restore/verify/redirect) |
| 17-017 | `pg_stat_archiver` | Shows archived/failed WAL counts and last archival |
| 17-018 | Pilot light | Minimal core running, scaled up on disaster |
| 17-019 | Warm standby | Scaled-down copy always running for fast recovery |
| 17-020 | Blameless postmortem | Systems-focused review with owned, dated action items |

Deck export: [`book/revision/17-disaster-recovery.tsv`](../revision/17-disaster-recovery.tsv).

## Quick reference

### Position the objectives

| Question | Term | Example |
|---|---|---|
| How much data can we lose? | RPO | 5 minutes |
| How long can we be down? | RTO | 30 minutes |
| How do we meet RPO? | WAL archiving + base backups | `archive_timeout=60s` |
| How do we meet RTO? | pre-warmed target + rehearsed restore | drill ≤ 30 min |

### Backup commands

```bash
# RUN IN: Any shell
pg_dump -Fc -d "postgresql://app:***@localhost:5433/app" -f backups/app.dump
createdb -h localhost -p 5433 -U app app_restore
pg_restore -d "postgresql://app:***@localhost:5433/app_restore" -j 4 backups/app.dump
pg_dumpall --globals-only -f backups/globals.sql
```

```bash
# RUN IN: WSL2 (Bash)
pg_basebackup -h primary -U replicator -D /backups/base -Ft -z -P -Xs
pg_verifybackup /backups/base-manifest
```

### WAL / recovery settings

```text
wal_level = replica
archive_mode = on
archive_timeout = 60s
archive_command = 'test ! -f /archive/%f && cp %p /archive/%f'

restore_command = 'cp /archive/%f %p'
recovery_target_time = '2026-12-13 10:41:00+00'
recovery_target_action = 'promote'
```

### Restore checklist

- [ ] Restore into a **new** target, never over production first.
- [ ] Migrations at expected head (`alembic_version`).
- [ ] Row counts within expected range.
- [ ] No orphaned foreign keys.
- [ ] Ledger/business invariants hold.
- [ ] No invalid (`NOT convalidated`) constraints.
- [ ] App smoke test passes.
- [ ] Timings recorded per phase against RTO.

### Incident checklist

- [ ] Severity assigned; IC/comms/ops/scribe named.
- [ ] Scope confirmed (one DB or many; deploy correlated?).
- [ ] Writes frozen if corruption is suspected.
- [ ] Last good target time recorded.
- [ ] Out-of-band status updates on a cadence.
- [ ] Postmortem within 48 hours; action items owned and dated.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [PostgreSQL — Backup and restore](https://www.postgresql.org/docs/current/backup.html) | Backup strategies | The primary reference | 🟡 |
| [PostgreSQL — Continuous archiving and PITR](https://www.postgresql.org/docs/current/continuous-archiving.html) | WAL archiving and recovery | The PITR drill | 🟡 |
| [PostgreSQL — `pg_dump`](https://www.postgresql.org/docs/current/app-pgdump.html) | Logical backups | Restore options | 🟡 |
| [PostgreSQL — `pg_restore`](https://www.postgresql.org/docs/current/app-pgrestore.html) | Restoring archives | `--clean`, `-j` | 🟡 |
| [PostgreSQL — `pg_basebackup`](https://www.postgresql.org/docs/current/app-pgbasebackup.html) | Physical base backups | PITR starting point | 🟡 |
| [PostgreSQL — `pg_verifybackup`](https://www.postgresql.org/docs/current/app-pgverifybackup.html) | Backup verification | Prove a base backup | 🟡 |
| [PostgreSQL — `pg_rewind`](https://www.postgresql.org/docs/current/app-pgrewind.html) | Rejoining a former primary | Post-failover rejoin | 🟡 |
| [PostgreSQL — `pg_stat_archiver`](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-ARCHIVER) | Archiver health | Silent-failure detection | 🟡 |
| [PostgreSQL — WAL internals](https://www.postgresql.org/docs/current/wal-intro.html) | Write-ahead logging | Why PITR works | 🟡 |
| [pgBackRest](https://pgbackrest.org/) | Production backup tool | Verification, encryption, retention | 🟡 |
| [wal-g](https://github.com/wal-g/wal-g) | WAL shipping to object storage | Alternative to pgBackRest | 🟡 |
| [AWS — S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) | Immutable storage | Ransomware resistance | 🟡 |
| [Google Cloud — Backup and DR](https://cloud.google.com/sql/docs/postgres/backup-recovery) | Managed PITR | The concrete cloud shape | 🟢 |
| [Google SRE — Postmortem culture](https://sre.google/sre-book/postmortem-culture/) | Blameless reviews | Turning incidents into improvements | 🟢 |
| [Google SRE — Managing incidents](https://sre.google/sre-book/managing-incidents/) | Roles and command | Incident structure | 🟡 |
| [PagerDuty — Incident response](https://response.pagerduty.com/) | Runbooks and severity | Practical templates | 🟢 |
| [NIST SP 800-34](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final) | Contingency planning | Formal BC/DR guidance | 🟡 |
| [AWS — Backup and restore](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html) | DR tiers | Pilot light/warm standby | 🟡 |
| [CISA — Ransomware guide](https://www.cisa.gov/stopransomware) | Backup hardening | Real threat model | 🟢 |
| [GitHub — Postmortem template](https://github.com/dastergon/postmortem-templates) | Postmortem formats | Pick a starting template | 🟢 |

## Next

Chapter 18 turns to **advanced architecture**: the dependency rule, layered and clean architecture, repositories, services and units of work, domain modelling, the modular monolith with enforced boundaries, architecture tests, and architecture decision records. Recovery keeps you alive; architecture keeps the system changeable so you never need heroic recovery in the first place.
