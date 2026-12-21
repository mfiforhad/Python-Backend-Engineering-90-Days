# P7 — Production hardening and game day: acceptance audit

**Audit date:** 2026-12-21
**Commit audited:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Spec:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.2
**Verdict:** **NOT SUPPLIED — BLOCKED (scope)**

## Required checklist and deliverable

The spec requires all of the following, plus a five-page operations report with
**actual measurements, not promises**:

- [ ] SLOs and dashboards.
- [ ] Alerts with runbooks.
- [ ] Backup + PITR restore drill (measured).
- [ ] Failover drill (measured).
- [ ] Secret rotation drill.
- [ ] Dependency outage simulation.
- [ ] Incident postmortem.
- [ ] Cost review.

## What exists in the repository

- The P7 brief and links to observability/DR/security chapters.
- Executed **Chapter 16/17 lab** evidence in this directory: a measured PITR
  drill (named restore point and timestamp, 4 s ready, correct invariants), a
  measured failover drill (fence → promote → timeline 2), and a pg_rewind rejoin.
- Those labs prove the *techniques* run on PostgreSQL 19, but they are course
  labs against disposable containers, not a P7 production system's game day.

## What does not exist

- No P7 system, no SLO dashboards, no alert rules/runbooks, no secret-rotation
  drill, no dependency-outage simulation, no incident postmortem, no cost review,
  no five-page operations report for a real service.

## Criteria vs evidence

| Item | Evidence in repo | Result |
|---|---|---|
| SLOs and dashboards | None | **NOT SUPPLIED** |
| Alerts with runbooks | None | **NOT SUPPLIED** |
| Backup + PITR drill (measured) | Ch.17 lab evidence (technique only) | **NOT SUPPLIED for P7** |
| Failover drill (measured) | Ch.16 lab evidence (technique only) | **NOT SUPPLIED for P7** |
| Secret rotation drill | None | **NOT SUPPLIED** |
| Dependency outage simulation | None | **NOT SUPPLIED** |
| Incident postmortem | None | **NOT SUPPLIED** |
| Cost review | None | **NOT SUPPLIED** |
| Five-page ops report | None | **NOT SUPPLIED** |

## Why it is blocked (not failed)

The P7 deliverable is an operations report for a hardened production system.
The repository ships the brief and the lab techniques; the system and its
operational artifacts are not present. Lab results are recorded as technique
evidence and are explicitly not counted as P7 acceptance. No P7 sign-off is
claimed.

## To close it

Supply the hardened system and its game-day artifacts (dashboards, alerts,
drill results, postmortem, cost review) and link the five-page report here.
