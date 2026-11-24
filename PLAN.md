# PLAN.md — Beginner-Friendly Guided Course

| Field | Value |
|---|---|
| Status | Phase 2 in progress — `04-postgresql-engineering.md` in review; `00-setup.md` through `03-sql-and-database-design.md` still awaiting user review |
| Roadmap & reference | [Python-Backend-Engineering-90-Days.md](Python-Backend-Engineering-90-Days.md) |
| Live tracker | [PROGRESS.md](PROGRESS.md) |
| Book index | [book/README.md](book/README.md) |

## 1. Goal

Turn the roadmap into a guided course that teaches **why**, **what**, **where**, **how**, **when**, and **how to verify** — not just a list of topics.

A beginner on Windows should be able to start with no backend, SQL, Docker, or cloud experience and finish with deployed projects they can explain.

## 2. Audience

- Knows basic Python: variables, functions, loops, classes.
- Has used a computer but may not know the terminal.
- Has never installed PostgreSQL, Docker, or deployed an API.
- Wants to learn by building, not by reading definitions only.

## 3. Locked decisions

| Decision | Choice |
|---|---|
| Current file | Keep as roadmap/reference; do not delete content |
| New content | `book/` folder, one Markdown file per part |
| Master index | `book/README.md` |
| Planning | `PLAN.md` and `PROGRESS.md` at repo root |
| OS | Windows-first; macOS/Linux notes where commands differ |
| Database path | Sync SQLAlchemy first; async upgrade in Part 9 |
| Exercises | Full solutions in collapsible `details` blocks |
| Resources | Official docs, MDN, freeCodeCamp, Real Python; no paywalled Medium |
| Deployment | Free/local options first; optional paid services clearly marked |

## 4. Writing principles

1. **Why before what.** Start with the problem the concept solves.
2. **Define every new term at first use.** Plain English, then a concrete example.
3. **Say where to do it.** Terminal, file, browser, `psql`, or Docker.
4. **One step per action.** Do not hide five commands in one block.
5. **Show expected output.** The reader must know whether it worked.
6. **Explain the code.** Line by line or block by block.
7. **Explain when and when not to use it.** Trade-offs, not dogma.
8. **Show common errors.** Exact message, cause, fix.
9. **Practice with solutions.** At least five exercises per chapter.
10. **Recall and repeat.** Active recall plus spaced repetition.
11. **Keep the quick reference.** Old tables stay as review material.
12. **Test on Windows.** Do not publish untested commands.

## 5. Chapter template

Every chapter follows this order:

1. **You are here** — assumptions and what came before
2. **What you will build** — concrete outcome
3. **Why it matters** — the problem
4. **New terms** — table of plain-English definitions
5. **Before you start** — installs, files, versions
6. **Step-by-step build** — numbered actions
7. **What just happened** — code/command explanation
8. **Expected output** — success signal
9. **Checkpoint** — verify before moving on
10. **When to use / when not to** — decision guide
11. **Common errors** — symptom, cause, fix
12. **Practice** — exercises with full solutions
13. **Active recall** — 5–8 closed-book questions
14. **Spaced repetition** — day 1/3/7/14/30 plan
15. **Quick reference** — tables/checklists for review

## 6. Book structure

```text
book/
├── README.md
├── 00-setup.md
├── 01-web-fundamentals.md
├── 02-git-and-first-deployment.md
├── 03-sql-and-database-design.md
├── 04-postgresql-engineering.md
├── 05-python-sqlalchemy-alembic.md
├── 06-fastapi-fundamentals.md
├── 07-professional-fastapi.md
├── 08-auth-authorization-security.md
├── 09-async-python-concurrency.md
├── 10-caching-jobs-messaging.md
├── 11-files-email-integrations-search.md
├── 12-testing-code-quality.md
├── 13-deployment-devops.md
├── 14-observability.md
├── 15-performance-load-testing.md
├── 16-database-scaling-ha.md
├── 17-disaster-recovery.md
├── 18-advanced-architecture.md
├── 19-system-design-distributed-systems.md
├── 20-capstone-projects.md
└── appendices/
    ├── A-command-cheat-sheet.md
    ├── B-glossary.md
    ├── C-spaced-repetition.md
    ├── D-resources.md
    └── E-tracker.md
```

Each file is created when its phase begins. `book/README.md` and `PROGRESS.md` list everything planned.

## 7. Setup chapter scope

`book/00-setup.md` covers, on Windows:

- What a terminal is; opening PowerShell; `pwd`, `ls`, `cd`, `mkdir`, `Ctrl+C`
- Install Python 3.12+, verify `py --version` and `python --version`
- Install `uv`, verify `uv --version`
- Install Git, configure `user.name` and `user.email`, verify
- Create a GitHub account; authenticate with PAT or SSH
- Install VS Code and required extensions
- Install Docker Desktop + WSL2; verify with `docker run hello-world`
- PostgreSQL via Docker Compose; connect with `psql`; run `SELECT version();`
- Native PostgreSQL alternative
- `curl` verification
- Project folder layout and “run from project root” rule
- Windows issues: PATH, execution policy, `python` vs `py`, port conflicts
- A final setup checklist with expected outputs

## 8. Sync-first database track

