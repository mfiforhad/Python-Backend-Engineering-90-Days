# 17 — Disaster Recovery & Business Continuity

> **Prerequisite path:** [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → [13 Deployment & DevOps](../13-deployment-devops/README.md) → [14 Observability](../14-observability/README.md) → [15 Performance & Load Testing](../15-performance-load-testing/README.md) → [16 Database Scaling & HA](../16-database-scaling-ha/README.md) → **17 Disaster Recovery**
>
> **Roadmap reference:** [Part 17 — Disaster Recovery and Business Continuity](../../archive/Python-Backend-Engineering-90-Days.md#part-17-disaster-recovery-and-business-continuity)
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

> **Execution status (2026-12-21):** with Docker Desktop running, the **logical `pg_dump`/`pg_restore` backup/restore**, **physical backup**, **WAL archiving + failure injection**, **PITR drills (named restore point and timestamp)**, **pg_rewind rejoin**, and a **genuine divergent-history `pg_rewind` reconciliation/rejoin** lab were executed on PostgreSQL 19.0 disposable containers. Results, limitations, and documentation corrections (PG19 rewind grants, `-R` conninfo user, replication-slot recreation): `docs/evidence/chapter-17/disaster-recovery-report.md`, `docs/evidence/chapter-17/logical-backup/report.md`, and `docs/evidence/chapter-17/rewind-divergence/report.md`. Off-site/encrypted/object-locked backup hardening was not run (no object-storage target).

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

> **EXECUTED (2026-12-21)** for logical `pg_dump`/`pg_restore` backup/restore, physical backup, WAL archiving, PITR (named restore point and timestamp), and both no-rewind-required and genuine divergent-history `pg_rewind` rejoin on PostgreSQL 19.0. When you run these, record the real output in your own tracker. Do not paste a restore command into a production console, especially `pg_restore --clean`, before reading what it deletes.

---


## Learning path

This is a Professional chapter. Its prerequisites are Chapters 04, 10, 11, 13, 14, 15, and 16. Complete Chapter 16 before this chapter; the later PITR and failover drills also assume the database operations and production foundations listed above. Read the lessons in order.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [Recovery objectives and the DR plan](01-recovery-objectives-and-dr-plan.md) | Define RPO, RTO, backup tiers, ownership, and a disaster-recovery plan that can be executed. |
| 2 | [Logical backups with pg_dump](02-logical-backups-with-pg-dump.md) | Create, inspect, and restore portable logical backups; understand their recovery limits. |
| 3 | [Physical backups and WAL archiving](03-physical-backups-and-wal-archiving.md) | Build a base-backup and WAL-archive foundation for point-in-time recovery. |
| 4 | [The PITR drill](04-point-in-time-recovery-drill.md) | Restore a base backup, replay WAL to a target time, and cut over only after verification. |
| 5 | [Restore validation and RTO measurement](05-restore-validation-and-rto.md) | Prove restored data invariants and measure actual recovery time. |
| 6 | [Backup security, retention, and ransomware](06-backup-security-retention-and-ransomware.md) | Protect backups with separation, encryption, immutability, retention, and failure detection. |
| 7 | [Failover and rejoin](07-failover-and-rejoin.md) | Safely promote a standby, fence the old primary, rejoin it, and verify post-failover state. |
| 8 | [Incident response](08-incident-response.md) | Coordinate response roles, severity, communication, and database/data-corruption runbooks. |
| 9 | [Business continuity and the X1 game day](09-business-continuity-and-x1-game-day.md) | Plan continuity beyond the database and run the X1 recovery exercise with a postmortem. |
| 10 | [Practice and reference](10-practice-and-reference.md) | Consolidate recovery choices, troubleshooting, exercises, recall, flashcards, and resources. |

## Chapter outcome

You will create a tested recovery plan, restore PostgreSQL to a known-good point, validate the result, measure RPO/RTO, and run a business-continuity game day.

## Next

Continue to [Chapter 18 — Advanced Architecture](../18-advanced-architecture/README.md).

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
