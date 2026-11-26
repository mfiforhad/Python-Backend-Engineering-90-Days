# TODO — Audit remediation for chapters 00–03 + 02a

Source of truth: `PLAN.md` (structure/template), `PROMPT.md` (topic inclusion), `PROGRESS.md` (status).
Scope: hard Template v2/DoD failures plus consistency polish.
Status rule: chapters move to **Review** after fixes; **Done** only after user verification.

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