- **Part 5:** `create_engine`, `Session`, `sessionmaker`, `select`, `selectinload`
- **Part 6:** `def` endpoints with sync sessions; explain FastAPI’s threadpool
- **Part 9:** convert the Task API to `async def`, `AsyncSession`, `asyncpg`, and explain the event loop, `await`, and blocking pitfalls
- `book/README.md` explains this track so it does not conflict with the roadmap’s async-first wording

## 9. Phase plan

### Phase 1 — Foundations

Chapters: `00-setup`, `01-web-fundamentals`, `02-git-and-first-deployment`, `03-sql-and-database-design`

Outcome: tools installed, web fundamentals understood, Hello API deployed, real SQL queries run against PostgreSQL.

### Phase 2 — Core backend

Chapters: `04-postgresql-engineering`, `05-python-sqlalchemy-alembic`, `06-fastapi-fundamentals`

Outcome: Task API with a real schema, migrations, CRUD endpoints, validation, and tests.

### Phase 3 — Professional backend

Chapters: `07-professional-fastapi`, `08-auth-authorization-security`, `09-async-python-concurrency`

Outcome: secure, structured API with auth, authorization, and a completed async upgrade.

### Phase 4 — Production skills

Chapters: `10-caching-jobs-messaging`, `11-files-email-integrations-search`, `12-testing-code-quality`, `13-deployment-devops`, `14-observability`

Outcome: production-style API with caching, background jobs, files, email, tests, CI/CD, and observability.

### Phase 5 — Scale and capstones

Chapters: `15-performance-load-testing`, `16-database-scaling-ha`, `17-disaster-recovery`, `18-advanced-architecture`, `19-system-design-distributed-systems`, `20-capstone-projects`, plus appendices.

Outcome: load-tested, scalable, recoverable system designs and completed portfolio projects.

## 10. Definition of done per chapter

- A beginner on a clean Windows machine can follow it end to end.
- Every new term is defined before it is used.
- Every command says where to run it and what output to expect.
- Every code block has a file path and an explanation.
- At least three realistic common errors with fixes.
- At least five exercises with full solutions.
- Recall questions and a spaced-repetition plan.
- Quick-reference section at the end.
- Commands tested on Windows; versions recorded.
- Markdown validation passes: balanced `details`, even fences, valid anchors, no TODOs.

## 11. Verification and testing

- Test environment: Windows, PowerShell, Python 3.13.7, uv 0.12.7, Git 2.50.1, Docker 29.8.2, psql 18.1.
- The curriculum targets Python 3.12+ and PostgreSQL 16+, but examples are verified on newer versions.
- Do not publish invented terminal output. Run the command and paste the real output, redacting personal paths and usernames.
- For cloud UIs, describe exact clicks and expected screen text, with a note that provider UIs can change.
- After each chapter, run the Markdown validation script and record the result in `PROGRESS.md`.

## 12. Installation conventions (Windows-first)

- Prefer `winget` where a reliable package exists.
- If `winget` is unavailable, link to the official installer.
- After installing a CLI tool, close and reopen the terminal before verifying.
- Verify with `--version` and show the expected shape of the output.
- If a command is not found, check PATH before reinstalling.
- For Python virtual environments, show PowerShell, CMD, and Git Bash activation.
- For PostgreSQL, use Docker Compose as the primary path and native installation as an alternative.
- For Docker, require WSL2 and verify with `docker run hello-world`.

## 13. Command and code conventions

- `RUN IN: PowerShell` — terminal command on Windows.
- `RUN IN: psql` — command inside the PostgreSQL shell.
- `FILE:` — create or edit this file.
- `BROWSER:` — open this URL.
- `DOCKER:` — Docker or Docker Compose command.
- `EXPECTED:` — sample successful output.
- `CHECKPOINT:` — stop and verify before continuing.
- Do not prefix commands with `$`; it confuses beginners who copy-paste.
- Replace placeholders such as `<your-name>` and `<project-folder>`.
- Run commands from the project root unless the step says otherwise.
- Use relative paths in examples and state the current directory.
- Break long commands into multiple lines with clear explanations.

## 14. External resources

- Official documentation first.
- MDN for web fundamentals.
- freeCodeCamp and Real Python for tutorials.
- roadmap.sh for orientation.
- No paywalled Medium links as required reading.
- Put “Read more” links at the end of a section, not in the middle of a step.

## 15. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Scope is book-sized | Phase the work; update `PROGRESS.md` every session |
| Roadmap and book drift | `book/README.md` explains the sync-first track and links back |
| Cloud UI changes | Use text steps, expected screen text, and note that UIs change |
| Free tiers change | Mark free options as “check current limits” |
| Windows differences | Test on Windows; add macOS/Linux notes |
| Async complexity | Teach sync first; upgrade in Part 9 |
| Broken Markdown | Validate anchors, fences, and `details` after every chapter |

## 16. Progress tracking

- `PROGRESS.md` is the live source of truth.
- Statuses: **Planned → Draft → Testing → Review → Done**.
- Update the status table, per-chapter checklist, and verification log after each work session.
- Do not mark a chapter **Done** until it passes the definition of done.

## 17. Next action

Phase 0 is complete. `book/00-setup.md`, `book/01-web-fundamentals.md`, `book/02-git-and-first-deployment.md`, and `book/03-sql-and-database-design.md` are written and in review.

Next: review all four chapters, run the Docker/PostgreSQL, `curl`, GitHub, Render, and SQL labs, mark them **Done**, then write `04-postgresql-engineering.md`.
