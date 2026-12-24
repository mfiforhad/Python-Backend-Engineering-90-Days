# TODO — Audit remediation for chapters 00–09 + 02a

Source of truth: `PLAN.md` (structure/template), `PROMPT.md` (topic inclusion), `PROGRESS.md` (status).
Scope: full-course hard Template v2/DoD failures plus consistency polish across `00`–`09` and `02a`.
Status rule: chapters move to **Review** after fixes; **Done** only after the remediation is verified. A deep review on 2026-12-06 found blockers and important defects in the Phase 15 additions. Phase 16 landed on 2026-12-06 (Decision D18): `00`–`09` and `02a` are **Done**, `04`'s PostgreSQL 19 re-baseline is closed, and the course moves to **Stage 4**.

## Phase 0 — Preserve removed content
- [x] Create `book/optional/` and archive `00` Part F–H primers as `toolchain-primers.md`
- [x] Archive `02` Part I CI as `first-ci.md`
- [x] Archive trimmed `01` Part E advanced frontend notes as `frontend-debugging.md`
- [x] Leave short pointers from the chapters and `PROGRESS.md`

## Phase 1 — `03` and `02a`
### `book/03-sql-and-database-design.md`
- [x] Add `02a` to nav and `Before you start`
- [x] Add `## Production considerations` and `## Security notes`
- [x] Teach BCNF after 3NF; add recall/checkpoint
- [x] Add `ON UPDATE CASCADE` example and trade-off
- [x] Expand audit columns (`created_at`, `updated_at`, `deleted_at`, optional `created_by`/`updated_by`)
- [x] Add 5–7 labeled analogies
- [x] Add day 60 to spaced repetition

### `book/02a-linux-wsl2-and-shells.md`
- [x] Add users/groups coverage
- [x] Add processes/signals coverage
- [x] Add Linux networking coverage
- [x] Add environment-variable depth
- [x] Add cross-shell quoting/line-continuation/path-separator matrix
- [x] Add `.gitattributes` coverage
- [x] Add Docker bind-mount permission notes
- [x] Extend recall/exercises for new topics
- [x] Change `taskapi` → `app` so the script works before `03`
- [x] Replace unverified `10x` claims
- [x] Add `RUN IN` labels to every code block
- [x] Add 3–5 analogies and day 60
- [x] Sync flashcards/TSV

## Phase 2 — `01`
- [x] Add ETag/`If-None-Match`/304 lab
- [x] Add HTTP caching section
- [x] Add rate-limiting/throttling depth
- [x] Add RFC 9457 problem-details and update error examples
- [x] Add SSE/WebSockets/long-polling overview
- [x] Add routers/firewalls/NAT/forward-vs-reverse proxy coverage
- [x] Add Part A active recall
- [x] Convert Parts B–E recall to `5/5/3/2/1`
- [x] Add chapter-level `## When to use / when not to`
- [x] Add 5–7 labeled analogies
- [x] Fix all `RUN IN: Shell` labels
- [x] Fix CMD `Resolve-DnsName`/`Test-NetConnection` rows
- [x] Fix broken CMD JSON and literal newlines in curl `-w`
- [x] Trim advanced frontend depth; keep network-tab lab
- [x] Add day 60

## Phase 3 — `02`
- [x] Remove Part I CI; archive and point to chapter `13`
- [x] Add `02a` to nav and `Next`
- [x] Replace `5/5/5` recall sets with `5/5/3/2/1` for Parts A–H
- [x] Add 12-question chapter recall
- [x] Remove CI references from tree/checkpoints/exercises/flashcards/spaced/resources/quick reference
- [x] Export all 20 flashcards; update deck note to `02-020`
- [x] Add `RUN IN` labels
- [x] Add day 60

## Phase 4 — `00`
- [x] Remove duplicate `A.2`
- [x] Remove duplicate `Checkpoint A`
- [x] Replace Part F–H with short install/verify toolchain section
- [x] Remove stale Ruff config (`ANN101`/`ANN102`, `TCH`)
- [x] Remove pytest/Ruff/mypy primers, exercises, flashcards 13–21, related diagrams
- [x] Keep 12 flashcards; confirm TSV match
- [x] Remove Day +21 toolchain task; add Day 60
- [x] Move `## When to use / when not to` into template order
- [x] Update remaining shell labels and tracker counts

## Phase 5 — Trackers and TSVs
- [x] `book/revision/00-03-foundations.tsv`: keep 12 `00` cards; add `02-013`–`02-020`
- [x] `book/revision/02a-linux-wsl2-shells.tsv`: add cards for new topics, keep 10–20
- [x] `book/README.md`: set `00`, `01`, `02`, `02a`, `03` to Review; link `02a`
- [x] `PROGRESS.md`: status Review; correct counts/claims; add audit log entry
- [x] Do not start `06` until review is complete

## Phase 6 — Verification
- [x] Compare flashcard tables with TSV counts/IDs
- [x] Confirm `Day 60` in all five chapters
- [x] Confirm no `RFC 7807`, no `RUN IN: Shell`, no CMD `Resolve-DnsName`/`Test-NetConnection`, no literal newlines in curl `-w`
- [x] Confirm `02a` in `02`/`03` navigation and `03` in `02a`
- [x] Confirm `03` production/security; `01` chapter `When to use`; `01`/`03` analogies
- [x] Confirm `00` no duplicate headings and no stale Ruff rules
- [x] Re-check fences/details, Mermaid keywords, anchors, no TODOs
- [x] Mark untested WSL2/Render/Docker commands `NOT YET RUN` in `PROGRESS.md`
- [x] V6 (2026-12-02): re-ran audit-remediation commands for `00`, `01`, `02`, `02a`, `03`; fixed `00` port-conflict exercise and `http.server` expected output, `03` cascade snippet, and `01` CMD batch note; see `PROGRESS.md`

## Phase 7 — `04` PostgreSQL Engineering (complete)

### 7a — PostgreSQL 19 baseline
- [x] `docker-compose.yml`: `postgres:16` → `postgres:19`
- [x] `04-operations-and-security.md`: `postgres:18` → `postgres:19`
- [x] `00`/`README`: prerequisite `PostgreSQL 15+` → PostgreSQL 19
- [x] `01`: present `uuidv7()` as 18+ (baseline 19); keep `gen_random_uuid()` as the <18 compatibility path
- [x] `02`: update version references and the invalid composite-index claim
- [x] `04`: “PostgreSQL 15+” → “Since PostgreSQL 15 (including 19)”
- [x] `00-setup.md`: Docker image/expected output → 19; native section: 19 if a reliable winget package exists, otherwise 17 as an explicitly labeled fallback (never equivalent to the baseline)
- [x] `05`: expected version string → 19.x
- [x] Add “Version baseline and compatibility” to `04/README.md`; document PG16 caveats and the `down -v` data-directory step
- [x] Leave `Python-Backend-Engineering-90-Days.md` unchanged (archival; D13)

### 7b — Structure and navigation
- [x] `00`: Part C → B; `C1–C3` → `B1–B3`; `Checkpoint C` → `Checkpoint B`
- [x] `01`: Part B → C; `B1–B7` → `C1–C7`; `Checkpoint B` → `Checkpoint C`
- [x] Keep `D`–`J` unchanged; do not touch literal `'B1'`/`'B2'` data in `03`
- [x] Remove `00` duplicate tail (first `Practice`/`Active recall`/`Flashcards`/`Quick reference`); keep the complete block
- [x] Consolidate `00` common-error sections into one
- [x] Reorder `04/README`: `New terms` before content; `Next` after `Resources`
- [x] Verify headings, checkpoints, exercise references, `Next` links, and anchors

### 7c — Correctness
- [x] Replace 29× `-U taskapi` with `-U app`; keep `-d taskapi`
- [x] `01 D1`: `Ada L.` → `Ada Lovelace`
- [x] `01 D5`: totals 33335/33336/33334; done 3333/3335/3333; todo 13334 each
- [x] `02 E2`: remove impossible `Index Cond: status` on `(project_id,status)`; show Seq Scan/full-index-filter; update rows
- [x] `02 E8`: fix the failed `CREATE INDEX CONCURRENTLY` + `DROP` sequence
- [x] `02`: invalid concurrent index cause = failed/canceled build
- [x] `02 E10`: remove duplicate `users_email_lower_idx`; reuse `users_email_lower_key`
- [x] `03 H1`: remove `FOR KEY SHARE` from `FOR NO KEY UPDATE` conflicts
- [x] `03 H7`: label `app_rw` as created in `04 J1`
- [x] `04 J2`: tenant counts 50004/50001; add `RESET app.tenant_id` before the no-tenant query; “`app` is a superuser”
- [x] `04`: standardize `pgaudit`
- [x] `01`: remove the wrong “chapter 16” reference; point to the new exclusion-constraint section
- [x] Fix `01 C2` wording; make exercises idempotent
- [x] Recompute all hard-coded counts on PostgreSQL 19

