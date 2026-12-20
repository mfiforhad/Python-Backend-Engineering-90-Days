# 17 — Disaster Recovery & Business Continuity

> **You are here:** Stage 5 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops/README.md) → [14 Observability](14-observability/README.md) → [15 Performance & Load Testing](15-performance-load-testing.md) → [16 Database Scaling & HA](16-database-scaling-ha.md) → **17 Disaster Recovery** → 18 Advanced Architecture
>
> **Roadmap reference:** [Part 17 — Disaster Recovery and Business Continuity](../archive/Python-Backend-Engineering-90-Days.md#part-17-disaster-recovery-and-business-continuity)
>
> **Tier:** 🟡 Professional · **Time:** 14–18 hours · **Prerequisite chapters:** `04`, `10`, `11`, `13`, `14`, `15`, `16`

## What you will build

Chapter 16 taught you to keep serving when a node dies. This chapter answers the harder question: **what happens when the data itself is lost or wrong?** A replica copies a `DELETE`. A failover cannot undo a bad migration. Recovery is a separate discipline with its own vocabulary, its own artifacts, and its own drills.

You will build a **disaster-recovery plan you can actually execute**, not a slide deck:

1. **The DR vocabulary** — RPO, RTO, backup vs replica, recovery tiers. You will write the numbers down and design to them.
2. **Logical and physical backups** — `pg_dump`/`pg_restore` for portable dumps, `pg_basebackup` plus WAL archiving for point-in-time recovery.
3. **A tested PITR drill** — base backup, WAL archive, a simulated bad `DELETE`, and a restore to five minutes before it.
4. **Restore validation** — a checklist that proves the restored copy is usable, not just present.
5. **Backup hardening** — encryption, blast-radius isolation, object lock, retention tiers, and the 3-2-1 rule.
6. **Failover and rejoin** — promoting a standby (Chapter 16) and safely rejoining the old primary with `pg_rewind`.
7. **Incident response** — severity, roles, runbooks, and status communication.
8. **Business continuity** — manual workarounds, out-of-band comms, and dependency review.
9. **A game day (X1)** — inject failures, practice recovery, measure the real RTO, and write a blameless postmortem.

```text
task-api/
├── deploy/
│   └── dr/
│       ├── backup.sh                 # NEW: nightly base backup + WAL prune
│       ├── restore-pitr.md           # NEW: step-by-step PITR runbook
│       ├── verify-restore.sh         # NEW: row counts + invariants
│       └── retention.md              # NEW: policy and legal holds
├── docs/
│   ├── dr-plan.md                    # NEW: RPO/RTO, tiers, owners
│   ├── runbooks/
│   │   ├── database-unavailable.md   # NEW
│   │   └── data-corruption.md        # NEW
│   └── postmortems/
│       └── 2026-12-13-game-day.md    # NEW: filled after X1
└── tests/
    └── test_restore_invariants.py    # NEW: checks a restored database
```

By the end you will:

- State an RPO and RTO and name the mechanism that meets each.
- Take, verify, and restore both logical and physical backups.
- Recover a database to a chosen timestamp with WAL replay.
- Prove a restore is correct with counts and business invariants.
- Harden backups against deletion, theft, and ransomware.
- Run a failover and rejoin the old primary without data divergence.
- Lead or support an incident with roles, a runbook, and a timeline.
- Run a game day and turn it into action items with owners.

## Why it matters

A bank keeps its ledgers in a vault, but it still plans for the day the vault fails.

- **A backup** is a copy of the ledgers stored in another building. It is useless until someone proves it opens.
- **Point-in-time recovery (PITR)** is rewinding the security tape to 10:42 a.m., just before the teller made the bad entry.
- **RPO** (recovery point objective) is how much footage you can afford to lose. **RTO** (recovery time objective) is how long the bank may stay closed.
- **Replication** is a second vault in the same building that records changes at the same moment. When the teller writes a fraudulent line, the second vault records it too. That is why a replica is **not** a backup.
- **A game day** is practicing the robbery response when nothing is on fire. The first real incident is the worst time to invent the plan.

The uncomfortable truth: most "backup" incidents are not hardware failures. They are a `DELETE` missing its `WHERE`, a migration that dropped a column, a compromised credential, or a storage bucket deleted by a script. Those spread instantly to replicas. Only an independent, versioned copy and a rehearsed restore save you.

This chapter is deliberately less about writing new application code and more about **operational proof**. The exercises are drills. The deliverable is confidence backed by evidence: "We restored to 10:37 a.m. in 22 minutes and the invariants held."

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Disaster recovery (DR)** | Restoring service and data after a major failure | region loss, corruption |
| **Business continuity (BC)** | Keeping critical operations going during a disaster | manual workarounds |
| **Backup** | An independent copy you can restore from | `pg_dump` file |
| **Restore** | Loading a backup back into a usable database | `pg_restore` |
| **Replica** | A live copy that follows the primary | streaming standby |
| **RPO** | Recovery point objective: max acceptable data loss | 5 minutes |
| **RTO** | Recovery time objective: max acceptable downtime | 30 minutes |
| **MTTR** | Mean time to recover | 45 minutes |
| **RTO budget** | Time split across detect, decide, restore, verify | must sum ≤ RTO |
| **Logical backup** | Object-level export of schema and data | `pg_dump` |
| **Physical backup** | Byte-level copy of the data directory | `pg_basebackup` |
| **Base backup** | A full physical starting point for PITR | data directory |
| **WAL** | Write-ahead log of every change | archive segments |
| **WAL archiving** | Copying completed WAL segments to durable storage | `archive_command` |
| **PITR** | Point-in-time recovery: replay WAL to a timestamp | `recovery_target_time` |
| **Recovery target** | The moment or transaction to stop replay | timestamp, LSN, xid |
| **Recovery window** | How far back you can restore | base backup age |
| **`pg_rewind`** | Resync an old primary to a new one after failover | rejoin |
| **Snapshot** | Storage-level point-in-time copy | EBS snapshot |
| **Full backup** | Whole dataset | weekly base backup |
| **Incremental backup** | Changes since the last backup | pgBackRest incremental |
| **Differential backup** | Changes since the last full | tool-specific |
| **Retention** | How long copies are kept | 30/90/365 days |
| **Legal hold** | A freeze that overrides retention | litigation |
| **3-2-1 rule** | 3 copies, 2 media, 1 off-site | survives site loss |
| **Object lock / WORM** | Write-once storage that resists deletion | S3 Object Lock |
| **Blast radius** | Scope a failure can damage | one account/region |
| **Restore drill** | A rehearsal of restoring from backup | timed exercise |
| **Verification** | Proving a backup is readable and correct | checksums, counts |
| **Failover** | Switching to a standby | Chapter 16 |
| **Fencing** | Stopping the old primary from writing | avoid split-brain |
| **Split-brain** | Two writers diverging | data conflict |
| **Pilot light** | Minimal core running, scale up on disaster | DR tier |
| **Warm standby** | Scaled-down copy always running | DR tier |
| **Active-active** | Serving from multiple sites | expensive |
| **Incident commander** | Coordinates response and decisions | role |
| **Comms lead** | Owns stakeholder updates | role |
| **Runbook** | Step-by-step response procedure | `database-unavailable.md` |
| **Game day** | Planned failure injection to test recovery | X1 |
| **Postmortem** | Blameless review with action items | timeline + causes |
| **Error budget** | Allowed unreliability before freezing changes | SLO math |

## Before you start

Use the `task-api` project from Chapters 05–16. The database is PostgreSQL 19 via Docker Compose on host port `5433`. This chapter also uses shell scripts (`bash`), so Git Bash or WSL2 is the easiest place to run them on Windows.

Environment during authoring: Windows, Python 3.13.7, uv 0.12.7, Docker 29.8.2 installed but **not running**. No database server, backup target, or second node was available, so every backup/restore/failover command below is labeled **NOT YET RUN**. The RPO/RTO arithmetic and the restore-invariant *logic* were run as pure-Python probes (see `PROGRESS.md`).

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv run python --version
uv run pytest -q -m "not e2e"
```

When Docker is available:

```bash
# RUN IN: Any shell
docker compose up -d db
uv run alembic upgrade head
```

> **NOT YET RUN** (Docker daemon unavailable). When you run these, record the real output in your own tracker. Do not paste a restore command into a production console, especially `pg_restore --clean`, before reading what it deletes.

---

## Part A — 🟡 The recovery vocabulary and the plan

### A.1 RPO, RTO, and the budget between them

Two numbers decide every DR design:

- **RPO** — how much data you can lose, expressed as time. "At most 5 minutes of committed work."
- **RTO** — how long service may be down. "Back within 30 minutes."

```mermaid
flowchart LR
    B["Last good backup<br/>(RPO measured here)"] --> D["Disaster"]
    D --> R["Service restored<br/>(RTO measured here)"]
    D -. "detect + decide" .-> M["Mitigation"]
    M --> R
```

*Caption: RPO is the gap before the disaster; RTO is the gap after it. Both are business decisions, not engineering preferences.*

RTO is not one number; it is a budget you must fit:

| Phase | Question | Typical share |
|---|---|---|
| Detect | How fast do we know it is broken? | minutes |
| Decide | Who authorizes a restore or failover? | minutes |
| Provision | Is a target environment ready? | minutes–hours |
| Restore | Transfer + replay the data | minutes–hours |
| Verify | Prove the data and app work | minutes |
| Redirect | Point clients at the new system | minutes |

If those shares sum to more than the RTO, the design fails even though every step "works." Write the budget down.

| RPO | Mechanism | Typical RTO |
|---|---|---|
| Hours | Daily `pg_dump` | hours |
| Minutes | WAL archiving + PITR | tens of minutes |
| Seconds | Synchronous replication + automated failover | minutes |
| Near-zero | Multi-region active-active | seconds, very costly |

### A.2 Backup is not replication

| | Backup | Replica |
|---|---|---|
| Purpose | recover from history | serve reads / survive node loss |
| Copies mistakes | no (you choose a past point) | **yes** (it applies the same changes) |
| Changes over time | discrete versions | continuous mirror |
| Protects against | corruption, bad delete, ransomware | hardware/node failure |
| Restores an old state | yes (PITR) | only by going forward |

A replica reduces **downtime**; a backup reduces **data loss**. You need both, and the replica cannot replace the backup.

### A.3 Write the plan

```markdown
# FILE: docs/dr-plan.md
# Disaster Recovery Plan (Task API)

## Objectives
- RPO: 5 minutes (WAL archiving every 60s; base backup nightly)
- RTO: 30 minutes (restore to a pre-warmed target + verify + redirect)

## Data
- PostgreSQL 19, primary + one replica (Chapter 16).
- Object storage for files (Chapter 11): versioned, replicated per provider.
- Redis: cache only, not a source of truth; rebuild from DB.

## Backups
- Nightly logical dump (`pg_dump -Fc`) for portability, retained 14 days.
- Continuous WAL + weekly physical base backup for PITR, retained 35 days.
- Monthly archive retained 12 months; legal holds override expiry.
- All copies encrypted; one copy in a separate account/region with object lock.

## Owners
- Restore decision: on-call lead + engineering manager.
- Comms: incident comms lead.
- Backup verification: platform on-call, every Monday.

## Drills
- Restore drill monthly; full game day quarterly (X1).
- Success = RTO met, invariants pass, postmortem filed within 48h.
```

### A.4 Checkpoint

- [ ] RPO and RTO are written with a business owner's agreement.
- [ ] The RTO budget is split across phases and sums within the target.
- [ ] You can explain why a replica is not a backup.
- [ ] Every data store (DB, files, cache) has a documented recovery story.

---

## Part B — 🟡 Logical backups with `pg_dump`

### B.1 What a logical backup is

`pg_dump` reads the database through a consistent snapshot and writes SQL or a custom archive. It is **portable** (restore into another version, another provider), **selective** (one table, one schema), and **human-inspectable** in plain mode. It is also **slow** for very large databases and does not support point-in-time recovery by itself.

```bash
# RUN IN: Any shell (Git Bash or WSL2 recommended on Windows)
pg_dump \
  --format=custom \
  --file=backups/app-2026-12-13.dump \
  --dbname="postgresql://app:***@localhost:5433/app"
```

- **`--format=custom`** (`-Fc`): compressed, supports parallel restore and selective restore.
- **`--format=plain`** (default): SQL text, greppable, but slow and awkward for large data.
- **`--format=directory`** (`-Fd`): one file per table, parallel with `-j`.

A **consistent** dump matters. `pg_dump` uses a repeatable-read snapshot, so all tables are from the same instant even while traffic writes. Do not split one logical backup into several `pg_dump` invocations against a live database and assume they are mutually consistent.

### B.2 Restoring

```bash
# RUN IN: Any shell
createdb \
  --host=localhost --port=5433 --username=app \
  app_restore

pg_restore \
  --dbname="postgresql://app:***@localhost:5433/app_restore" \
  --jobs=4 \
  --verbose \
  backups/app-2026-12-13.dump
```

- Restore into a **new** database first; verify; then decide whether to swap.
- `--jobs=4` parallelizes a directory/custom restore.
- `--clean --if-exists` drops objects before recreating them — **dangerous** against a live database. Use it only on the disposable target.
- `--no-owner --no-privileges` helps when roles differ between source and target.

Roles are not in a single-database dump. Capture them separately:

```bash
# RUN IN: Any shell
pg_dumpall --globals-only --file=backups/globals.sql
```

### B.3 Dumps are not enough for RPO

A nightly `pg_dump` gives an RPO of up to 24 hours. If the business says "we can lose five minutes," a nightly dump alone cannot meet it. You need **WAL archiving** (Part C) on top of a physical base backup.

**NOT YET RUN** (no database server available). When you run these, record dump size, restore duration, and the target database name.

### B.4 Checkpoint

- [ ] You can explain the difference between logical and physical backups.
- [ ] You restore into a new database, never over the live one first.
- [ ] Roles/globals are captured separately.
- [ ] You know a nightly dump does not meet a five-minute RPO.

---

## Part C — 🟡 Physical backups and WAL archiving

### C.1 Why physical plus WAL

A physical backup copies the data directory. On its own it is a snapshot. Combined with the **write-ahead log**, it becomes a replayable history: restore the base, then replay WAL forward to any moment before the last archived segment.

```mermaid
flowchart LR
    BB["Base backup<br/>Sunday 00:00"] --> R["Restore to target"]
    W1["WAL 00:00 → 10:41"] --> R
    R --> P["Replay to 10:41<br/>before the DELETE"]
    P --> V["Verify invariants"]
```

*Caption: PITR = base backup + every WAL segment up to the target; without the WAL, you can only return to the base.*

### C.2 Enable WAL archiving

```text
# FILE: postgresql.conf (primary)
wal_level = replica
archive_mode = on
archive_timeout = 60s
archive_command = 'test ! -f /var/lib/postgresql/archive/%f && cp %p /var/lib/postgresql/archive/%f'
```

- **`wal_level = replica`** keeps enough information for physical replication and archiving. (`logical` is only needed for logical decoding.)
- **`archive_mode = on`** enables the archiver process.
- **`archive_timeout = 60s`** forces a segment switch so low-traffic systems still archive (and therefore bound RPO) within a minute.
- **`archive_command`** must return **non-zero on failure** so PostgreSQL retries. The `test ! -f ... && cp` form avoids silently overwriting a complete segment.

Production tools do this better than a shell `cp`: **pgBackRest**, **wal-g**, or your cloud provider's managed PITR. They verify checksums, retry, compress, encrypt, and upload off-host. Use one; understand the shell version so you know what it replaces.

```sql
-- RUN IN: psql (primary) -- confirm archiving works
SELECT pg_switch_wal();
SELECT archived_count, failed_count, last_archived_wal, last_failed_wal
FROM pg_stat_archiver;
```

`failed_count` climbing means the archive command is broken and your RPO is quietly growing. Alert on it.

### C.3 Take a base backup

```bash
# RUN IN: WSL2 (Bash)
pg_basebackup \
  --host=primary --username=replicator \
  --pgdata=/backups/base-2026-12-13 \
  --format=tar --gzip --checkpoint=fast --progress \
  --wal-method=stream
```

- **`--wal-method=stream`** includes the WAL needed to make the base backup consistent.
- **`--checkpoint=fast`** starts a checkpoint immediately instead of waiting.
- **`--format=tar --gzip`** produces a portable archive.

Verify the base backup where supported:

```bash
# RUN IN: Any shell (PostgreSQL 13+)
pg_verifybackup /backups/base-2026-12-13-manifest
```

### C.4 Know your recovery window

Your oldest restorable point is the **oldest retained base backup**; your newest is the head of the WAL archive. If either is missing, PITR to that range fails.

- Keep at least **two** base backups so one bad backup does not erase your window.
- Monitor the **age of the newest base backup** and the **lag of the newest archived WAL**.
- Prune WAL only after the base backup that needs it has expired.

**NOT YET RUN** (no server/archive). This is the single most common DR failure: archiving was "enabled" but never verified, and the restore fails at the WAL step.

### C.5 Checkpoint

- [ ] `wal_level`, `archive_mode`, and `archive_command` are set and verified.
- [ ] `pg_stat_archiver` shows a low, stable `failed_count`.
- [ ] A base backup exists and verifies.
- [ ] You can state the oldest and newest restorable timestamps.

---

## Part D — 🟡 The PITR drill

### D.1 The scenario

Someone ran `DELETE FROM tasks;` at 10:42 on staging. It replicated to the standby within milliseconds. You need the database as it was at **10:41**, and you must prove it.

### D.2 Restore and replay

On a **separate host or container**, restore the most recent base backup from before 10:42 into a fresh data directory. Then configure recovery:

```text
# FILE: /var/lib/postgresql/data/postgresql.conf (restore target)
restore_command = 'cp /archive/%f %p'
recovery_target_time = '2026-12-13 10:41:00+00'
recovery_target_action = 'promote'
```

Create the recovery signal and start:

```bash
# RUN IN: WSL2 (Bash) on the restore target
touch "$PGDATA/recovery.signal"
pg_ctl start -D "$PGDATA" -l /tmp/pitr.log
tail -f /tmp/pitr.log
```

PostgreSQL replays WAL until the target time, then promotes. Watch for `recovery stopping before ...` and `database system is ready to accept connections`.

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

## Part E — 🟡 Restore validation and RTO measurement

### E.1 The restore is the deliverable

A backup that restores but is wrong is worse than no backup, because it creates false confidence. Validation has three layers:

1. **Integrity** — the dump/backup is complete and uncorrupted.
2. **Data correctness** — counts, constraints, and business invariants hold.
3. **Application correctness** — the app can read and write against it.

### E.2 A reusable validation checklist

```sql
-- RUN IN: psql (restored database)
-- 1. Migrations applied cleanly
SELECT version_num FROM alembic_version;

-- 2. Core row counts within an expected range
SELECT
  (SELECT count(*) FROM users)  AS users,
  (SELECT count(*) FROM tasks)  AS tasks,
  (SELECT count(*) FROM orders) AS orders;

-- 3. No orphaned foreign keys
SELECT count(*) AS orphan_tasks
FROM tasks t LEFT JOIN users u ON u.id = t.owner_id
WHERE u.id IS NULL;

-- 4. Money invariants: every transfer debits and credits equal amounts
SELECT count(*) AS unbalanced_transfers
FROM (
  SELECT transfer_id, sum(amount) AS net
  FROM ledger_entries
  GROUP BY transfer_id
  HAVING sum(amount) <> 0
) x;

-- 5. Constraints are valid, not just present
SELECT conname
FROM pg_constraint
WHERE NOT convalidated;
```

### E.3 Automated invariants

```python
# FILE: tests/test_restore_invariants.py (shape)
from sqlalchemy import text


async def test_migrations_at_head(restored_session):
    version = (await restored_session.execute(
        text("SELECT version_num FROM alembic_version")
    )).scalar_one()
    assert version  # compare to the expected head revision


async def test_no_orphan_tasks(restored_session):
    count = (await restored_session.execute(text(
        "SELECT count(*) FROM tasks t "
        "LEFT JOIN users u ON u.id = t.owner_id WHERE u.id IS NULL"
    ))).scalar_one()
    assert count == 0


async def test_ledger_balances(restored_session):
    rows = (await restored_session.execute(text(
        "SELECT transfer_id, sum(amount) AS net "
        "FROM ledger_entries GROUP BY transfer_id HAVING sum(amount) <> 0"
    ))).all()
    assert rows == []
```

Run these against the restored copy before redirecting production.

### E.4 Measure the real RTO

Record each phase with timestamps:

| Phase | Started | Ended | Duration |
|---|---|---|---|
| Detected | 10:44 | 10:46 | 2 min |
| Decided | 10:46 | 10:49 | 3 min |
| Provisioned target | 10:49 | 10:55 | 6 min |
| Restored base + WAL | 10:55 | 11:12 | 17 min |
| Verified invariants | 11:12 | 11:16 | 4 min |
| Redirected traffic | 11:16 | 11:18 | 2 min |
| **Total** | 10:44 | 11:18 | **34 min** |

If the total exceeds the RTO, you now know **which phase** to fix. That is the value of measuring instead of assuming.

### E.5 Checkpoint

- [ ] You have a validation checklist that covers integrity, data, and app.
- [ ] Invariants run automatically against a restored copy.
- [ ] You recorded a real restore duration per phase.
- [ ] You know the biggest contributor to RTO and a plan to shrink it.

---

## Part F — 🟡 Backup security, retention, and ransomware

### F.1 The 3-2-1 rule

- **3** copies of the data (production + at least two backups).
- **2** different storage types or providers.
- **1** copy off-site / in a separate account or region.

A backup on the same disk, host, or cloud account as production is not a backup against account compromise. An attacker with the production credential can delete it.

### F.2 Encryption and access

- **Encrypt at rest and in transit.** The backup contains every secret, message, and personal record.
- Use a **separate key** from application data so a compromised app key does not open the backup.
- Store backups with **least privilege**: a backup writer that can write but not list/delete, and a restore reader used only during drills.
- **Audit every read.** Restoring is rare; an unusual backup read is a signal.
- Never log backup credentials or embed them in scripts committed to Git.

### F.3 Immutable storage

Ransomware specifically hunts backups. Modern protection is storage that cannot be overwritten or deleted for a retention window:

- **S3 Object Lock** in compliance or governance mode.
- **Azure Blob immutable storage** and **GCS retention policies / bucket lock**.
- **WORM** tape or a managed immutable backup vault.

An immutable copy means even a stolen admin key cannot erase history before the lock expires. Pair it with a separate account/region so the blast radius of one compromised credential is small.

### F.4 Retention tiers

```markdown
# FILE: deploy/dr/retention.md
- Daily: 14 days (fast restore, recent mistakes)
- Weekly: 12 weeks (monthly-ish coverage)
- Monthly: 12 months (compliance, audits)
- Yearly: 7 years (regulatory, if applicable)
- Legal hold: override expiry until released by legal
```

Retention is a policy with a deletion process you **test**. A policy nobody executes grows cost; an unmonitored expiry deletes evidence. Test both directions: that old backups expire, and that held backups do not.

### F.5 Detect silent backup failure

The dangerous failure is the backup that stopped working two months ago. Monitor:

- Age of the newest successful backup.
- `pg_stat_archiver.failed_count` and last archived WAL.
- Size trend (a sudden drop means the dump changed or truncated).
- A **synthetic restore** on a schedule (see game day).

Alert when "newest good backup" exceeds RPO plus margin.

### F.6 Checkpoint

- [ ] 3-2-1 is satisfied, with one off-site copy.
- [ ] Backups are encrypted with a separate key and least-privilege access.
- [ ] At least one copy is immutable for the retention window.
- [ ] Retention tiers and a tested deletion process exist.
- [ ] A monitor alerts on stale or failed backups.

---

## Part G — 🟡 Failover and rejoin (continuing Chapter 16)

### G.1 Failover is part of DR, not all of it

Chapter 16 covered promotion and fencing. In a DR context, add the **recovery** step: the old primary must rejoin safely.

### G.2 Rejoin the old primary

After promoting a standby, the old primary may have committed writes the new primary never saw. Blindly restarting it as a standby can fork history. `pg_rewind` makes the old primary's data files consistent with the new primary before it streams:

```bash
# RUN IN: WSL2 (Bash) on the old primary, stopped
pg_rewind \
  --target-pgdata=/var/lib/postgresql/data \
  --source-server="host=new-primary port=5432 user=replicator dbname=postgres"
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

## Part H — 🟡 Incident response

### H.1 The response loop

```mermaid
flowchart LR
    D["Detect"] --> T["Triage"]
    T --> M["Mitigate"]
    M --> R["Recover"]
    R --> P["Postmortem"]
    P --> I["Improve"]
    I -.-> D
```

*Caption: respond to stop the bleeding, recover to restore service, then improve so the same failure is cheaper next time.*

### H.2 Severity and roles

| Severity | Meaning | Example |
|---|---|---|
| SEV1 | Total outage or data loss risk | primary down, corruption spreading |
| SEV2 | Major degradation | checkout failing for many users |
| SEV3 | Partial degradation | one endpoint slow |
| SEV4 | Minor/cosmetic | a dashboard wrong |

Roles scale with severity. For a SEV1:

- **Incident commander (IC)** — owns the timeline, decisions, and delegation; does not debug.
- **Ops lead** — runs the technical mitigation (restore, failover).
- **Comms lead** — updates stakeholders and the status page on a cadence.
- **Scribe** — records timestamps, hypotheses, and decisions.

One person can wear several hats on a small team, but the IC must not also be deep in a shell — someone has to keep the whole picture.

### H.3 Runbook: database unavailable

```markdown
# FILE: docs/runbooks/database-unavailable.md
# Database unavailable

## Symptoms
- API 5xx rate > 5%; `connection refused` or pool timeouts.
- `/health/ready` failing on the DB probe.

## First 5 minutes
1. Confirm scope: one DB or all? Check provider status page.
2. Check `pg_isready`, connections, disk, and recent deploys.
3. If a deploy correlates, roll back (Chapter 13).
4. If the primary is dead and a healthy standby exists, follow failover (Chapter 16).
5. If data is corrupt or lost, FREEZE WRITES and open the PITR runbook.

## Data-corruption rule
- Stop writes immediately; do not let the replica receive more bad changes.
- Identify the last good timestamp (audit/logs) and record it.
- Choose target: PITR timestamp or named restore point.
- Restore to a NEW instance; validate (Part E); then redirect.
```

### H.4 Runbook: data corruption

```markdown
# FILE: docs/runbooks/data-corruption.md
1. Freeze writes (read-only mode) and notify the IC.
2. Preserve evidence: snapshot logs, the corrupt rows, the offending query.
3. Determine RPO/target time; confirm with the business if ambiguous.
4. Restore base backup + WAL to a separate instance (Part D).
5. Run invariants (Part E); reconcile any gap with the business.
6. Redirect traffic; re-enable writes.
7. File a postmortem; add the guardrail that would have prevented it.
```

### H.5 Communication

- Use **out-of-band** channels (status page, phone tree, separate chat) that do not depend on the failed system.
- Update on a **cadence** ("next update in 15 minutes"), even when there is no news.
- Say what users can do (workaround) before explaining the cause.

### H.6 Checkpoint

- [ ] SEV levels and roles are defined.
- [ ] A "database unavailable" runbook exists and names the first steps.
- [ ] A "data corruption" runbook freezes writes and chooses a target.
- [ ] Out-of-band comms and a status page exist.

---

## Part I — 🟡 Business continuity and the X1 game day

### I.1 Business continuity is broader than the database

- **Critical services and dependencies**: identify what must keep working and what it depends on (auth, payments, email, storage, DNS).
- **Manual workarounds**: if checkout is down, can support take orders by phone? Document it.
- **Cross-training**: at least two people can restore the database and run failover.
- **Vendor review**: what happens if a third party (payment, email, cloud region) is down?
- **Out-of-band comms**: status page, phone tree, a chat that is not self-hosted on the failing platform.

### I.2 Game day (Project X1)

A game day injects real failures in a controlled window and measures the response. Candidates:

1. Kill the primary; practise failover and rejoin.
2. Corrupt data (on a copy) and practise PITR.
3. Revoke and rotate a secret.
4. Deploy a known-bad build; practise rollback.
5. Block an external API; verify the circuit breaker and degradation.
6. Fill the disk; observe alerts and the runbook.
7. Restore a backup into a clean environment and time it.

### I.3 The X1 deliverable

```markdown
# FILE: docs/postmortems/2026-12-13-game-day.md
# X1 Game Day — Database loss

## Scenario
Simulated `DELETE FROM tasks;` on a staging copy at 10:42 UTC.

## Objectives
- Meet RPO 5 min and RTO 30 min.
- Prove invariants after restore.

## Timeline
- 10:44 detected (alert: 5xx)
- 10:46 IC assigned; writes frozen
- 10:49 target time chosen: 10:41
- 10:55 restore started
- 11:12 restore complete
- 11:16 invariants passed
- 11:18 traffic redirected
- RTO actual: 34 min (target 30) — MISS

## What went well
- Alert fired within 2 minutes; runbook was followed.

## What went poorly
- Base backup was 20 hours old; WAL replay took longer than expected.
- Only one person knew the PITR target syntax.

## Root causes / contributing factors
- No recent base backup during the drill window.
- Runbook lacked a copy-paste example.

## Action items
- [ ] Nightly base backup verification + weekly restore drill (owner: platform, due +7d)
- [ ] Add a tested PITR example to the runbook (owner: docs, due +3d)
- [ ] Cross-train a second responder (owner: eng mgr, due +14d)

## Follow-up
- Re-run X1 after fixes; target RTO ≤ 30 min.
```

### I.4 Blameless, not careless

A blameless postmortem assumes people acted reasonably with the information they had. It blames **systems and missing guardrails**, not individuals. That is what makes people report honestly, which is the only way the system improves. "Blameless" does not mean "no accountability" — every action item has an owner and a date.

### I.5 Checkpoint

- [ ] Critical dependencies and manual workarounds are documented.
- [ ] At least two people can run restore and failover.
- [ ] A game day has been run and timed.
- [ ] A postmortem exists with owned, dated action items.

---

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

Deck export: [`book/revision/17-disaster-recovery.tsv`](revision/17-disaster-recovery.tsv).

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
