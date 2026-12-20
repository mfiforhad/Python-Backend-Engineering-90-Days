# 11 — Files, Email, Integrations, and Search

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Handle files and external systems safely, design resilient integrations, and add search capabilities appropriate to the data and workload.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Secure file uploads](01-secure-file-uploads.md) | Upload validation, metadata, magic bytes, download authorization |
| 2 | [Object storage and pre-signed URLs](02-object-storage-and-presigned-urls.md) | Local disk vs object storage, pre-signed transfers, private objects, MinIO |
| 3 | [Transactional email](03-transactional-email.md) | Background email, templates, SPF/DKIM/DMARC, bounces, Mailpit |
| 4 | [Resilient third-party APIs](04-resilient-third-party-apis.md) | Budgets, safe retries, circuit breakers, bulkheads, fallbacks |
| 5 | [Webhooks and delivery](05-webhooks-and-delivery.md) | Signing, leased delivery, retries, SSRF defenses, inbound verification |
| 6 | [Bulk import and export](06-bulk-import-and-export.md) | Validation, worker processing, idempotency, CSV injection |
| 7 | [PostgreSQL full-text search](07-postgresql-full-text-search.md) | Generated search columns, query ranking, trigram fallback, index maintenance |
| 8 | [Failure drills and practice](08-failure-drills-and-practice.md) | Failure scenarios, usage decisions, exercises, recall, flashcards, resources |

## Chapter boundary

Chapter 10 covers queues, workers, and messaging foundations. This chapter applies them to file processing, email, webhooks, bulk data, and search.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