### 7d — Missing promised content (PLAN §9)
- [x] `01`: add `C8. Exclusion constraints` (`btree_gist`, `bookings`, overlap `23P01`)
- [x] `03`: add `H8. M3 — prevent double-booking`
- [x] `03`: add `H9. M4 — wallet ledger with idempotency`
- [x] Extend `00` lab SQL with idempotent `rooms`, `bookings`, `accounts`, `ledger_entries`, and `btree_gist`
- [x] Add exercises, solutions, recall questions, flashcards, and TSV rows for the new sections

### 7e — Template v2 / PLAN §14
- [x] Add `## Production considerations` and `## Security notes` to all five files; rename `04/README` “Production checklist” and split out Security
- [x] Rewrite `00` recall set (5/5/3/2/1) around ACID, MVCC, WAL, query planner, autovacuum
- [x] Add the 5th `00` exercise with hint ladder + solution
- [x] Add Day 60 to every spaced-repetition plan
- [x] Ensure every exercise has hints + a full solution
- [x] Add 5–7 analogies per file where missing (`00` 5, `01` 6, `02` 6, `03` 7, `04` 7)
- [x] Shell audit: every command labeled; `docker compose` blocks marked `Any shell`; `New-Item` has CMD/Git Bash variants
- [x] Sync flashcards/TSV and README counts
- [x] Verify every resource URL and difficulty tag
- [x] Validate Markdown: fences, `<details>`, anchors, Mermaid, no TODOs

### 7f — Documentation sync
- [x] `04/README`: version baseline, file summaries, card counts, index count, 05 status/DB claim, size, C8/M3/M4
- [x] `book/README.md`: `04` → Review; `05` → Done; mark the roadmap file archival
- [x] `PROGRESS.md`: keep `04` in Review; update checklist, counts, and verification log
- [x] `PLAN.md`: version target and compatibility note
- [x] `TODO.md`: close Phase 7 items as they land

## Phase 8 — `04` verification
> **Approved and run 2026-11-29:** destructive `docker compose down -v` reset authorized and executed. V7 passed on PostgreSQL 19.0. **V8 done 2026-12-01:** hard-coded counts and all 25 exercises checked. Remaining: user sign-off.
- [x] `docker compose down -v`, then `docker compose up -d db`; confirm `SELECT version()` returns PostgreSQL 19
- [x] Create `taskapi` and run the chapter 03 schema/seed (`CREATE DATABASE taskapi;`, then the C.1–C.7 and D.1–D.4 SQL) before the `04` lab
- [x] Create `sql/04-lab.sql` from `00` B1 (temporary verification copy), then run it twice; confirm idempotency
- [x] Re-run D1, D5, E2, E8/E9, J2, J3, C8, M3, M4; paste real outputs
- [x] Re-run all exercise solutions, including the new ones
- [x] Run Markdown/anchor/link validation and URL checks
- [x] Update `PROGRESS.md` V7/V8 and the verification log; keep `04` in Review until sign-off

> **V7 result (2026-11-29):** PostgreSQL 19.0. The lab ran twice cleanly (`UPDATE 5`, then `UPDATE 0`; notices only). D1/D5 matched; E2 showed a PG18+ skip scan before the matching index and 0.067 ms after; E8/E9, J3, C8, H8, and H9 passed; J2 returned 50,004/50,001 and 0 in a fresh session. Fixed the PG18+ volume mount (`/var/lib/postgresql`), removed the colliding fixed `container_name`, corrected E2's skip-scan explanation, and corrected J2's `RESET`/fresh-session behavior.

> **V8 result (2026-12-01):** D3/D4/D6/D7/D8 and G3/G4 matched. All 25 exercises ran. Fixed E4 to use `VACUUM (ANALYZE, INDEX_CLEANUP ON)` for `Heap Fetches: 0`; made the `01` audit-trigger exercise repeatable; clarified fresh-session RLS behavior in `04`; added Git Bash path handling for `pg_dump`.

## Phase 9 — Curriculum additions (2026-12-01)

Direction recorded in `PLAN.md` §9/§11, `PROMPT.md`, and `PROGRESS.md` D14. These are planned content changes. Do not publish chapter prose until every command is run and labeled, per `PLAN.md` §14.

### 9a — Chapter `02`: Makefile/Taskfile
- [x] Add a short section: why task runners, `make` vs `task`, and a minimal `Makefile` / `Taskfile.yml`
- [x] Add a hint-ladder exercise that wraps `uv sync`, `ruff`, `mypy`, and `pytest`
- [ ] Verify commands in PowerShell, CMD, Git Bash, and WSL2 Bash; label every shell
  - **Blocked (environmental, not content):** Task 3.54.0 and GNU Make 4.4.1 verified in CMD, Git Bash, and WSL2 (`make help`). PowerShell blocks third-party executables on the authoring machine (`Access is denied` for `uv`, `python`, `git`, `make`, `task`); built-in cmdlets such as `Resolve-DnsName` and `Get-NetTCPConnection` work. Recorded in V6/D16. The chapter labels the PowerShell gap `NOT YET RUN`; this checkbox stays open until verified on a policy-permitting machine.
- [x] Add pointers from `13` without duplicating the tutorial
- [x] Update recall, flashcards/TSV, and quick reference

### 9b — Chapter `12`: code review practice
- [x] Add a section covering correctness/requirements; readability/maintainability; error handling/security; test coverage
- [x] Cover constructive comments (blocking vs nit) and responding to feedback
- [x] Cover reviewing AI-generated code (verification, secrets, licensing)
- [x] Add a guided exercise: review a deliberately flawed FastAPI PR and produce a review report
- [x] Add a review checklist, recall questions, and flashcards

### 9c — Optional dev containers (`book/optional/dev-containers.md`)
- [x] Explain what a dev container is
- [x] Explain the purpose of `devcontainer.json`
- [x] Configure a reproducible development environment and use it with VS Code and Docker
- [x] Contrast it with ordinary Docker application deployment
- [x] Link from `13`; mark the chapter 🔵
- [x] Label anything unrun as `NOT YET RUN`
- [ ] Test the configuration end to end (open the container and run the tests inside)
  - **Blocked (infrastructure):** Docker daemon was down during authoring; queued with V21. The chapter explicitly says not to claim it works until opened and tested.

### 9d — M3/M4 standalone specs
- [x] Write `book/projects/M3-booking-system.md`
- [x] Write `book/projects/M4-wallet-ledger.md`
- [x] Add `book/projects/README.md` catalog
- [x] Add `book/projects/solutions/README.md` policy; no solutions yet
- [ ] Freeze the M3/M4 acceptance tests after learner review
  - **Deferred gate:** requires an independent learner attempt; not actionable during authoring.
- [ ] Later: publish reference solutions only after the independent attempt window
  - **Deferred gate:** policy is published; solutions remain intentionally unpublished.

### 9e — Tracker sync
- [x] `PLAN.md`, `PROMPT.md`, `PROGRESS.md`, and `book/README.md` updated
- [x] Sign off `00`, `01`, `02a`, `03`, `04` (2026-12-02); `02` was already signed off
- [x] Keep the `PROGRESS.md` project tracker current as 9a–9c land

> **Phase 9 status (2026-12-13):** 9a–9c content is complete and linked; `12` carries the code-review section, flawed-PR exercise, checklist, recall, and two review flashcards, and `13` points to the optional dev-containers tutorial. Remaining items are open by design, not omission: PowerShell verification for 9a (blocked by host policy, recorded in V6/D16), the dev-container end-to-end test (Docker daemon down; queued in V21), and the M3/M4 freeze/reference-solution gates (9d), which require an independent learner attempt.

## Phase 10 — Chapter 06 (2026-12-02)

