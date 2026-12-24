# 14.9 — Production Profiling and Cost

Profile live processes and control the cost of telemetry and observability infrastructure.

## Part I — 🟡 Production profiling and cost

### I.1 Profile the live process

Metrics tell you *that* a route is slow; a profile tells you *where* the Python process spends time. `py-spy` samples without changing the code:

```bash
# RUN IN: WSL2 (Bash) on the host, with permission to inspect the process
py-spy top --pid <PID>
py-spy dump --pid <PID>
py-spy record -o profile.svg --pid <PID> --duration 30
```

**NOT YET RUN** (tool not installed in the authoring environment). Notes:

- **Permissions**: on Linux, attaching needs `ptrace` capability; in a container, the process and host must allow it.
- **Security**: a profile exposes stack and local state; restrict access and never ship `py-spy` in the public image.
- **Use it under real load**: profiling an idle process tells you nothing.
- **`py-spy dump`** is the fast triage for a stuck worker; `record` is for a flame graph.

Complement with `cProfile` for a reproducible local benchmark and the database's own tools (`pg_stat_statements`, `EXPLAIN (ANALYZE, BUFFERS)`). The next chapter uses both systematically.

### I.2 Observability cost control

| Cost | Driver | Control |
|---|---|---|
| Metrics | label cardinality × scrape frequency | bounded labels, longer scrape interval |
| Logs | volume × retention | sample routine events, keep errors, tiered retention |
| Traces | spans × traffic × retention | head/tail sampling, limit attributes |
| APM/Sentry | events × users × retention | quota, filters, ignore expected errors |
| Dashboards | number of queries × refresh | fewer panels, longer refresh |

Practical rules:

- Delete dashboards nobody opens. They still query the backend.
- Do not log full request/response bodies; log identifiers and lengths.
- Alert on metrics, not on log patterns you pay to store.
- Set quotas and budget alerts on the observability backend itself.
- Revisit sampling after a growth spurt; a setting that was fine at 10 rps is not fine at 1,000.

### I.3 Checkpoint

- [ ] You can capture a live profile and read the top frames.
- [ ] Metrics, logs, and traces have explicit retention and sampling.
- [ ] There is a named budget/owner for observability spend.

---
