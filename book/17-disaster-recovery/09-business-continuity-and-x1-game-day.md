# 17.9 — Business Continuity and the X1 Game Day

Plan continuity beyond the database and run the X1 recovery exercise with a postmortem.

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
