# P7 controlled incident postmortem — forced 500 burn-rate drill

**Status:** COMPLETED for a controlled synthetic incident; timestamp coverage is limited as noted below. This is not a real production incident.  
**Service / environment:** P4 SaaS local disposable Docker stack, 8 CPUs / 3.68 GiB VM; base commit `696490aa308983e82eb6d0d677b1907d80e5ef43` plus uncommitted P4–P7 changes.  
**Severity:** controlled game-day fault-injection exercise; no customer or production impact.  
**Incident window (UTC):** exact injection start and recovery-complete timestamps were not retained. Detection/active alert timestamp: `2026-12-22T02:41:33.548563913Z`.

## Summary

During the P7 game day, the guarded P4 failure-injection route was enabled and sustained requests returned synthetic HTTP 500 responses. Prometheus evaluated the P4 burn-rate rules and set `P4FastBurnRate` to `critical`/`firing` at 14.4x the 99.9% availability error-budget burn; `P4SlowBurnRate` was `warning`/`pending` at 6x. The drill's cleanup trap disabled the injected failure route and recreated both API slots. No production system, tenant data, or customer traffic was involved.

## Timeline

| UTC timestamp | Event | Evidence |
|---|---|---|
| Before `2026-12-22T02:41:33Z` (exact time not retained) | Operator enabled the guarded failure route and ran the forced-error spike against the disposable stack | `force-error-spike.sh`; cleanup log `docs/evidence/P7/alert-drill-cleanup-2026-12-22.log` |
| `2026-12-22T02:41:33.548563913Z` | Prometheus recorded `P4FastBurnRate` state `firing` (critical, value `1`, 14.4x burn) and `P4SlowBurnRate` state `pending` (warning, value `1`, 6x burn) | `docs/evidence/P4/alert-firing-2026-12-22.json` |
| After firing (exact time not retained) | Cleanup disabled the test route and recreated `api` and `api-green`; script observed the firing flag and recreated both slots | `docs/evidence/P7/alert-drill-cleanup-2026-12-22.log` |
| After cleanup (exact time/readiness not retained) | Subsequent game-day drills and the accepted load ran against healthy P4 API slots; no persistent failure observed | `docs/evidence/P4/runtime-evidence-2026-12-24.md` |

## Impact

- Synthetic 500 responses were generated on the guarded test path only. The exact injected request count, error ratio and end-to-end duration were not retained, so they are not estimated here.
- The 99.9% availability error-budget burn alert fired in the monitored test metrics; this was an intentional drill, not unplanned customer downtime.
- No tenant data loss, cross-tenant exposure, credential exposure or production customer impact occurred.
- Detection time: Prometheus `activeAt` is recorded. Alert routing/notification time and post-cleanup readiness time were not measured, so MTTR is not claimed.

## Root cause and contributing factors

- **Trigger:** deliberate activation of the guarded P4 HTTP 500 injection route during a planned availability-alert exercise.
- **Root cause:** none in product logic was identified for this exercise; the errors were synthetic and expected. The burn-rate alert rules behaved as designed.
- **Contributing factors to limited evidence:** the drill script did not emit structured start/cleanup/ready timestamps or preserve a dashboard snapshot; alert-query output was retained but cleanup timing was only logged as container recreation output.

## What went well / what did not

**Went well:** the fast burn-rate rule fired critical and the slow rule was pending at the expected evaluation; the cleanup trap disabled injection and recreated both API slots; the alert payload included runbook and summary annotations; the earlier failure path was visible in Jaeger error traces.

**Did not go well:** injection start, alert routing, cleanup readiness and total duration were not timestamped; no dashboard panel screenshot was captured; the raw cleanup log initially existed only outside the tracked evidence tree and was copied afterward.

## Corrective actions

| Action | Owner role | Priority | Due | Verification |
|---|---|---|---|---|
| Emit structured UTC timestamps for injection start, alert detection, cleanup start, and post-cleanup `/readyz` success; write output under `docs/evidence/P7/` | Operations engineer | High | Next game day | Re-run `force-error-spike.sh`; timestamps and readiness line present in retained artifact |
| Capture Grafana panel JSON/screenshot and Prometheus alert-state transitions (`inactive → pending → firing → inactive`) during the drill | Observability engineer | Medium | Next game day | Artifacts attached to operations report |
| Add automated post-cleanup synthetic API request assertion and measure incident duration/MTTR | Operations engineer | Medium | Next game day | Re-run log shows request 200, duration and cleanup time |
| Independent reviewer reproduces alert drill and checks raw artifacts before any operational sign-off | Independent reviewer | High | Before sign-off | Reviewer note linked from audit |

Do not treat this postmortem as evidence of a real production outage. Its facts are limited to the controlled local drill and retained artifacts.
