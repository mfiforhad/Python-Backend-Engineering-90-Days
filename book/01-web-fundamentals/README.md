# 01 — Web Fundamentals

**Status:** Topic-based migration complete; automated documentation validation passed; learner review remains pending.

## Purpose

Understand how browsers and backend services communicate, diagnose request-path failures, and design clear HTTP APIs before implementing them in FastAPI.

## Learning path

Read the lessons in order. The original chapter has been divided by learning objective; its explanations, command variants, experiments, expected outputs, exercises, answer reveals, recall questions, flashcards, and resources have been retained.

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Web and network foundations](01-web-and-network-foundations.md) | Chapter orientation, vocabulary, URL lifecycle, DNS, IP/ports, NAT, TCP/UDP, TLS, HTTP message structure, caching, HTTP versions, browser behavior |
| 2 | [HTTP in practice](02-http-in-practice.md) | Local lab, curl experiments, headers, JSON, query parameters, methods, status codes, redirects, timing, cookies, CORS, proxies, CDNs, rate limits, errors, real-time choices, exercises |
| 3 | [REST API design](03-rest-api-design.md) | Resource modeling, Task API v1 contract, versioning, content negotiation, pagination/filtering/sorting/search, REST vs GraphQL vs gRPC |
| 4 | [Practice and reference](04-practice-and-reference.md) | Usage guidance, common errors, 12 practice exercises, active recall, spaced repetition, flashcards, quick reference, further resources |

## Key deliverable

Complete the **Task API v1 design contract** in lesson 3. It is a first-class design artifact, not just a note-taking exercise.

## Migration notes

- The previous monolithic chapter has been split into the four lesson files above.
- Links to shared book resources and neighboring chapters have been adjusted for the new directory depth.
- Keep one canonical explanation for each concept; later chapters should link here rather than duplicate HTTP fundamentals.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring and file-structure rules.
