# 14.8 — Incidents and Blameless Postmortems

Coordinate incidents, communicate clearly, learn from failures, and run game days.

## Part H — 🟡 Incidents and blameless postmortems

### H.1 Severity and roles

| Severity | Meaning | Response |
|---|---|---|
| **SEV1** | major outage or data risk | page immediately, incident channel, exec comms |
| **SEV2** | significant degradation | page on-call, incident channel |
| **SEV3** | limited impact, workaround exists | ticket, next business day |
| **SEV4** | cosmetic or minor | backlog |

Roles during a SEV1/2:

- **Incident commander (IC)**: coordinates, does not debug.
- **Operations lead**: changes systems, runs mitigations.
- **Communications lead**: updates users and stakeholders on a cadence.
- **Scribe**: timeline, decisions, links.

The IC's first job is **mitigation**, not root cause. Restore service, then investigate.

### H.2 Communication

- Open a channel named for the incident and timestamp.
- Post a first update within 5–10 minutes, even if it is "investigating, no user impact confirmed".
- Update on a fixed cadence (every 15–30 minutes) or when status changes.
- Separate **internal** detail from **external** status messages. External: what users experience, what you are doing, when the next update is.
- Say "we do not know yet" rather than guessing. Wrong reassurance costs trust.

### H.3 Blameless postmortem

Blameless does not mean accountability-free. It means the review targets **systems and decisions**, not a person's character. People act rationally given the information they had; the job is to change the system so the next person has better information.

Template:

```markdown
# FILE: docs/postmortems/TEMPLATE.md
# Incident: <short title>

- **Date / duration:**
- **Severity:**
- **Author:**
- **Status:** draft / reviewed

## Summary
Two or three sentences a non-engineer can understand.

## Impact
Users affected, requests failed, data lost or at risk, money/reputation.

## Timeline (UTC)
- 14:02 deploy sha-abc123
- 14:05 error rate alert fires
- 14:09 IC opens incident
- 14:12 rollback starts
- 14:18 error rate normal
- 14:40 incident closed

## Detection
How did we find out? Alert, synthetic, user report? Time to detect.

## Root cause
The technical cause, stated without blame. Include the contributing factors.

## What went well
Be specific. Fast rollback, clear runbook, good logging.

## What went poorly
Detection delay, missing metric, unclear ownership.

## Action items
| Action | Owner | Due | Type |
|---|---|---|---|
| add queue-age alert | @alice | 2026-12-19 | prevent |
| test rollback in staging | @bob | 2026-12-20 | mitigate |
| add p95 bucket at 250 ms | @cara | 2026-12-22 | detect |
```

Action items should be **owned, dated, and typed** (prevent / detect / mitigate). An action with no owner and no date is a wish. Review the actions at the next incident review; close them or explain why not.

### H.4 Game day

Chapter 17's X1 project is a game day: break a deployed system on purpose, diagnose from alerts and runbooks, and write the postmortem. You can start smaller now:

- Kill the worker and watch queue age; does an alert fire?
- Fill the DB pool with `pg_sleep` calls; does readiness fail and traffic leave?
- Deploy a bad image; does the rollback runbook work under pressure?
- Block SMTP; does the webhook/email job fail visibly without blocking requests?

A drill that has never been run is a hypothesis. Chapter 17 makes it a program.

### H.5 Checkpoint

- [ ] Severity levels are defined.
- [ ] Roles are assigned before the next incident.
- [ ] The postmortem template exists and has one filled example.
- [ ] Action items have owners and dates.
- [ ] At least one failure drill has been run.

---
