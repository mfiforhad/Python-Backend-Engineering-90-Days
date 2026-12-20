# 14.7 — SLOs, Alerts, and Runbooks

Define SLIs/SLOs, error budgets, burn-rate alerts, alert quality, and operational runbooks.

## Part G — 🟡 SLIs, SLOs, and alerts that deserve a page

### G.1 Define the SLI and the SLO

An **SLI** is a measurement. An **SLO** is a target over a window. An **SLA** is a contract with consequences. Do not put the SLA in the dashboard; put the SLO there and keep the SLA in the contract.

Example for the Task API:

| SLI | Definition | SLO |
|---|---|---|
| Availability | non-5xx responses / all responses | 99.9% / 30 days |
| Latency | p95 `GET /api/v1/tasks` | < 300 ms / 30 days |
| Job freshness | pending job age | < 60 s at p95 |
| Delivery | webhook delivered within 5 min | 99% / 7 days |

Write it down:

```markdown
# FILE: docs/slo.md
# Task API SLOs

## Availability
- SLI: proportion of HTTP responses that are not 5xx.
- SLO: 99.9% over a rolling 30 days.
- Error budget: 0.1% = 43.2 minutes of full outage per 30 days.
- Owner: platform team.
- Consequence: freeze risky deploys when the budget is exhausted.

## Latency
- SLI: p95 server-side duration for GET /api/v1/tasks.
- SLO: under 300 ms over a rolling 30 days.
- Measurement: histogram_quantile over the request histogram.
- Exclusions: health and metrics endpoints.
```

### G.2 The error budget

At 99.9%, the monthly budget is `0.001 × 30 × 24 × 60 = 43.2` minutes of full unavailability, or an equivalent mixture of partial failures. The budget is not an excuse to fail; it is a decision tool:

- Budget healthy: ship features, take measured risks.
- Budget spent: prioritize reliability, freeze risky changes, review the biggest contributors.
- Budget nearly gone: incident review before any new risky deploy.

### G.3 Burn-rate alerts

Alerting on "5xx > 0" pages you for every minute of noise. Alert on **budget burn**, which combines rate and duration:

- **Fast burn**: 14.4× the sustainable rate over 1 hour consumes 2% of a 30-day budget. Page immediately.
- **Slow burn**: 6× over 6 hours consumes 5%. Ticket, not a page.
- **Very slow burn**: 1× over days. Dashboard only.

PromQL for error ratio (5-minute window):

```promql
sum(rate(http_requests_total{status=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))
```

A fast-burn page (conceptual; thresholds depend on your budget math):

```yaml
# FILE: deploy/alerts.yml
groups:
  - name: task-api
    rules:
      - alert: HighErrorBurnRate
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[1h]))
            /
            sum(rate(http_requests_total[1h]))
          ) > (14.4 * 0.001)
        for: 5m
        labels:
          severity: page
        annotations:
          summary: "Error budget burning fast"
          runbook: "docs/runbooks/high-error-rate.md"

      - alert: HighLatencyP95
        expr: |
          histogram_quantile(
            0.95,
            sum by (le) (rate(http_request_duration_seconds_bucket[5m]))
          ) > 0.3
        for: 10m
        labels:
          severity: page
        annotations:
          summary: "p95 latency above 300 ms"
          runbook: "docs/runbooks/high-latency.md"
```

**NOT YET RUN** (no Prometheus). The exact constants come from your SLO window and burn window; do the arithmetic in `docs/slo.md` so the alert is traceable to a promise.

### G.4 Alert quality

A good alert is:

- **Symptom-based**: users are failing or waiting. CPU is a cause; page on it only when it directly predicts user pain.
- **Actionable**: there is something to do, written in a runbook.
- **Owned**: a team, not "someone".
- **Rare enough to trust**: if it fires daily and nothing happens, it is noise.
- **Tied to a runbook** with a first check, a mitigation, and an escalation.

Alert on causes only as **tickets** (disk 75%, certificate expiring in 14 days), not pages. Page for symptoms (5xx burn, p95 latency, queue age beyond SLO, synthetic failing).

### G.5 Runbooks

One file per alert, short and executable:

```markdown
# FILE: docs/runbooks/high-error-rate.md
# High error rate

## Symptom
The HighErrorBurnRate alert fired. Users are receiving 5xx responses.

## First checks (2 minutes)
1. Open the RED dashboard; note the affected route and status.
2. Check the latest deploy marker; if it lines up, roll back.
3. Search logs for `level=ERROR` in the last 15 minutes; group by message.
4. Check `/readyz` and the database/Redis health.

## Mitigation
- Bad deploy: roll back to the previous image tag.
- Database down: fail over / restore per the DR runbook.
- Dependency down: enable the circuit breaker/fallback; disable the feature flag.
- Pool exhausted: raise the pool within limits, or shed load.

## Escalate
If not mitigated in 15 minutes, page the on-call lead and open an incident channel.
```

A runbook that says "investigate" is not a runbook.

### G.6 Checkpoint

- [ ] Each SLO has an SLI, a window, and an owner.
- [ ] The error budget math is written down.
- [ ] Pages are symptom-based; causes are tickets.
- [ ] Every alert links to a runbook with a mitigation.

---
