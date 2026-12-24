# 17.8 — Incident Response

Coordinate response roles, severity, communication, and database/data-corruption runbooks.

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
