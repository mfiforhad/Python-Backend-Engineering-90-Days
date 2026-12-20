# 15.2 — Profile Before You Optimize

Use deterministic and live profiling to locate real bottlenecks before changing code.

## Part B — 🟡 Profile before you optimize

### B.1 `cProfile` for deterministic code

`cProfile` records every function call. Use it on a benchmark or a single slow operation, not on a live server (the overhead distorts timing).

```python
# FILE: benchmarks/profile_report.py
import hashlib


def checksum(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def build_report(rows: list[dict]) -> str:
    lines = []
    for row in rows:
        lines.append(f"{row['id']},{checksum(row['title'])}")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = [{"id": i, "title": f"task-{i}"} for i in range(20000)]
    print(len(build_report(rows)))
```

```bash
# RUN IN: Any shell
python -m cProfile -s cumtime benchmarks/profile_report.py
```

**EXPECTED (real output, captured):**

```text
1408889
         100933 function calls (100921 primitive calls) in 0.218 seconds

   Ordered by: cumulative time

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
      2/1    0.000    0.000    0.218    0.218 {built-in method builtins.exec}
        1    0.014    0.014    0.218    0.218 profile_report.py:1(<module>)
        1    0.025    0.025    0.103    0.103 profile_report.py:8(build_report)
        3/1    0.000    0.000    0.101    0.101 <frozen importlib._bootstrap>:1349(_find_and_load)
       ...
    20000    0.024    0.000    0.072    0.000 profile_report.py:4(checksum)
```

Read it correctly:

- **`tottime`** is time in the function itself (excluding children).
- **`cumtime`** includes children, so the top cumulative lines are often the entry point.
- **Imports are included**; a profile of a script measures `import hashlib` too. Profile a function after imports for a cleaner picture.
- **Call counts** reveal an N+1-shaped problem: 20,000 `checksum` calls for 20,000 rows is expected here; 20,000 database calls would not be.

### B.2 `py-spy` for a live process

`cProfile` cannot attach to production. `py-spy` samples stacks without changing the process:

```bash
# RUN IN: WSL2 (Bash) / Linux host
py-spy top --pid <PID>
py-spy record -o profile.svg --pid <PID> --duration 30
py-spy dump --pid <PID>
```

**NOT YET RUN** (not installed here). It needs permission to inspect the process; in containers, grant the capability deliberately and keep the tool out of the public image.

Interpretation: a flame graph is **not** a call graph. Bar width is the share of samples; the widest frame on the hot path is the place to look. If the widest frame is `socket.recv`, you are waiting on I/O, not burning CPU — a different fix.

### B.3 Time versus memory

- **CPU-bound**: profiling shows a hot function; fix the algorithm, use a better library, or parallelize. The GIL and free-threading matter here (Chapter 09).
- **I/O-bound**: the process waits; profile shows `select`/`recv`; fix with connection reuse, batching, concurrency limits, and timeouts, not micro-optimizations.
- **Memory**: `tracemalloc`, `memory_profiler`, or the platform's RSS metric; look for unbounded caches, growing lists, and request bodies retained by closures.

### B.4 Measure, change one thing, measure again

A credible performance change:

1. Records the baseline with a fixed dataset and command.
2. Makes **one** change.
3. Re-runs the **same** test.
4. Reports the delta with variance (run 3–5 times; report median and spread).
5. Keeps the change only if it is outside the noise and does not trade a tail for a mean.

### B.5 Checkpoint

- [ ] You can read `tottime` vs `cumtime`.
- [ ] You know when to use `py-spy` instead of `cProfile`.
- [ ] You classify the bottleneck as CPU, I/O, or memory before choosing a fix.
- [ ] Your benchmark is repeatable and reports variance.

---
