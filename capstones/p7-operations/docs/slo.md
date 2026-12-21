# P7 service-level objectives

These are proposed objectives for the P4 reference deployment; they become accepted SLOs only after the measurement window and dashboard are operational.

| SLI | Objective | Measurement |
|---|---|---|
| Availability | 99.9% successful eligible requests over rolling 30 days | successful requests / total requests |
| Latency | p95 below 300 ms over 5-minute windows | histogram quantile from P4 HTTP duration |
| Error rate | below 0.1% 5xx over 5 minutes | 5xx / all requests |
| Recovery | restore RTO at or below 15 minutes | stopwatch from declared restore start to readiness |
| Data loss | RPO at or below 5 minutes | latest committed marker recovered vs incident start |

The restore RTO/RPO targets are acceptance thresholds, not current results. Record actual measurements and report a failure if the target is missed.
