# 02.3 — Run and Verify Locally

Run the starter service, inspect its HTTP behavior, and verify configuration locally.

## Part C — Run and verify locally

### C.1 Start the development server

Start the FastAPI development server with auto-reload.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Start server | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` |

`EXPECTED:`

```text
INFO:     Will watch for changes in these directories: ['...\task-api']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [...]
INFO:     Started server process [...]
INFO:     Application startup complete.
```

> **Analogy:** `uv run uvicorn ... --reload` is like starting a watchman who rebuilds the house instantly whenever you move a wall. The `--reload` flag is the watchman.

Leave this terminal running.

### C.2 Test the endpoints

Test each endpoint with curl.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Test root | `curl.exe -s http://127.0.0.1:8000/` | `curl.exe -s http://127.0.0.1:8000/` | `curl -s http://127.0.0.1:8000/` |
| Test health | `curl.exe -s http://127.0.0.1:8000/health` | `curl.exe -s http://127.0.0.1:8000/health` | `curl -s http://127.0.0.1:8000/health` |
| Test config | `curl.exe -s http://127.0.0.1:8000/config` | `curl.exe -s http://127.0.0.1:8000/config` | `curl -s http://127.0.0.1:8000/config` |
| Check status | `curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/health` | `curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/health` | `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/health` |

`EXPECTED:`

```text
{"message":"Hello, backend!","status":"ok"}
{"status":"healthy"}
{"environment":"development","log_level":"info"}
```

Status code check:

```text
200
```

> **Analogy:** `curl` is a messenger you send to the house. `-s` means "don't tell me about the journey." `-o NUL` (or `/dev/null`) means "throw away the response body." `-w "%{http_code}\n"` means "just tell me the number on the door."

### C.3 Test environment variables

Stop the server with **Ctrl+C**, then set variables and restart.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Set ENVIRONMENT | `$env:ENVIRONMENT = "production"` | `set ENVIRONMENT=production` | `export ENVIRONMENT=production` |
| Set LOG_LEVEL | `$env:LOG_LEVEL = "debug"` | `set LOG_LEVEL=debug` | `export LOG_LEVEL=debug` |
| Start server | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` |
| Test config | `curl.exe -s http://127.0.0.1:8000/config` | `curl.exe -s http://127.0.0.1:8000/config` | `curl -s http://127.0.0.1:8000/config` |
| Clear ENVIRONMENT | `Remove-Item Env:ENVIRONMENT` | `set ENVIRONMENT=` | `unset ENVIRONMENT` |
| Clear LOG_LEVEL | `Remove-Item Env:LOG_LEVEL` | `set LOG_LEVEL=` | `unset LOG_LEVEL` |

`EXPECTED:`

```text
{"environment":"production","log_level":"debug"}
```

> **Why this matters:** Production configuration comes from environment variables, not from code. The same code runs locally and in the cloud with different values.

> **Analogy:** Environment variables are like the building's utility connections. The same building (code) works differently when connected to city water vs. a well (different environments). You don't rebuild the building to change the water source.

### C.4 Open the docs

`BROWSER:`

```text
http://127.0.0.1:8000/docs
```

FastAPI generated interactive documentation from your code. You did not write it by hand.

Also try:

```text
http://127.0.0.1:8000/openapi.json
```

That JSON is the OpenAPI description of your API.

> **Analogy:** `/docs` is the building's directory sign. `/openapi.json` is the machine-readable blueprint. Both are generated automatically from the room labels (route decorators).

### C.5 Stop the server

Press **Ctrl+C** in the terminal running Uvicorn.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Stop server | `Ctrl+C` | `Ctrl+C` | `Ctrl+C` |

### Checkpoint C

- [ ] The server starts without errors.
- [ ] `/` returns the hello JSON.
- [ ] `/health` returns `200`.
- [ ] `/config` reflects environment variables.
- [ ] `/docs` opens.
- [ ] I can stop the server cleanly.

## Production considerations (Part C)

