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

- A P4 service stack with PostgreSQL 19 primary/standby, PgBouncer, Redis, API and worker, plus a P7 Prometheus/Grafana/Jaeger operations harness and drill scripts.
- The P7 brief and links to observability/DR/security chapters.
- Executed **Chapter 16/17 lab** evidence in this directory: a measured PITR
  drill (named restore point and timestamp, 4 s ready, correct invariants), a
  measured failover drill (fence → promote → timeline 2), and a pg_rewind rejoin.
- Those labs prove the *techniques* run on PostgreSQL 19, but they are course
  labs against disposable containers, not a P7 production system's game day.

## Implementation added and remaining gaps

- A P7 operations harness now exists under capstones/p7-operations: SLO definitions, Prometheus alert rules, Grafana dashboard provisioning, logical/physical backup restore, Redis outage, JWT/DB credential rotation (old-token rejection plus fresh-login/new-token and old-password revocation checks), failover/rejoin, blue-green deploy/rollback, and forced-error alert scripts, plus game-day/report/postmortem/cost templates.
- The failover script now restores API services if its zero-lag precheck aborts before fencing and deliberately leaves a fenced primary stopped on post-fence failure. P4 replica bootstrap explicitly writes `application_name=p4_replica` into `primary_conninfo` for the failover gate.
- P4 exposes RED metrics and has an API container on a private Docker network shared with P7 monitoring.
- No P7 game day has yet been executed. P4 compose and P7 failover/rejoin scripts now define a streaming standby, but the P7 drill and measured RTO/RPO have not been executed; Ch.16/17 lab results are not counted as P7 acceptance.

## Criteria vs evidence

| Item | Evidence in repo | Result |
|---|---|---|
| SLOs and dashboards | SLO definitions, P4 RED metrics, Prometheus/Grafana config | **IMPLEMENTED — measurement pending** |
| Alerts with runbooks | Prometheus rules and operational response guidance | **IMPLEMENTED — firing drill pending** |
| Backup + PITR drill (measured) | P7 backup/restore script; Ch.17 is technique-only | **PENDING EXECUTION** |
| Failover drill (measured) | P4 streaming standby and P7 promotion/rejoin scripts added; execution pending | **PENDING EXECUTION** |
| Secret rotation drill | JWT + DB password rotation script with old/new credential assertions; no execution evidence | **PENDING EXECUTION** |
| Dependency outage simulation | Redis outage script; no execution evidence | **PENDING EXECUTION** |
| Incident postmortem | Template only; no P7 incident executed | **NOT SUPPLIED** |
| Cost review | Template only; no actual bill or measured deployment cost | **NOT SUPPLIED** |
| Five-page ops report | Five-page template only; measured report not produced | **NOT SUPPLIED** |

## Why it is blocked (not failed)

The P7 deliverable is an operations report for a hardened system. The P4/P7 implementation harness and scripts for physical PITR, failover/rejoin, secret rotation, dependency outage, blue-green rollout/rollback and burn-rate alert injection now exist, but none of the P7-specific game-day drills has been executed and there are no actual SLO, RTO/RPO, rotation, outage, incident or cost measurements. Chapter 16/17 labs remain technique evidence only. No P7 sign-off is claimed.

## To close it

Start the P4/P7 stack, execute every P7 game-day step, retain measured raw artifacts, complete the incident postmortem and actual cost review, and publish the five-page report. Do not count Chapter 16/17 technique drills as P7 execution.
