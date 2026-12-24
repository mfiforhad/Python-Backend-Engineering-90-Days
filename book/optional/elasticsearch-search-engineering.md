# Optional — Elasticsearch and Search Engineering

> **You are here:** Optional → [Book index](../README.md) → **Optional · Elasticsearch and Search Engineering**
>
> **Companion chapter:** [11 — Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) (section 11.8)
>
> **Tier:** 🔵 Optional · **Time:** 6–10 hours · **Prerequisite chapters:** `03`, `04`, `10`, `11`

## What you will build

A product search service backed by Elasticsearch: index a catalog, run full-text queries with relevance ranking, add filters and facets, and keep the index in sync with PostgreSQL through an outbox. You will compare it honestly with PostgreSQL full-text search and know when the extra system is justified.

By the end you will be able to:

- Explain the inverted index and why it is fast.
- Decide between Postgres FTS and a dedicated search engine.
- Define a mapping and choose analyzers.
- Write bool queries with filters, ranges, and aggregations.
- Keep the index consistent with the database.
- Operate shards, replicas, and snapshots.

## Why it matters

Users judge a product by its search box. `ILIKE '%term%'` cannot rank, tolerate typos, or facet at scale. PostgreSQL full-text search is a strong start; Elasticsearch adds relevance, faceting, and horizontal scale — at the cost of a second distributed system with its own failures. This chapter teaches you to decide, not to cargo-cult.

> 🌍 **Real-world analogy:** a library's card catalog built by hand (an inverted index) is faster to search than walking every shelf, but it must be kept in sync when books change.

## New terms

| Term | Meaning |
|---|---|
| **Inverted index** | Maps each term to the documents containing it |
| **Mapping** | The schema: field types and how they are indexed |
| **Analyzer** | Tokenizer + filters (lowercase, stemming, stop words) |
| **Refresh** | Makes recent writes visible to search (near-real-time) |
| **BM25** | Default relevance scoring algorithm |
| **`match` query** | Analyzed full-text query |
| **`term` query** | Exact, non-analyzed match (keyword fields) |
| **`bool` query** | Combine `must`/`should`/`filter`/`must_not` |
| **Aggregation** | Facet counts and metrics over results |
| **Shard / replica** | Index partitions / copies for scale and availability |
| **Outbox sync** | Publish changes reliably to the index |

## Before you start

```bash
# RUN IN: Docker
docker run -d --name es -p 9200:9200 \
  -e discovery.type=single-node \
  -e xpack.security.enabled=false \
  docker.elastic.co/elasticsearch/elasticsearch:8.15.0
curl http://localhost:9200
```

```bash
# RUN IN: Any shell
uv add elasticsearch
```

> ⚠️ If Docker is not running, every index/query step is `NOT YET RUN`. Do not claim search works until you have indexed and queried real documents.

## Part A — 🔵 Why a search engine

### A.1 Postgres FTS vs Elasticsearch

| Need | Postgres FTS | Elasticsearch |
|---|---|---|
| Exact word/phrase search | ✅ | ✅ |
| Relevance ranking | Basic `ts_rank` | BM25, tuned |
| Facets/aggregations | Manual, slow at scale | Native |
| Typo tolerance | `pg_trgm` fuzzy | Fuzzy + suggesters |
| Horizontal scale | Vertical, replicas | Shards across nodes |
| Operational cost | Low (already have it) | High (new cluster) |
| Sync complexity | None | Must keep in sync |

**Rule:** start with Postgres FTS + `pg_trgm`. Move to Elasticsearch when you need relevance tuning, rich facets, or search traffic that the database cannot absorb.

### A.2 Checkpoint

- [ ] You can name a concrete signal that it is time to add Elasticsearch.

## Part B — 🔵 Mapping and indexing

### B.1 Create the index

```json
PUT /products
{
  "mappings": {
    "properties": {
      "name":        { "type": "text", "analyzer": "english" },
      "description": { "type": "text", "analyzer": "english" },
      "brand":       { "type": "keyword" },
      "category":    { "type": "keyword" },
      "price_cents": { "type": "integer" },
      "in_stock":    { "type": "boolean" },
      "created_at":  { "type": "date" }
    }
  }
}
```

- `text` is analyzed for full-text; `keyword` is exact (filters, aggregations, sorting).
- A field can be both (`text` with a `.keyword` subfield) when you need search and exact match.

### B.2 Index documents

```json
POST /products/_doc/1
{ "name": "Wireless Mouse", "description": "Ergonomic wireless mouse",
  "brand": "Acme", "category": "peripherals", "price_cents": 2999,
  "in_stock": true, "created_at": "2026-01-01T00:00:00Z" }
```