- [x] Build the Task API from the Chapter 05 data layer (users, tasks, comments models; Alembic migrations)
- [x] Add FastAPI settings, sync session dependency, routers, lifespan, middleware, domain errors, and OpenAPI tags
- [x] Implement user registration and task CRUD with validation, pagination, filtering, sorting, and soft delete
- [x] Write `book/06-fastapi-fundamentals.md` with Template v2 sections and five hint-ladder exercises
- [x] Add 14 flashcards and `book/revision/06-fastapi-fundamentals.tsv`
- [x] Verify on PostgreSQL 19: Alembic chain, Uvicorn/curl, 10 pytest tests, ruff, mypy
- [x] User review/sign-off for `06` (2026-12-03)
- [x] Keep `05` and `06` cross-links and trackers in sync

## Phase 11 — Chapter 07 (2026-12-02)

- [x] Add app factory, validated settings, docs/CORS switches, and app-state DB/session factories
- [x] Add request IDs, JSON logs, and RFC 9457 problem+json handlers
- [x] Add cursor pagination, idempotency keys, bounded bulk creates, 202 import jobs, deprecation headers, and streaming CSV export
- [x] Add idempotency/job models, migration `8c40747324ff`, and 11 contract tests
- [x] Write `book/07-professional-fastapi.md` with Template v2 sections and five hint-ladder exercises
- [x] Add 14 flashcards and `book/revision/07-professional-fastapi.tsv`
- [x] Verify on PostgreSQL 19: migration, Uvicorn/curl, 21 pytest tests, ruff, mypy
- [x] User review/sign-off for `07` (2026-12-03)
- [x] Keep `06` and `07` cross-links and trackers in sync

## Phase 12 — Chapter 08 (2026-12-02)

- [x] Add Argon2 password auth, email verification tokens, and a development console outbox (Mailpit documented, not run)
- [x] Add JWT access tokens, rotating refresh tokens, reuse detection, logout, and password reset
- [x] Add RBAC/permission map, admin-only users, and ownership checks on every task route (read, write, list, bulk, import, export)
- [x] Add login rate limiting, lockout, audit logs, security headers, and production settings guards
- [x] Add `refresh_tokens`, `action_tokens`, and `audit_logs` models plus migration `b7f1e2a9c4d0`
- [x] Write `book/08-auth-authorization-security.md` with Template v2 sections, analogies, OWASP/STRIDE/privacy, and five hint-ladder exercises
- [x] Add 20 flashcards and `book/revision/08-auth-authorization-security.tsv`
- [x] Verify on PostgreSQL 19: migration upgrade + downgrade/upgrade round trip, live Uvicorn auth flow, 39 pytest tests (including bcrypt compatibility), ruff, mypy
- [x] User review/sign-off for `08` (2026-12-03)
- [x] Keep `07`/`08`/`09` cross-links and trackers in sync
- [x] Run Mailpit, `pip-audit`, and the local Vault path (2026-12-03); cloud KMS remains blocked on credentials

## Phase 13 — 06–08 review remediation and live verification (2026-12-03)

- [x] Apply the D15 remediation across `06`, `07`, and `08` (error contract, request IDs, audit request IDs, idempotency race, DB name, refresh wording, complete refresh rotation, recall format)
- [x] Re-run the migration upgrade → downgrade → upgrade round trip on a scratch PostgreSQL 19 database
- [x] User sign-off for `06` (2026-12-03)
- [x] User sign-off for `07` (2026-12-03)
- [x] Live-test Mailpit SMTP delivery (verification link received through Mailpit; `/verify-email` returned `200`)
- [x] Run `pip-audit` against the `task-api` environment: `No known vulnerabilities found`
- [x] Live-test the bcrypt → Argon2 lazy-upgrade path (`tests/test_security.py`)
- [x] Run the local Vault path (`kv put`/`kv get`); cloud KMS blocked: no AWS/GCP/Azure credentials or CLI
- [x] Update the chapter 08 "NOT YET RUN" note and checklists with the actual results
- [x] User sign-off for `08` after the live checks (2026-12-03)

## Phase 14 — Chapter 09 async upgrade (2026-12-03)

- [x] Write `book/09-async-python-concurrency.md` with Template v2 sections, analogies, 20 recall questions, 5 hint-ladder exercises, and 25 flashcards
- [x] Add `book/revision/09-async-python-concurrency.tsv`
- [x] Convert the Task API to `create_async_engine`, `AsyncSession`, `asyncpg`, async routes, async background jobs, and streaming export
- [x] Add the HTTPX fan-out endpoint with per-target timeouts, a semaphore, and partial failures
- [x] Add migration `5a1c9e7d2b30` for timezone-aware core timestamps
- [x] Verify 41 pytest tests, ruff, mypy, Alembic head, and live Uvicorn health through asyncpg
- [x] User review/sign-off for `09` (D16 waiver: PowerShell blocked; 25-card deck and compressed part recall accepted)
- [x] Keep `08`/`09`/`10` cross-links and trackers in sync

## Phase 15 — Full-course audit remediation (2026-12-05)

Scope: `00`–`09` plus `02a`. Decision D17: **Option A** — keep the Task API labs for continuity, add the required e-commerce schema project in `03`, and make Project P2 consume that schema. Chapters move to **Review** after fixes; **Done** only after user verification.

### 15a — Planning and trackers
- [x] Add D17 to `PROGRESS.md` (Option A, OAuth2/TOTP depth, status policy)
- [x] Correct flashcard/TSV counts in `PROGRESS.md` and `TODO.md`
- [x] Update chapter statuses to Review after fixes land

### 15b — P0 contract gaps
- [x] `01`: add a real `## Part C — REST design` section; teach versioning, content negotiation, pagination/filtering/sorting/searching, REST vs GraphQL/gRPC; add the `task-api-design.md` lab and checkpoint
- [x] `01`: add hint ladders to the 12 Practice exercises
- [x] `03`: add the required e-commerce database project (ERD, DDL, relationships, constraints, indexes, documentation) and link it to P2
- [x] `04`: add stored procedures/functions, write skew, and full-text basics (`tsvector`, `ts_rank`, `pg_trgm`)
- [x] `04`: document PostgreSQL 19 `REPACK (CONCURRENTLY)` and keep `pg_repack` as the pre-19 option
- [x] `05`: fix the “same database” wording; add migration-conflict teaching (`multiple heads`, `alembic merge`, branch review)
- [x] `08`: add a TOTP/MFA lab; deepen OAuth2/OIDC from awareness to a guided integration exercise or record an explicit waiver
- [x] Add `book/projects/P0-hello-api.md`, `P1-task-management-api.md`, and `P2-secure-ecommerce.md`; link them from `book/README.md` and the chapters

### 15c — Template and consistency
- [x] `04`: merge duplicate “Common errors” sections; restore template order in `00` and `README`
- [x] `04/00`: give Exercise 4 a second hint
- [x] `02`: trim the deck to 20 cards and sync `book/revision/00-03-foundations.tsv`
- [x] `07`/`09`: link TSV deck exports; add IDs to the `09` cards
- [x] `00`: sync the Python version outputs; remove the duplicate Part B/C recall blocks
- [x] Normalize navigation to include `02a` and use “Stage” instead of “Phase”/“Part 2”
- [x] Fix stale `04/04` “(planned)” text, the `02a` roadmap anchor, and the M3/M4 `#chapter-lessons` anchors
- [x] Update `PROGRESS.md` card counts and chapter statuses

### 15d — Verification
- [x] Markdown fences and `<details>` balanced
- [x] Local links and anchors resolve
- [x] Flashcards match TSV IDs/counts
- [x] Required-topic greps pass (`GraphQL`, `gRPC`, content negotiation, e-commerce DDL, `CREATE PROCEDURE`, write skew, `tsvector`, `REPACK`, TOTP, `alembic merge`)
- [x] Re-run the command/evidence checks that do not require blocked PowerShell executables
  - 2026-12-05 live PostgreSQL 19 checks passed: `03` Part I all 9 SQL blocks; `04` functions/procedures, full-text/`pg_trgm`, concurrent write-skew (both rows `false`), Serializable abort, and `REPACK (CONCURRENTLY)`; `08` MFA migration up/down, TOTP, and OAuth registration; `alembic heads` is a single head.
  - Fixed during execution: `03` sample order now inserts as `paid` so revenue/top-product reports return rows; `04` procedure no longer references nonexistent `completed_at`, full-text no longer references nonexistent `notes`, and `tasks_archive` now has the columns the procedure inserts.
  - Structural/content validators still pass with 0 errors, 0 warnings. PowerShell external `.exe` execution remains blocked, but was not needed for these checks.
