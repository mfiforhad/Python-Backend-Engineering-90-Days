# 20.6 — Portfolio and Demo

Package evidence, documentation, architecture decisions, and a concise day-90 demonstration.

## Part F — 🟡 The portfolio and the demo

### F.1 Portfolio README

A reviewer gives your repository about sixty seconds. Make those seconds count:

````markdown
# Project Name

One sentence: what it does and who it is for.

**Live demo:** https://...
**Architecture:** [docs/architecture.md](../docs/architecture.md)

## What it proves
- Multi-tenant isolation with RLS + repository scoping (tested).
- Read replicas with a documented staleness budget.
- SLOs, dashboards, and burn-rate alerts.

## Run it
```bash
docker compose up -d --build
uv run pytest -q
```

## Evidence
- Load test: [report](../docs/load-test-report.md) — p95 180 ms at 500 RPS.
- Restore drill: [runbook](../docs/runbook.md) — RTO 11 min, RPO 5 min.
````

### F.2 The portfolio checklist

- [ ] 5–7 repositories with clear READMEs.
- [ ] Architecture diagrams (Mermaid or images).
- [ ] ADRs for major decisions.
- [ ] Test suites and CI badges.
- [ ] Deployed URLs or a reproducible Compose file.
- [ ] Load-test report with before/after.
- [ ] DR runbook with measured RTO/RPO.
- [ ] A security checklist per project.
- [ ] A ten-minute demo video or write-up.
- [ ] A retrospective: what you would do differently.

### F.3 The day-90 demo script

```text
1. Problem        (30s): who is this for and what does it do?
2. Architecture   (2m):  diagram, data flow, key trade-offs.
3. Live demo      (3m):  happy path + one failure path.
4. Depth          (2m):  the hardest bug and how you found it.
5. Operations     (1m):  metrics, SLO, backup/restore proof.
6. Retrospective  (1m):  what you learned and what is next.
```

Rehearse it. "It demos badly" is a soft skill gap, and soft skills are part of the job.

### F.4 Checkpoint

- [ ] Your README passes the sixty-second test with a stranger.
- [ ] You can deliver the six-section demo without notes.