- Never use `--reload` in production. It consumes extra memory, adds latency, and can cause duplicate request processing.
- In production, run multiple worker processes: `uvicorn app.main:app --workers 4` (adjust for CPU cores).
- Bind to `0.0.0.0` in containers, not `127.0.0.1`, so traffic from the load balancer reaches the app.
- Health checks must be lightweight. `/health` should not query databases or external services.
- The `/config` endpoint is a debugging aid. Remove or restrict it in production to prevent information leakage.

## Security notes (Part C)

- Environment variables are visible in process listings (`ps aux e` on Linux, Process Explorer on Windows). Do not put secrets in them if avoidable; use a secrets manager.
- The `/config` endpoint exposes non-sensitive config. Ensure it never returns secrets, tokens, or internal IPs.
- `curl -v` shows request/response headers. In production, use `--no-verbose` or structured logging instead of ad-hoc curl debugging.
- The `--reload` watcher uses file system events. In shared environments, this could theoretically expose file access patterns.

---

## Hint-Ladder Exercises (Part C)

### Exercise C.1 — Start and verify the server
**Task:** Start the server, verify all three endpoints return expected JSON, and check the health status code.

**Hint 1:** Run `uv run uvicorn app.main:app --reload` in one terminal.
**Hint 2:** In another terminal, test each endpoint with `curl.exe -s`.
**Hint 3:** Use `curl.exe -s -o NUL -w "%{http_code}\n"` for the status code.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Terminal 1
uv run uvicorn app.main:app --reload

# Terminal 2
curl.exe -s http://127.0.0.1:8000/
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s http://127.0.0.1:8000/config
curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/health
```

</details>

### Exercise C.2 — Environment variable override
**Task:** Stop the server, set `ENVIRONMENT=staging` and `LOG_LEVEL=warning`, restart, and verify `/config` reflects the changes.

**Hint 1:** Use `$env:VAR = "value"` in PowerShell to set variables for the current session.
**Hint 2:** The variables only affect the current terminal session.
**Hint 3:** Clear them with `Remove-Item Env:VAR` when done.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Stop server with Ctrl+C
$env:ENVIRONMENT = "staging"
$env:LOG_LEVEL = "warning"
uv run uvicorn app.main:app --reload

# In another terminal
curl.exe -s http://127.0.0.1:8000/config

# Cleanup
Remove-Item Env:ENVIRONMENT
Remove-Item Env:LOG_LEVEL
```

</details>

### Exercise C.3 — Inspect OpenAPI schema
**Task:** Fetch `http://127.0.0.1:8000/openapi.json` and find the `/health` operation definition.

**Hint 1:** Use `curl -s http://127.0.0.1:8000/openapi.json | python -m json.tool` for pretty output.
**Hint 2:** Look under `paths -> /health -> get`.
**Hint 3:** Notice the `responses` object describes the 200 response schema.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s http://127.0.0.1:8000/openapi.json | python -m json.tool
```

</details>

### Exercise C.4 — Test without reload
**Task:** Start the server without `--reload`, make a request, then stop it. Compare startup time.

**Hint 1:** `uv run uvicorn app.main:app` (no `--reload`).
**Hint 2:** Notice faster startup and no reloader process.
**Hint 3:** This is how production starts.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
uv run uvicorn app.main:app
# Test in another terminal
curl.exe -s http://127.0.0.1:8000/health
# Ctrl+C to stop
```

</details>

---

## Active recall — Part C

**Basic (5):** What starts the FastAPI server? What does `--reload` do? What does `/health` return? Where are the docs? How do you stop the server?
**Conceptual (5):** `127.0.0.1` vs `0.0.0.0`? What does `$PORT` mean? Why no `--reload` in production? How do environment variables reach the app? What does OpenAPI describe?
**Coding (3):** Start uvicorn; curl `/health`; override an environment variable; open `/docs`; run without reload.
**Real-world scenario (2):** Port 8000 is already in use; how do you diagnose it? The app works locally but not on Render; what do you check?
**Explain it to a child (1):** Explain a development server to a 10-year-old.
