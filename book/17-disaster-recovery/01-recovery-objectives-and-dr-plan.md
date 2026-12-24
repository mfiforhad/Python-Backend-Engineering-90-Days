# 17.1 — Recovery Objectives and the DR Plan

Define RPO, RTO, backup tiers, ownership, and a disaster-recovery plan that can be executed.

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