In code:

```python
await es.index(index="products", id=str(p.id), document=doc)
await es.indices.refresh(index="products")  # tests only; expensive in production
```

### B.3 Checkpoint

- [ ] A document is indexed and visible after refresh.
- [ ] You can explain why `keyword` vs `text` matters.

## Part C — 🔵 Querying and relevance

### C.1 Full-text plus filters

```json
GET /products/_search
{
  "query": {
    "bool": {
      "must":   [ { "multi_match": { "query": "wireless mouse",
                    "fields": ["name^2", "description"] } } ],
      "filter": [
        { "term":  { "category": "peripherals" } },
        { "range": { "price_cents": { "lte": 5000 } } },
        { "term":  { "in_stock": true } }
      ]
    }
  },
  "sort": [ "_score", { "created_at": "desc" } ]
}
```

- Put non-scoring constraints in `filter` (cacheable, faster).
- Use `must` only for what should affect relevance.
- `name^2` boosts the title.

### C.2 Facets

```json
GET /products/_search
{
  "size": 0,
  "aggs": {
    "by_category": { "terms": { "field": "category" } },
    "price_stats": { "stats": { "field": "price_cents" } }
  }
}
```

### C.3 Checkpoint

- [ ] A query returns ranked results and category facet counts.
- [ ] Moving a constraint from `must` to `filter` does not change results, only performance.

## Part D — 🔵 Keeping the index in sync

The index is a **derived read model**. Never write to Elasticsearch as the source of truth.

```mermaid
flowchart LR
    A[API write] --> DB[(Postgres + outbox)]
    DB --> R[Relay]
    R --> Q[(Queue)]
    Q --> W[Indexer]
    W --> ES[(Elasticsearch)]
```

*Figure D.1 — the outbox relay feeds an indexer; the database remains authoritative.*

- Write the change and an outbox row in one transaction.
- The indexer is idempotent (upsert by id) and handles deletes.
- Backfills replay from the database; the index can always be rebuilt.

### D.1 Checkpoint

- [ ] Deleting a database row eventually removes the document.
- [ ] Rebuilding the index from a backfill produces the same results.

## When to use / when not to

**Use Elasticsearch when:** relevance tuning, rich facets, fuzzy/suggest, large search traffic, multi-field ranking.

**Avoid it when:** Postgres FTS already meets the requirement, you cannot operate a second cluster, or the data is small.

## Production considerations

- Plan shards up front; over-sharding is a common mistake.
- Use replicas for availability and read throughput.
- Snapshots to object storage; test restores.
- Set refresh intervals deliberately; frequent refresh costs throughput.
- Use index aliases for zero-downtime reindexing (write to a new index, swap the alias).
- Monitor cluster health, JVM heap, and slow queries.

## Security notes

- Enable authentication and TLS in production; the dev config above is insecure.
- Restrict network access; never expose 9200 publicly.
- Do not index secrets or full PII you do not need.
- Scope API keys per index; least privilege.

## Common errors

**1. Searching a `text` field as `term`** — analyzed text does not match exactly. Use a `keyword` field or a `match` query.
**2. "New document not found"** — refresh has not happened. Refresh in tests; rely on the refresh interval in production.
**3. Relevance is bad** — wrong analyzer or missing boosts. Inspect `_analyze` and boost important fields.
**4. Index drifts from the database** — dual writes without an outbox. Use the outbox + idempotent indexer.
**5. Cluster yellow/red** — unassigned replicas or shards. Check disk, node count, and allocation.

## Practice

### Exercise 1 — Create a mapping (20 min)
**Problem:** Create a `products` index where `name` is searchable text and `brand` is exact. Acceptance: `_mapping` shows `text` and `keyword`.
<details><summary>Hint 1</summary> Use `text` and `keyword` types.</details>
<details><summary>Hint 2</summary> Optionally add a `.keyword` subfield to `name`.</details>
<details><summary>Full solution</summary> Use the mapping in B.1; GET `_mapping` and confirm types. Expected: `name: text`, `brand: keyword`. Common wrong turn: making everything `text`, which breaks exact filters.
</details>

### Exercise 2 — Ranked query (30 min)
**Problem:** Search "wireless mouse" with a category filter, boosting `name`. Acceptance: results are ranked and filtered.
<details><summary>Hint 1</summary> `bool` with `must` multi_match and a `filter` term.</details>
<details><summary>Hint 2</summary> Boost with `name^2`.</details>
<details><summary>Full solution</summary> Use C.1. Expected: relevant hits first, only the category returned. Common wrong turn: putting the category in `must`, which distorts relevance.
</details>

