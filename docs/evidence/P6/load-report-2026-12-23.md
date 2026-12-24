# P6 k6 load report — 2026-12-23

**Status:** **FAIL — 10,000 RPS acceptance thresholds crossed**  
**Workspace:** `capstones/p6-url-shortener`  
**Runtime:** local Windows Docker Desktop, 3.68 GiB Docker VM; Nginx 1.27.5, FastAPI/Python 3.13 API image, PostgreSQL 19, Redis 8, Grafana k6 `grafana/k6:latest` running in `p6-shortener-net` against `http://nginx` (same Docker VM, not an independent host generator).
**Warm code:** `warm6aaa1804` (created via API; first GET `MISS`, second GET `HIT` before run).
**Target thresholds (unchanged):** 10,000 redirects/s for 60s; p95 < 100 ms; HTTP failure rate < 0.1%; checks > 99.9%; dropped iterations = 0.

## Command

```bash
MSYS_NO_PATHCONV=1 docker run -d --name p6-k6-load \
  --network p6-shortener-net \
  -v "F:/Backend Development with Fast API/capstones/p6-url-shortener/k6:/scripts:ro" \
  -e BASE_URL=http://nginx \
  -e WARM_CODE=warm6aaa1804 \
  -e TARGET_RPS=10000 \
  -e DURATION=60s \
  grafana/k6:latest run --summary-export /tmp/p6-summary.json /scripts/redirect.js
```

Container start: `2026-12-23T18:57:29.165977034Z`  
Container finish: `2026-12-23T18:59:00.983262688Z` (90.1s elapsed while saturated VUs/timeouts drained)  
Exit code: `99` (thresholds crossed); `OOMKilled=false`.

## Result

| Metric | Measured | Threshold | Result |
|---|---:|---:|---|
| Target iterations/s (constant arrival) | 10,000 | 10,000 | scenario enforced |
| Completed HTTP requests | 230,480 | ~600,000 requested | **FAIL pending** |
| Actual HTTP request rate | 2,558.17/s | 10,000/s | **FAIL** |
| Dropped iterations | 369,548 (4,101.73/s) | 0 | **FAIL** |
| HTTP failures | 206,179 / 230,480 = 89.45% | < 0.1% | **FAIL** |
| Successful redirects (`302` with `location`) | 24,301 redirects (48,602 passed checks of 460,960 = 10.54%) | > 99.9% | **FAIL** |
| HTTP latency median | 0.316 ms | - | - |
| HTTP latency p(90) | 37.83 ms | - | - |
| HTTP latency p(95) | 7,384.93 ms (7.38 s) | < 100 ms | **FAIL** |
| HTTP latency average | 1,082.38 ms | - | - |
| HTTP latency max | 60,011.46 ms | - | - |
| Max active VUs | 5,000 (max VUs 5,000; observed peak 4,895) | - | - |
| Failed redirect check (`302`) | 206,179 | - | - |
| Failed Location check | 206,179 | - | - |

Thresholds reported by k6 as crossed: `checks (rate>0.999)`, `dropped_iterations (count==0)`,
`http_req_duration (p(95)<100)`, `http_req_failed (rate<0.001)`.

## Container resource samples during the run

`docker stats --no-stream` samples (the k6 generator shares the Docker VM with the target):

| Sample (UTC epoch) | k6 CPU / mem | API CPU / mem | Nginx CPU / mem | Redis CPU / mem | PostgreSQL CPU / mem |
|---|---:|---:|---:|---:|---:|
| 1798052304 | 362.40% / 1.514 GiB | 86.89% / 104.6 MiB | 164.31% / 156.2 MiB | 9.92% / 31.41 MiB | 22.83% / 44.42 MiB |
| 1798052312 | 50.40% / 1.548 GiB | 127.29% / 105.8 MiB | 39.05% / 148.6 MiB | 21.02% / 32.3 MiB | 0.00% / 43.47 MiB |
| 1798052321 | 15.89% / 1.249 GiB | 107.37% / 106.1 MiB | 23.14% / 108.1 MiB | 19.86% / 35.58 MiB | 10.80% / 44.01 MiB |
| 1798052329 | 8.90% / 1.298 GiB | 5.14% / 105.7 MiB | 2.05% / 60.37 MiB | 1.25% / 32.96 MiB | 0.04% / 43.93 MiB |
| 1798052337 | 10.97% / 1.299 GiB | 11.13% / 105.6 MiB | 2.64% / 41.8 MiB | 5.13% / 32.69 MiB | 0.00% / 44.08 MiB |
| 1798052345 (tail) | 0.00% / 0 B | 0.25% / 105.1 MiB | 0.00% / 20.52 MiB | 0.41% / 32.48 MiB | 0.08% / 44.88 MiB |

## Analysis and boundaries

- The functional edge path works after the regex fix, but the target fails by a wide margin.
- Every redirect is mirrored by Nginx to the origin private analytics endpoint. In this single-API-process local topology, the generator saturated timeout tails at p95 ~7.4s and 89.45% failures while API CPU hit ~87–127% (single Uvicorn process), Nginx peaked at 164%, and the k6 generator used 362% CPU and ~1.52 GiB. Redis and PostgreSQL were lightly loaded.
- The local Docker VM and co-located generator are not a production capacity model; do not lower the acceptance target to fit them. A managed CDN, scaled API/consumer tier, production Redis topology and an independent load generator remain required to demonstrate 10K+ RPS.
- Raw k6 summary export is retained as `load-summary-2026-12-23.json`; the full console log is large and reproducible via the command above.

**Verdict: load report supplied, acceptance FAIL.** No P6 10K-RPS pass is claimed.
