# P7 cost review — local game-day scope

**Status:** COMPLETED local-lab cost review; no billable cloud deployment existed.  
**Period:** 2026-12-22 to 2026-12-24 UTC (execution window for the P7 drills).  
**Provider / region / currency:** none (local Docker Desktop workstation); local out-of-pocket provider spend reported in USD.  
**Source commit:** `696490aa308983e82eb6d0d677b1907d80e5ef43` plus uncommitted P4–P7 changes.  
**Important boundary:** no cloud invoice, provider price list, reserved-instance rate, egress bill, or managed-service charge applies to this exercise. Estimates and invented unit prices are intentionally excluded.

## Actual resource usage

During the accepted P4 load (6,001 HTTP requests / 6,000 iterations at 99.580 RPS over about 60.26 s; 0 failed; 0 dropped; source `docs/evidence/P4/resource-snapshot-accepted-2026-12-22.txt`):

| Resource | Observed local quantity / utilization | Billable provider? | Unit price source | Actual billed cost | Notes |
|---|---:|---|---|---:|---|
| API compute | `p4-saas-api-1` snapshot 68.14% CPU, 398.7 MiB in a 3.68 GiB Docker VM; both API slots are configured, one snapshot shown | No local bill | None (local host) | USD 0.00 | 8-CPU Docker Desktop VM; no cloud invoice |
| PostgreSQL primary/replica | `p4-saas-postgres-1` snapshot 7.77% CPU, 77.24 MiB; standby container not separately captured in this snapshot | No local bill | None (local host) | USD 0.00 | Local Docker volumes; no managed DB |
| Redis | `p4-saas-redis-1` snapshot 2.26% CPU, 31.26 MiB | No local bill | None | USD 0.00 | Local container |
| PgBouncer / Nginx | PgBouncer 7.21% CPU / 8.445 MiB; Nginx 11.48% / 19.87 MiB | No local bill | None | USD 0.00 | Local containers |
| Load balancer / egress | Local Nginx reverse proxy only; no cloud egress invoice | No | None | USD 0.00 | No external traffic billed to this exercise |
| Logs / metrics / traces | P7 Prometheus 0.00% CPU / 21.48 MiB; Grafana 1.45% / 88.23 MiB; OTel/Jaeger stopped for accepted load; local Prometheus volume | No | None | USD 0.00 | No managed observability bill; retention/storage not invoiced |
| Backups / object storage | Local dump 18,899 bytes; physical base backup and WAL archive on local Docker volumes | No | None | USD 0.00 | No offsite/object-locked/cloud backup procured |
| Load generator | k6 container 16.00% CPU / 28.48 MiB | No | None | USD 0.00 | Local Docker container |

The separate earlier diagnostic snapshot that included the OTel Collector (`resource-snapshot-collector-run-2026-12-22.txt`) showed higher API/PostgreSQL CPU (API 142.82%, PostgreSQL 22.14%, collector 5.46% / 118.4 MiB). It is retained for transparency and is not the accepted-load cost basis.

## Cost per workload unit

- **Actual billed cost per 1M successful requests:** not calculated from provider pricing because there was no billed deployment or price evidence. For the local-lab cash boundary, out-of-pocket spend was **USD 0.00** for the measured window; dividing zero spend by workload would produce a misleading “free production” number, so it is not presented as a unit-economics result.
- **Measured workload:** 6,001 successful HTTP requests at 99.58 RPS, 100% check pass, 0 failed; local snapshot observations above.
- **Tenant count:** synthetic test tenants only; no production active-tenant cost allocation is claimed.

## Risks and actions

1. **No real provider pricing:** obtain an actual cloud bill and regional price list before quoting production cost per 1M requests or per tenant.
2. **Local VM contention:** running the OTel Collector, Jaeger and k6 together on the 3.68 GiB VM stalled P4. Separate the load generator and observability stack from the target or size the host for production-like load.
3. **No offsite backup cost:** local-only backups do not include the cost of encrypted, versioned, object-locked offsite storage; price that before production.
4. **Observability retention:** local Prometheus/Grafana/Jaeger storage and retention costs were not measured; define retention and budget before growth.
5. **Idle capacity:** Grafana/Prometheus and low-utilization containers consume memory even when idle; right-size the local stack or use shared monitoring for non-production environments.