### Exercise 3 — Facets (25 min)
**Problem:** Return category counts for a query. Acceptance: `by_category` buckets appear.
<details><summary>Hint 1</summary> Use a `terms` aggregation.</details>
<details><summary>Hint 2</summary> `size: 0` to skip hits.</details>
<details><summary>Full solution</summary> Use C.2. Expected: buckets with `key` and `doc_count`. Common wrong turn: aggregating a `text` field — it needs `keyword`.
</details>

### Exercise 4 — Outbox indexer (45 min)
**Problem:** Index a product change via an outbox row and an idempotent indexer. Acceptance: replaying the message upserts once.
<details><summary>Hint 1</summary> Write the outbox row in the same transaction as the change.</details>
<details><summary>Hint 2</summary> Upsert by `id`; handle deletes explicitly.</details>
<details><summary>Full solution</summary> Relay publishes `{id, action, doc}`; the indexer calls `index` (upsert) or `delete` by id; replay is safe because it is keyed by id. Expected: one document per id. Common wrong turn: auto-generated ids, which duplicate on replay.
</details>

### Exercise 5 — Rebuild with an alias (40 min)
**Problem:** Reindex into a new index and swap an alias with zero downtime. Acceptance: the alias points to the new index after the swap.
<details><summary>Hint 1</summary> Write to `products_v2`, then update the alias.</details>
<details><summary>Hint 2</summary> Use `_aliases` actions `remove` + `add` atomically.</details>
<details><summary>Full solution</summary> Reindex into `products_v2`, then `POST /_aliases` with remove `products_v1`/add `products_v2` for alias `products`. Expected: queries through the alias hit the new index. Common wrong turn: querying the concrete index name directly, which breaks on swap.
</details>

## Active recall

1. Why is an inverted index fast?
2. Postgres FTS vs Elasticsearch — when to switch?
3. What does an analyzer do?
4. `text` vs `keyword`?
5. What is near-real-time refresh?
6. What is BM25?
7. Why put constraints in `filter`?
8. What is an aggregation?
9. Why is Elasticsearch a derived read model?
10. How do you keep it in sync?
11. Why use aliases for reindexing?
12. What are shards and replicas?
13. What causes cluster yellow?
14. Why enable security in production?
15. How do you make the indexer idempotent?
16. How do you test refresh-dependent behavior?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Inverted index | Term → documents map |
| 2 | Mapping | Field types and indexing rules |
| 3 | Analyzer | Tokenizer plus filters |
| 4 | Refresh | Makes writes searchable |
| 5 | BM25 | Default relevance scoring |
| 6 | match query | Analyzed full-text search |
| 7 | term query | Exact non-analyzed match |
| 8 | bool query | must/should/filter/must_not |
| 9 | filter context | Cached, no scoring |
| 10 | Aggregation | Facets and metrics |
| 11 | Shard | Index partition |
| 12 | Replica | Copy for availability/reads |
| 13 | Alias | Stable name over indices |
| 14 | Reindex | Copy into a new index |
| 15 | Outbox sync | Reliable DB → index updates |
| 16 | Idempotent indexer | Upsert by id |
| 17 | text vs keyword | Analyzed vs exact |
| 18 | Snapshot | Backup of indices |
| 19 | Cluster yellow | Replicas unassigned |
| 20 | Postgres FTS first | Simplest tool first |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Create an index and query it. |
| 3 | Add filters and facets. |
| 7 | Build the outbox indexer. |
| 14 | Do a zero-downtime reindex with an alias. |
| 30 | Compare results and latency with Postgres FTS. |
| 60 | Review the switch decision with real numbers. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [Elasticsearch Guide](https://www.elastic.co/guide/index.html) | The engine | Medium |
| [Query DSL](https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl.html) | Queries | Medium |
| [Postgres FTS](https://www.postgresql.org/docs/current/textsearch.html) | The simpler option | Medium |

## Quick reference

| Need | Do |
|---|---|
| Searchable text | `text` + analyzer |
| Exact filter | `keyword` |
| Rank | `must` multi_match + boosts |
| Filter | `filter` term/range |
| Facets | `terms`/`stats` aggs |
| Sync | Outbox + indexer |
| Rebuild | New index + alias swap |
| Test refresh | Explicit `_refresh` |

## Next

Return to the [book index](../README.md), or continue to [Messaging brokers](messaging-brokers-kafka-rabbitmq.md).
