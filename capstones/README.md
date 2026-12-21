# Capstone implementation workspaces

The portfolio capstone specifications live in book/projects and remain the acceptance contracts. Executable implementations and test harnesses are kept here so the course source, project code, and measured evidence are reviewable in one repository.

| Project | Workspace | Current implementation |
|---|---|---|
| P4 — scalable multi-tenant SaaS | p4-saas | M1/M2 implementation slice; CI/runtime verification pending |
| P5 — distributed order processing | p5-orders | Not started |
| P6 — URL shortener at scale | p6-url-shortener | Not started |
| P7 — production hardening/game day | p7-operations | Not started |

A milestone is complete only when its unchanged specification acceptance criteria pass against the declared infrastructure and the exact output is retained under docs/evidence. A source tree or passing unit-only tests do not establish load, resilience, or production-operation acceptance.