- [x] Update `PROGRESS.md` verification log; set `00`–`09` and `02a` to Review
  - Done 2026-12-05: all chapters set to **Review**; D17 marked completed (Review); verification log updated.
## Phase 16 — Deep-review remediation before Done (2026-12-06)

A deep review of the Phase 15 additions found 6 blockers and several important defects. `00`–`09` and `02a` stay in **Review**; move to **Done** only after 16a–16c land and 16d passes. Decision D18.

### 16a — Blockers
- [x] `05`: fix the `display_name` timeline (B.2 model + C.4 migration vs lab + E.1) and make the E.2 backfill output match the seed
- [x] `05`: make C.7 two-heads reproducible with a real branch demo, or label it conceptual; fix the path to `sqlalchemy-lab` and use `uv run alembic`
- [x] `03`: make Part I safe to re-run — add a `DROP DATABASE shop` reset note; guard setup DDL; make I.9 idempotent and stop the inventory reset from corrupting state
- [x] `08`: fix TOTP replay detection (use the submitted code's step), persist the accepted step, consume `mfa_token` on `/mfa/verify`, return tokens, and verify recovery codes
- [x] `08`: make the OAuth/OIDC lab runnable — add `SessionMiddleware`/`itsdangerous`, select an OIDC provider (or split GitHub OAuth2), show `link_or_create_user`, and a real mocked test
- [x] `P2`: fix the Part I anchor (`#part-i--design-an-e-commerce-schema`) and align `carts`/`cart_items`/`audit_events` with `03`

### 16b — Important
- [x] `03`: seed a `payments` row for order 201; reconcile item/payment `ON DELETE CASCADE` with the “never delete history” rule; document the computed order total; add a Part I practice exercise
- [x] `01`: fix the POST-tag idempotency contradiction; fix CMD JSON quoting; add `(time-box: X minutes)` to every exercise; fix the cursor/index/hint mismatches; add the JSON `400` handler note
- [x] `projects`: add coding exercises and database design to P0/P1/P2; fix P0's `/health` 503 claim
- [x] `02a`: add canonical `## Production considerations` and `## Security notes`; normalize the TSV header/IDs
- [x] `00`: replace `brew install postgresql@16` with 19 (or label the 17 fallback); add the Stage/`02a` breadcrumb
- [x] `04`: fix the compatibility claim (`REPACK` is PG19-only); update stale expected output; add `IF NOT EXISTS` to the GIN/trgm indexes; use a real project id; add new terms/quick-reference/recall entries
- [x] `05`: drop `full_name` in the contract step or reword the narrative; fix E.2 output; remove or perform the “diagnosed multiple heads” claim; add revision-id variance notes; use timezone-aware timestamps; fix common-error #2

### 16c — Nits / consistency
- [x] `optional/frontend-debugging.md`: RFC 7807 → RFC 9457
- [x] `09`: section order, “Resources” naming, Day-60 spelling
- [x] `projects/README.md`: series table
- [x] `08`: final security checklist + A.10 `EXPECTED`
- [x] `04`/`05`: template order and duplicate resource title

### 16d — Verify and move to Done
- [x] Re-run structural checks (fences, details, links/anchors, TSV IDs/counts, required topics, Day 60)
- [x] Re-run changed SQL on PostgreSQL 19 (`03` Part I setup + I.9 twice: idempotent, stock 10→8); changed Python remains illustrative (`NOT YET RUN` — no MFA/OAuth code in `task-api`)
- [x] `PROGRESS.md`: set Done for `00`–`09` + `02a`; Stage 4; D17 signed off; refresh the retrofit table and logs; rewrite Next action
- [x] Update `book/README.md` and close this phase

## Phase 17 — Chapter 10 caching, jobs, and messaging (2026-12-08)

### 17a — Build
- [x] Add Docker Compose services for PostgreSQL 19 and Redis 7 (with `REDIS_PORT` override)
- [x] Add `redis[hiredis]` and the fail-open cache wrapper; cache `GET /tasks/stats` with TTL and invalidation
- [x] Extend `jobs` (payload, attempts, `run_after`, locks, `finished_at`) and add `outbox_events`
- [x] Replace `BackgroundTasks` with a durable queue claim using `FOR UPDATE SKIP LOCKED`
- [x] Add `app/worker.py` with `--once`, stale recovery, retries/backoff, dead letter, and outbox relay
- [x] Make imports resumable by committing each task and `job.processed` together
- [x] Add a shared Redis rate limiter dependency for `POST /tasks/import` with `Retry-After`
- [x] Add the Celery comparison lab (`projects/backend-journey/task-api/labs/celery-lab/`)
- [x] Write `book/10-caching-jobs-messaging.md` (Template v2, 5 exercises, recall, deck, resources)
- [x] Export `book/revision/10-caching-jobs-messaging.tsv` (`10-001`–`10-020`)

### 17b — Verify
- [x] `uv run pytest -q` → `46 passed, 1 warning`
- [x] `ruff check app tests` and `mypy app tests` clean
- [x] Alembic `91c2ab7d4e10` upgrade → downgrade → upgrade
- [x] Docker Redis 7.4.11: stats TTL/invalidation; worker import; outbox delivery; dead letter; `429` + `Retry-After`
- [x] Celery lab returns `42`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords
- [x] Update `book/README.md`, `PROGRESS.md`, `PLAN.md`; set Chapter 10 to **Review**

## Phase 18 — Chapter 10 sign-off remediation (2026-12-08)

### 18a — Outbox correctness and schema
- [x] Add `locked_at`, `locked_by`, and `dead_at` to `OutboxEvent`; update `91c2ab7d4e10` in place and rebuild the lab schema
- [x] Declare `ix_outbox_claim` in the model; make `uv run alembic check` clean
- [x] Claim outbox events with a lease; clear locks on success and failure
- [x] Retry delivery with backoff and set `dead_at` after `max_attempts` so `drain()` terminates
- [x] Add tests for retry→dead, leased claiming, and non-blocking drain

### 18b — Cache invalidation
- [x] Add `invalidate_task_stats` and pass a cache through `drain`/`run_once`/`run_forever`
- [x] Invalidate stats when an import finishes; remove the misleading enqueue-time invalidation
- [x] Add a test that imports tasks and verifies fresh stats

### 18c — Chapter content
- [x] Add `execute_job`, payload/total validation, and worker settings (`JOB_STEP_DELAY_SECONDS`)
- [x] Fix B.6 migration ordering, requeue SQL, shell labels, outbox states, and the redis-py URL
- [x] Add exactly-once and Celery Beat notes
- [x] Add B.8 caching patterns (read-through, write-through, write-behind, warming, refresh-ahead)
- [x] Add F.2b lighter alternatives (RQ, Dramatiq, arq, Huey) with the outbox caveat
- [x] Add Exercise 6 token-bucket limiter (M6) and update the fixed-window pointer
- [x] Restructure cumulative recall to 5/5/3/2/1; record the compressed per-part note

### 18d — Verify and close
- [x] `pytest`, `ruff`, `mypy`, `alembic check`, migration downgrade/upgrade
- [x] Live Redis 6379/6380: stats/import invalidation, outbox success/failure/dead, 429, Celery
- [x] Foreground worker, Uvicorn 8000/8010, resource URLs, structural checks
- [x] Run the changed exercise solutions (Lua limiters, schema/timeout/audit where applicable)
- [x] Update `PROGRESS.md`, `PLAN.md`, `book/README.md`; mark M6 covered
- [x] Sign off Chapter 10 with the user (2026-12-08)

## Phase 19 — Chapter 10a realtime and Project P3 (2026-12-09)

### 19a — Build
- [x] Add chat models: rooms, members, durable messages, monotonic `seq`, client-message idempotency
- [x] Add REST routes for rooms, membership, history, and presence
- [x] Add WebSocket chat with auth, room authorization, heartbeat, presence, and fan-out
- [x] Add SSE history replay, `Last-Event-ID`, live Pub/Sub delivery, and keepalive
- [x] Add Redis Pub/Sub fan-out and expiring per-connection presence
- [x] Add migration `13d5815978dc` and rebuild the lab schema
- [x] Add 12 realtime tests and fake-Redis test wiring
- [x] Fix the PostgreSQL 19 Compose volume mount (`/var/lib/postgresql`)
- [x] Write `book/10a-realtime-websockets-sse.md` (Template v2, exercises, recall, deck, resources)
- [x] Write `book/projects/P3-realtime-chat.md`
- [x] Export `book/revision/10a-realtime-websockets-sse.tsv` (`10a-001`–`10a-020`)
- [x] Update `book/README.md` and `book/projects/README.md`; set Chapter 10a to **Review**

### 19b — Verify
- [x] `uv run pytest -q` → `61 passed, 1 warning`; realtime tests `12 passed`
- [x] `ruff check app tests` and `mypy app tests` clean
- [x] `alembic check` clean; migration `13d5815978dc` downgrade/upgrade round-trip
- [x] Two-instance smoke: cross-instance WebSocket fan-out, presence cleanup, SSE replay/live, history
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs
- [x] Verify all chapter resource URLs return HTTP 200
- [x] Final rerun after tracker/chapter edits; stop smoke servers

### 19c — Sign off
- [x] Update `PROGRESS.md` and `PLAN.md` verification evidence
- [x] Request user sign-off for Chapter 10a and P3 (2026-12-10)
- [x] After approval, commit/push book and task-api repos; close Phase 19

## Phase 20 — Technical accuracy and production-scenario remediation (2026-12-10)

See `PLAN.md` §23. This is a correction and production-readiness pass, not a new chapter.

### 20a — Chapter 03 PostgreSQL UUID identity correction
- [x] Replace the invalid `UUID GENERATED ALWAYS AS IDENTITY` active-recall question
- [x] Add a short explanation and examples: `UUID DEFAULT gen_random_uuid()` vs `BIGINT GENERATED ALWAYS AS IDENTITY`
- [x] Add an active-recall question that tests the distinction
- [x] Verify all affected examples against the official PostgreSQL documentation

### 20b — Chapter 09 modern Python GIL and free-threading
- [x] Clarify the default GIL-enabled CPython build
- [x] Explain free-threaded CPython in 3.13/3.14, including that it is not the default
- [x] Explain extension compatibility and per-build GIL state
- [x] Distinguish async concurrency, CPU parallelism, and free-threading

### 20c — Chapter 03 realistic e-commerce scenarios
- [x] Add inventory reservation versus deduction
- [x] Add order cancellation and refunds
- [x] Add partial payments and multiple payment attempts
- [x] Add product price/name snapshots at purchase time
- [x] Add customer address changes after checkout
- [x] Add retention, soft-deletion, and anonymization policies
- [x] Reinforce that `ON DELETE CASCADE` is unsafe for financial/audit history

### 20d — Chapters 10 and 10a distributed-systems failures
- [x] Add Redis and PostgreSQL outage scenarios
- [x] Add worker crash during external payment processing
- [x] Add duplicate payment webhooks and concurrent duplicate processing
- [x] Add lost acknowledgment after event delivery
- [x] Add WebSocket disconnect, API restart, and client reconnect scenarios

### 20e — Verify and close
- [x] Validate SQL against the supported PostgreSQL version
- [x] Verify Python version-specific claims against official Python documentation
- [x] Run relevant exercises and tests where practical
- [x] Check internal links, navigation, and progress counts
- [x] Update `PROGRESS.md` only after verification passes
- [x] Request user sign-off and close Phase 20 (2026-12-10)

## Phase 21 — Chapter 11 files, email, integrations, search (2026-12-10)

Scope: write and verify `book/11-files-email-integrations-search.md`. The technical-accuracy/durability remediation is verified; user sign-off remains.

### 21a — Build
- [x] Write the chapter with Template v2 sections, 6 hint-ladder exercises, 16 recall questions, 20 flashcards, resources, and quick reference
- [x] Export `book/revision/11-files-email-integrations-search.tsv` (`11-001`–`11-020`)
- [x] Link the chapter from `book/README.md`; mark M2/M5 specs written
- [x] Record Chapter 11 as **Review** in `PROGRESS.md`
- [x] Add `attachments` model, migration, storage abstraction, and upload/presign/complete/download routes
- [x] Add `webhook_endpoints` / `webhook_deliveries` models, signing, retry/dead-letter, inbound receiver, and SSRF checks
- [x] Add Jinja2 email templates and move email sending to the worker
- [x] Add CSV/Excel import with per-row error report and CSV-injection-safe export
- [x] Add generated `search_vector`, GIN/`pg_trgm` indexes, and the ranked search endpoint
- [x] Add tests for uploads, webhooks, import, and search

### 21b — Verify
- [x] `uv run pytest -q`; `ruff check app tests`; `mypy app`; `alembic check` on the corrected code — `94 passed, 1 warning`; ruff/mypy clean (73 source files); `alembic check` clean
- [x] Migration upgrade → downgrade → upgrade on PostgreSQL 19 after the in-place migration edits — `4f2a9c7e1b55` round-trip passed
- [x] Recheck affected live Mailpit/httpbin paths; optional MinIO pre-signed upload remains unverified and waived in D22 — live `httpbin` success `200`/`delivered`, `404` dead, `500` pending, and replay reset to `pending`
- [x] Exercise claims covered by automated tests; chapter snippets aligned to the tested app code (standalone copies were not executed)
- [x] Structural checks: fences/details, local links, TSV columns/count, no TODOs — 16,105 words; 108 fences (even); 34/34 details; 0 broken local links; 20-card TSV; resource URLs unchanged from the prior 27/27 pass
- [x] Finish final readiness report and request user sign-off for Chapter 11
- [ ] User sign-off for Chapter 11

## Phase 22 — Chapters 12–16 (2026-12-12)

Scope: write the remaining Stage 4 chapter (`12`) and the Stage 5 chapters (`13`–`16`) to Template v2. Chapters are written as **Draft** and move to **Review** only after the structural checks and the runnable parts are verified. Infrastructure that cannot run in the authoring environment (Docker engine remote API down, no cloud credentials) is labeled `NOT YET RUN` and tracked in the pending-verification queue instead of being claimed as tested.

### 22a — Chapter 12: testing and code quality
- [x] Write `book/12-testing-code-quality.md` with Template v2 sections
- [x] Cover the test pyramid, pytest fixtures/parametrization, async tests, `TestClient`, transactional test databases, factories/Faker, mocking and dependency overrides, coverage, contract tests, Hypothesis, Schemathesis, Playwright, and CI checks
- [x] Add the code-review practice section (correctness/requirements, readability, error handling/security, coverage, constructive comments, responding to feedback, reviewing AI-generated code)
- [x] Add the flawed-PR guided exercise and the M7 inherited-codebase lab
- [x] Export `book/revision/12-testing-code-quality.tsv` and link the chapter from `book/README.md`
- [x] V12 local verification (2026-12-18): Docker PostgreSQL 19.0 + Redis; `ch12_scratch` migrate + `alembic check`; full suite `96 passed, 1 warning in 206.48s`; 77% branch coverage; ruff check/format and mypy clean; Schemathesis 50/50 operations; Playwright probe `1 passed, 1 skipped`
- [x] Fix Schemathesis `ST101`: reject NUL bytes in register `display_name`/`full_name` at the schema boundary; add 2 regression tests in `tests/test_auth.py`
- [x] Bound WebSocket cleanup wait (`asyncio.wait(..., timeout=1.0)`) to stop `test_websocket_presence_and_message` flaking on presence cleanup
- [x] Add `.github/workflows/quality.yml` and pytest marker config; YAML validated; GitHub Actions runner `NOT YET RUN`
- [x] Update Chapter 12 with captured versions/outputs, 77% total, Playwright API/static-page harness note, and `SECRET_KEY` (not `JWT_SECRET`) in CI
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 12,400 words; 118 fences (even); 38/38 details; 0 broken links; 20-card TSV

### 22b — Chapter 13: deployment and DevOps
- [x] Write `book/13-deployment-devops.md` with Template v2 sections and 🟢/🟡 section labels
- [x] Cover production Docker builds, multi-stage builds, container security, Compose, Nginx, HTTPS, Gunicorn/Uvicorn, GitHub Actions CI/CD, migration deployment with expand/contract, graceful shutdown and health checks, feature flags, blue-green and rolling deploys
- [x] Cover one concrete cloud path and environment-specific configuration, and link the optional dev-containers tutorial
- [x] Export `book/revision/13-deployment-devops.tsv` and link the chapter from `book/README.md`
- [x] Label every unrun container/cloud/CI command `NOT YET RUN`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 10,000 words; 82 fences (even); 34/34 details; 0 broken links; 20-card TSV

### 22c — Chapter 14: observability
- [x] Write `book/14-observability.md` with Template v2 sections and 🟢/🟡 section labels
- [x] Cover structured JSON logs, redaction, request/correlation IDs, metrics (RED/USE), health/readiness/liveness, Prometheus/Grafana, OpenTelemetry traces, Sentry, SLIs/SLOs/SLAs, alerting, incident management, blameless postmortems, runbooks, and py-spy
- [x] Export `book/revision/14-observability.tsv` and link the chapter from `book/README.md`
- [x] Label unrun Prometheus/Grafana/OTel/Sentry steps `NOT YET RUN`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 10,144 words; 70 fences (even); 34/34 details; 0 broken links; 20-card TSV

### 22d — Chapter 15: performance and load testing
- [x] Write `book/15-performance-load-testing.md` with Template v2 sections
- [x] Cover latency vs throughput, percentiles, Little's law, `cProfile`, `py-spy`, database bottleneck analysis, query optimization, caching and pool tuning, Locust, k6, stress/spike/soak tests, capacity planning, and before/after benchmarking
- [x] Add the P4 load-test milestone and a results template
- [x] Export `book/revision/15-performance-load-testing.tsv` and link the chapter from `book/README.md`
- [x] Label load-tool/container runs `NOT YET RUN` where the environment blocks them
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 8,373 words; 70 fences (even); 34/34 details; 0 broken links; 20-card TSV

### 22e — Chapter 16: database scaling and high availability
- [x] Write `book/16-database-scaling-ha.md` with Template v2 sections
- [x] Cover pooling and PgBouncer, primary-replica replication, lag, read splitting, failover, partitioning, sharding fundamentals and shard-key selection, CQRS, and the "optimize first" ladder
- [x] Revisit M4 ledger invariants under replicas and partition the audit table as a lab
- [x] Export `book/revision/16-database-scaling-ha.tsv` and link the chapter from `book/README.md`
- [x] Label multi-node/PgBouncer/replica steps `NOT YET RUN`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 9,848 words; 98 fences (even); 37/37 details; 0 broken links; 20-card TSV

### 22f — Tracker sync and verification
- [x] Update `book/README.md` status rows for `12`–`16`
- [x] Update `PROGRESS.md` tracker, decision log (D24), and pending-verification queue (V12+)
- [x] Update `PLAN.md` status and Next action
- [x] Re-run the Markdown structural validation across all five chapters and record counts in `PROGRESS.md`

## Phase 23 — Chapters 17–19 (2026-12-13)

Scope: write the final Stage 5 chapters (`17`–`19`) to Template v2. They are written as **Draft** and move to **Review** only after structural checks and the runnable parts are verified. Infrastructure that cannot run in the authoring environment (Docker daemon down, no multi-node database, no cloud/backup target) is labeled `NOT YET RUN` and tracked in the pending-verification queue instead of being claimed as tested.

### 23a — Chapter 17: disaster recovery and business continuity
- [x] Write `book/17-disaster-recovery.md` with Template v2 sections and 🟡 labels
- [x] Cover backup types, logical vs physical backups, WAL archiving and PITR, RPO/RTO, DR tiers, restore validation, failover and rejoin, backup security/retention (3-2-1, encryption, object lock), incident response, business continuity, the X1 game day, and blameless postmortems
- [x] Add the DR drill build checklist for Project 4/P4 and the X1 game-day spec
- [x] Export `book/revision/17-disaster-recovery.tsv` and link the chapter from `book/README.md`
- [x] Label every unrun backup/restore/container/failover command `NOT YET RUN`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 9,462 words; 78 fences (even); 37/37 details; 0 broken links; 20-card TSV
- [x] Run the runnable RPO/RTO arithmetic probe and record the real output — RTO budget 28 min vs 30 min target (2 min headroom); 20 h base backup ≈ 8,000 MB WAL replay

### 23b — Chapter 18: advanced architecture
- [x] Write `book/18-advanced-architecture.md` with Template v2 sections
- [x] Cover the dependency rule, layered architecture, repository pattern, service layer and unit of work, dependency injection/composition root, domain entities/value objects/aggregates, domain events, modular monolith with enforced boundaries, architecture tests, ADRs, reusable patterns, microservices trade-offs, and a monolith-to-service extraction path
- [x] Add the layered-refactor build checklist for Project P4/P5 and an ADR example
- [x] Export `book/revision/18-advanced-architecture.tsv` and link the chapter from `book/README.md`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 9,087 words; 64 fences (even); 37/37 details; 0 broken links; 20-card TSV
- [x] Run the pure-Python domain/service and architecture-import probes and record the real output — Money value object, Task entity, fake repo/UoW: 2 commits, double-complete and empty-title rejected

### 23c — Chapter 19: system design and distributed systems
- [x] Write `book/19-system-design-distributed-systems.md` with Template v2 sections
- [x] Cover the seven-step design framework, back-of-the-envelope estimation and latency numbers, building blocks, load balancing, caching at scale (hot keys/stampedes/penetration), rate limiting at scale, backpressure and graceful degradation, CAP/PACELC, consistency models, ACID vs BASE, sagas and compensation, and the URL shortener, news feed, chat, checkout, and distributed-order-processing case studies
- [x] Add the design-doc template, interview prompts, and the P5 distributed-order-processing milestone
- [x] Export `book/revision/19-system-design-distributed-systems.tsv` and link the chapter from `book/README.md`
- [x] Structural checks: fences/details, local links, TSV columns/count, Mermaid keywords, no TODOs — 9,028 words; 42 fences (even); 37/37 details; 0 broken links; 20-card TSV
- [x] Run the estimation-math probe and record the real output — avg 347 RPS, peak 1,736 RPS (read 1,389 / write 347); 3.28×10^14 bytes ≈ 328 TB/year upper bound

### 23d — Tracker sync and verification
- [x] Update `book/README.md` status rows for `17`–`19`
- [x] Update `PROGRESS.md` tracker, decision log (D25), pending-verification queue (V17+), and session log
- [x] Update `PLAN.md` status and Next action
- [x] Re-run the Markdown structural validation across the three chapters and record counts in `PROGRESS.md`
- [ ] Clear V17–V19 when a running database, backup target, and multi-node environment are available, then promote the drafts to **Review**
- [ ] User sign-off for chapters `17`–`19`

## Phase 24 — Chapter 20, optional chapters, and appendices (2026-12-13)

Scope: finish the remaining book — the capstone chapter (`20`) plus its P4/P5 project specs, the nine optional specialization chapters, and Appendices A–I. Written as **Draft** to Template v2 (appendices use a lighter reference format). Anything that needs Docker, cloud, a broker, or a cluster is `NOT YET RUN` and queued.

### 24a — Chapter 20: capstone projects
- [x] Write `book/20-capstone-projects.md` (nav over the full course, project ladder, portfolio, retros, day-90 demo, rubric)
- [x] Write `book/projects/P4-scalable-saas.md` (multi-tenant SaaS spec)
- [x] Write `book/projects/P5-order-processing.md` (modular monolith + two services spec)
- [x] Export `book/revision/20-capstone-projects.tsv` (20 cards) and link from `book/README.md`
- [x] Structural checks + capstone-completeness probe

### 24b — Appendices A–I
- [x] Write `book/appendices/A-command-cheat-sheet.md`
- [x] Write `book/appendices/B-glossary-and-analogies.md`
- [x] Write `book/appendices/C-spaced-repetition.md`
- [x] Write `book/appendices/D-resources.md`
- [x] Write `book/appendices/E-learner-tracker-and-assessments.md`
- [x] Write `book/appendices/F-python-bridge.md`
- [x] Write `book/appendices/G-framework-literacy-django-flask-fastapi.md`
- [x] Write `book/appendices/H-career-and-job-readiness.md`
- [x] Write `book/appendices/I-shell-compatibility-card.md`
- [x] Link all appendices from `book/README.md`; structural checks

### 24c — Optional chapters
- [x] Write `book/optional/elasticsearch-search-engineering.md`
- [x] Write `book/optional/messaging-brokers-kafka-rabbitmq.md`
- [x] Write `book/optional/cloud-terraform-and-iac.md`
- [x] Write `book/optional/secrets-vault-and-kms.md`
- [x] Write `book/optional/kubernetes-concepts.md`
- [x] Write `book/optional/microservices-build.md`
- [x] Write `book/optional/llm-apis-and-pgvector.md`
- [x] Write `book/optional/dev-containers.md`
- [x] Write `book/optional/jinja2-server-rendered-frontend.md`
- [x] Export 20-card TSV decks for each optional chapter; link from `book/README.md`

### 24d — Tracker sync and verification
- [x] Update `book/README.md` status rows for `20`, optional, and appendices
- [x] Update `PROGRESS.md` (status, D26, V20+, chapter/optional/appendix rows, session log, Next action)
- [x] Update `PLAN.md` status and Next action
- [x] Re-run the Markdown structural validator across all new files; record counts in `PROGRESS.md`
- [x] Run a capstone-completeness / appendix-link probe and record the real output
- [ ] Clear V20+ and promote drafts to **Review** when Docker/cloud/broker/cluster are available
- [ ] User sign-off for chapter `20`, optional chapters, and appendices


## Phase 25 — End-to-end audit remediation (2026-12-18)

Baseline: audit of main at 40182d875c65ef722147fe4b3f9dbce8b9b18fe3. This phase follows PLAN.md §24. Work on audit/remediation-2026-12-18; do not write to main directly. Planning files are updated before chapter edits. Preserve prior verification history; this audit is a new review, not a retroactive invalidation of earlier work.

### 25a — Planning baseline
- [x] Record audit scope, findings, priorities, dependencies, acceptance criteria, and unrun checks in PLAN.md, PROGRESS.md, and TODO.md.
- [x] Create remediation branch from audited main commit.

### 25b — P0: security and data correctness
- [x] Chapter 08: atomic TOTP step consumption example; app regression tests still open.
- [x] Chapter 08: atomic recovery-code consumption example; concurrent regression tests still open.
- [x] Chapter 08: clarify SecretStr masking and add versioned AES-GCM encrypted TOTP column example; KMS/key-rotation integration remains open.
- [x] Chapter 08: use (issuer, subject), reject implicit email linking, and document explicit recent-reauthenticated account linking; re-auth endpoint/app wiring/tests remain open.
- [x] Chapter 08: separate OAuth router, move sync Session lifecycle into worker thread, and use cookie-bound OIDC state/nonce; app wiring/tests remain open.
- [x] Chapter 03: transaction-gated checkout claims `(customer_id, idempotency_key)` before inventory; failed reservation rolls back; payment stays pending/authorized until verified provider capture.
- [x] Add/run PostgreSQL 19 checkout tests: same-key replay/concurrency, body mismatch, insufficient stock rollback, last-unit contention, idempotent capture, and failed-payment stock release (7 passed).
- [x] Chapter 03/P2: add categories, product_categories, reviews, constraints, and P2 spec alignment.

### 25c — P1: sequence, consistency, production guidance
- [x] Reconcile Chapter 12/13/14 prerequisites with advertised Core route; Core and Professional extensions are explicitly separated.
- [x] Align Chapter 10a/P3 to Professional; project catalog includes P4/P5 and mini-project status reconciliation.
- [x] Align TaskStatus values and SQLAlchemy enum/check mapping across Chapters 03/05/06; app integration tests remain open.
- [x] Fix Chapter 00 next-step navigation to follow 00 → 01 → 02 → 02a → 03.
- [x] Synchronize P3–P5 and M2/M5/M6/M7 project catalog entries with book index.
- [x] Correct Chapter 01 CORS, DNSSEC/DoH/DoT, TLS, pinning, port, and idempotency wording.
- [x] Correct Chapter 18 Money/domain invariants versus SQL injection explanation.
- [x] Use Lua for atomic Redis INCR/EXPIRE; explain process-local fallback and per-route fail-open/fail-closed.
- [x] Clarify rollback is platform/operator action; smoke failure alone does not roll back.

### 25d — P2: learner experience and repository quality
- [ ] Split oversized chapters using the existing ~9k-word threshold, preserving stable IDs/anchors and navigation.
- [ ] Audit workload estimates, tier, prerequisites, outcomes, checkpoints, and next steps for every chapter.
- [x] Populate sqlalchemy-lab/README.md with setup/run/verify/teardown/troubleshooting.
- [x] Add .gitattributes with line-ending policy aligned to Chapter 02a.
- [ ] Confirm intended license with repository owner before adding a license file.
- [x] Add documentation validation script and CI workflow for local links/anchors, Markdown structure, and revision TSV IDs; workflow run and catalog/status consistency check remain open.
- [ ] Document branch-protection recommendation; settings change is not part of a file-only commit.

### 25e — Verification and delivery
- [ ] Run companion Task API FastAPI/OIDC/reauth integration tests; the repo-local PostgreSQL 19 suites pass (7 checkout, 5 MFA atomicity). No integrated app/test harness exists in this repository snapshot.
- [ ] Validate changed SQL on PostgreSQL 19 and examples against stated Python/dependency versions.
- [x] Run documentation-quality workflow: 64 Markdown files, revision TSV IDs unique; GitHub Actions passed. Continue to monitor YAML checks for the other workflows.
- [ ] Run local lint/type/test/Alembic checks and GitHub Actions; record actual evidence.
- [ ] Keep unavailable infrastructure checks marked NOT YET RUN.
- [x] Sync PLAN.md, PROGRESS.md, TODO.md, and book/README.md after each Phase 25 work batch.
- [x] Open draft PR #1 against main; do not merge automatically.


## Topic-based chapter migration workstream

### Architecture and pilot setup
- [x] Create branch `docs/topic-based-curriculum-structure` from `main`.
- [x] Define chapter/topic/concept/part vocabulary and directory conventions in `docs/CURRICULUM-ARCHITECTURE.md`.
- [x] Define flexible lesson composition; do not require every section in every topic.
- [x] Distinguish active recall from flashcards and define exercise hint-ladder/solution guidance.
- [x] Add Chapter 01 and Chapter 03 directory landing pages with provisional topic maps.
- [x] Update the reader-facing book index to expose the new topic directories and lesson navigation.

### Chapter 01 pilot
- [x] Inventory all headings, labs, exercises, recall questions, flashcards, and resources.
- [x] Finalize topic boundaries and prerequisite/reading order.
- [x] Migrate lessons and supporting files without losing content.
- [x] Verify the Task API design contract and update inbound links.

### Chapter 03 pilot
- [x] Inventory all headings, labs, exercises, recall questions, flashcards, and resources.
- [x] Finalize topic boundaries and prerequisite/reading order.
- [x] Migrate lessons and supporting files without losing content.
- [x] Verify e-commerce entities and project hand-off to P2; keep advanced PostgreSQL topics in Chapter 04.

### Chapter 05 and 06 — next migration batch
- [x] Inventory headings, labs, exercises, recall, flashcards, and resources.
- [x] Split Chapter 05 into seven lessons and Chapter 06 into five lessons.
- [x] Compare all 12 new lesson files against source ranges.
- [x] Update inbound links across chapters, projects, appendices, and root README.
- [x] Add chapter landing pages and update course navigation.
- [x] Run full documentation validation after the Chapter 05/06 batch; latest-head validation is tracked below.

### Repository-wide migration
- [ ] Complete pilot structural/link validation and learner review before applying the pattern to other chapters.
- [ ] Migrate remaining chapters in small batches.
- [ ] Update navigation, revision decks/TSVs, project references, and progress records.
- [ ] Run Markdown/link/anchor/code validation after each batch and full repository validation at the end.


### Chapter 07 and 08 — next migration batch
- [x] Inventory complete heading structure and determine concept-level boundaries.
- [x] Create chapter landing pages and split lessons without losing source content.
- [x] Compare all 13 new lesson files against their exact source ranges.
- [x] Update all inbound/outbound links and reader-facing navigation.
- [x] Remove legacy files only after source comparisons and link updates.
- [x] Run documentation-quality CI on the latest head; latest run passed after fixing the two `book/README.md` links.


### Chapter 09 and 10 — next migration batch
- [x] Inventory headings and finalize lesson boundaries.
- [x] Split async/concurrency and caching/jobs/messaging content into focused lessons.
- [x] Compare all 13 migrated lesson files against source ranges.
- [x] Update inbound/outbound links and chapter navigation.
- [x] Remove legacy files only after content comparison and link repair.
- [x] Run documentation-quality CI on the latest head; latest observed run passed.


### Chapter 11 and 12 — next migration batch
- [x] Inventory headings and finalize concept-level boundaries.
- [x] Split file/integration/search and testing/code-quality content into focused lessons.
- [x] Compare all 18 migrated lesson files against their exact source ranges.
- [x] Update inbound/outbound links and reader-facing navigation.
- [x] Remove legacy files only after content comparison and link repair.
- [x] Run documentation-quality CI on the latest head; latest observed run passed.


### Chapter 13 and 14 — completed migration batch
- [x] Inventory headings and finalize concept-level boundaries.
- [x] Split deployment/release and observability/incident-response content into 18 focused lessons.
- [x] Compare all 18 migrated lesson files against their exact source ranges.
- [x] Update inbound/outbound links and reader-facing navigation.
- [x] Remove legacy files only after source comparisons and link repair.
- [x] Run documentation-quality CI on final cleanup commit `4eb8ae6a0382e51a450e21b67acb6809f8054ce1`; the workflow passed.

## Learner-path review and migration batches

### Review fixes
- [x] Review the learner sequence and chapter hand-offs across all 85 migrated lesson files (Chapters 01, 03, 05–14), chapter landing pages, Chapter 04, the course index, and Core/Professional route definitions.
- [x] Correct the Chapter 06.1 false reference to Chapter 02 as the source of the Task API.
- [x] Update the course-index migration summary and links to include Chapters 13 and 14.
- [x] Align Chapters 12–14 introductory navigation with the Core route; call out Professional-only prerequisites separately.
- [x] Record findings, scope, and verification boundaries in `docs/PROGRESS.md`.

### Remaining migration batches
- [x] Batch A — Chapters 02 and 10a migrated into 10 and 8 focused lessons respectively; all 18 lesson sections were checked against their exact original source ranges, and landing-page/navigation review is complete.
- [x] Batch B — Chapters 15 and 16 migrated into six and ten focused lessons respectively; all 16 source sections were verified against their original blobs, and landing-page/navigation review is complete.
- [x] Batch C — Chapters 17 and 18 migrated into ten and twelve focused lessons respectively; all 22 source sections were verified and the learner-path review is complete.
- [x] Batch D — Chapters 19 and 20 migrated into twelve and eight focused lessons respectively; all 20 source sections were verified against their original blobs.
- [x] For each batch: inventory source headings and supporting artifacts; define concept boundaries; create the chapter landing page and focused lesson files; preserve all examples, exercises, hints, solutions, recall, flashcards, resources, and project links; compare source ranges; repair inbound/outbound links; update course navigation and progress records.
- [x] Trigger documentation and repository workflows after the migration batches.
- [x] Inspect all four latest-head CI workflows after the corrective technical-review commits and fix any failures. All four passed on `e9d7d20...` for push and pull_request. Keep runtime and infrastructure exercises marked `NOT YET RUN` unless actually executed.
- [x] Complete the final end-to-end learner-path pass across all 161 migrated lesson files, 20 chapter landing pages, Chapter 04, course routes, and project hand-offs.
- [x] Execute the PostgreSQL physical backup/WAL archiving, PITR, streaming replication, fencing/promotion/failover, and `pg_rewind` rejoin labs on disposable PostgreSQL 19 containers; evidence under `docs/evidence/chapter-16/` and `docs/evidence/chapter-17/`. A follow-up pass executed the logical `pg_dump`/`pg_restore` lab (17-T6) and a genuine divergent-history `pg_rewind` drill (17-T7), both PASS.
- [x] Execute Locust and k6 load labs against an isolated, seeded Task API; evidence under `docs/evidence/chapter-15/`. The k6 200 req/s SLO run failed on host/pool capacity and is recorded as failed, not relaxed.
- [x] Add executable P4/P5/P6/P7 implementation workspaces and test/operations harnesses.
- [ ] Obtain and verify P4/P5/P6/P7 milestone acceptance evidence; source code and harnesses alone do not satisfy acceptance.
- [ ] Complete independent technical sign-off only after runtime, capstone, and latest-head CI evidence is attached.
- [ ] Keep PR #2 draft and unmerged until all review findings and outstanding checks are closed.

## Technical review and lab execution — 2026-12-21

- [x] Review and correct high-risk technical examples in Chapters 15–18 and P4/P5 project specifications.
- [x] Record findings, scope, evidence boundaries, and outstanding acceptance gates in `docs/TECHNICAL-REVIEW.md`.
- [x] Execute the corrected Python domain-event dataclass example locally.
- [x] Execute physical backup/WAL archiving, PITR, replication, fencing/promotion/failover, and rewind/rejoin labs on disposable PostgreSQL 19.0 containers (`docs/evidence/chapter-16/`, `docs/evidence/chapter-17/`).
- [x] Execute Locust and k6 labs on an isolated seeded Task API (`docs/evidence/chapter-15/`); k6 200 req/s run failed on capacity and is recorded as failed.
- [x] Apply documentation corrections surfaced by execution (Ch.16 `application_name` propagation; Ch.17 rewind grants/`-R` conninfo; Ch.15 `owner_id` create contract).
- [x] Execute the PostgreSQL logical `pg_dump`/`pg_restore` lab (17-T6) and a genuine divergent-history `pg_rewind` reconciliation/rejoin drill (17-T7); evidence in `docs/evidence/chapter-17/logical-backup/` and `docs/evidence/chapter-17/rewind-divergence/`.
- [ ] Run off-site/encrypted/object-locked backup hardening; no object-storage target is available in this environment.
- [ ] Verify capstone acceptance evidence for P4/P5/P6/P7; implementations are present, but exact-head CI and measured runtime drills remain pending.
- [x] Recheck all required GitHub Actions on the evidence head `e9d7d20...` (documentation-quality, sqlalchemy-lab, security-atomicity, checkout-integrity passed for push and pull_request).
- [ ] Complete independent technical sign-off. Final technical sign-off remains **withheld** pending P4–P7 acceptance evidence.


## Final PR-head validation — 2026-12-21

- [x] Verify all four GitHub Actions workflows on final PR head `25b7f32580258dca001d4b6f1045bd278d5577b7` for both push and pull_request (8/8 successful runs; links in PR #2).
- [x] Record Chapter 17-T6 logical backup/restore PASS and 17-T7 genuine divergent-history pg_rewind/rejoin PASS with sanitized evidence under `docs/evidence/chapter-17/`.
- [ ] Complete P4/P5/P6/P7 milestone acceptance with exact-head CI and measured runtime evidence; project specifications and implementation code alone do not satisfy acceptance.
- [ ] Run or explicitly scope out off-site/encrypted/object-locked backup hardening.
- [ ] Obtain independent reviewer verification and final technical sign-off. Keep PR #2 draft and unmerged until then.


## P4–P7 implementation tranche — 2026-12-21

- [x] Add P4 tenant SaaS, RLS, Redis token bucket, bounded job worker, metering/audit, replica staleness fallback, PgBouncer, PostgreSQL standby/WAL archiving, RED/OTel instrumentation, blue-green slots and load/DR scripts.
- [x] Add P5 distributed order services, outboxes, concurrency-safe idempotency, saga steps, RabbitMQ publisher/consumer/DLQ/replay, broker crash/restart tests, per-consumer Prometheus metrics and trace propagation.
- [x] Add P6 URL shortener, SSRF/abuse controls, local Nginx edge cache/hot-key coalescing, durable Redis Stream analytics consumer, deduplication, pending recovery, safe trimming and regression tests.
- [x] Add P7 dashboards/alerts/tracing and backup/PITR/failover/rejoin/rotation/dependency/blue-green/alert-injection scripts.
- [ ] Inspect terminal results for exact-head P4/P5/P6/P7 and course CI runs; fix any failures without weakening acceptance criteria.
- [ ] Execute P4 measured M3–M6 runtime acceptance; include real replica pause/lag, PgBouncer, RED/trace/alert, load tuning, physical PITR, failover/rejoin and blue-green rollback.
- [ ] Execute P5 live broker-driven order saga, DLQ/replay, Jaeger trace, consumer-kill recovery and throughput acceptance.
- [ ] Execute P6 10K+ RPS acceptance on suitable independent load-generation infrastructure.
- [ ] Execute P7 full game-day, SLO/RTO/RPO, secret rotation, dependency outage, postmortem and actual cost review.
- [ ] Obtain independent reviewer verification; do not mark final technical sign-off or remove draft status before all acceptance evidence is verified.
