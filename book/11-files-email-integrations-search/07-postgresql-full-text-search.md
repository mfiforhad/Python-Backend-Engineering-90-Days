# 11.7 — PostgreSQL Full-text Search

Build and maintain PostgreSQL full-text search, handle typo/prefix matching, and decide when Elasticsearch is justified.

## Part G — PostgreSQL full-text search

### G.1 Start with the database you have

A `LIKE '%term%'` query cannot use a normal B-tree index; it scans every row. PostgreSQL has a real full-text engine built in:

- `to_tsvector` normalizes text into lexemes (stemmed words with positions);
- `to_tsquery` / `websearch_to_tsquery` turns a user query into a search expression;
- a GIN index makes `@@` fast;
- `ts_rank_cd` scores relevance;
- `pg_trgm` adds fuzzy matching for typos.

For tens of thousands of tasks or products this is enough. Elasticsearch earns its place when you need faceting, multilingual analyzers, custom ranking, or hundreds of millions of documents.

### G.2 The generated column

Add a stored generated column and a GIN index. Weight the title above the description so a title match outranks a body mention:

```sql
-- RUN IN: psql (PostgreSQL 19)
ALTER TABLE tasks
  ADD COLUMN IF NOT EXISTS search_vector tsvector
  GENERATED ALWAYS AS (
    setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
    setweight(to_tsvector('english', coalesce(description, '')), 'B')
  ) STORED;

CREATE INDEX IF NOT EXISTS ix_tasks_search_vector
  ON tasks USING GIN (search_vector);

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS ix_tasks_title_trgm
  ON tasks USING GIN (title gin_trgm_ops);
```

A generated column cannot drift from its source rows, so you never need a trigger to keep it fresh. `to_tsvector('english', ...)` with a constant configuration is immutable, which is what PostgreSQL requires for generated columns. On a managed database, `CREATE EXTENSION pg_trgm` may need an administrator; run it once in a migration with a role that is allowed to install extensions.

Declare the same expression on the model so `alembic check` does not propose dropping the column:

```python
from sqlalchemy import Computed
from sqlalchemy.dialects.postgresql import TSVECTOR

# inside class Task
search_vector: Mapped[str | None] = mapped_column(
    TSVECTOR,
    Computed(
        "setweight(to_tsvector('english', coalesce(title, '')), 'A') || "
        "setweight(to_tsvector('english', coalesce(description, '')), 'B')",
        persisted=True,
    ),
)
```

### G.3 The query

`app/services/search.py`:

```python
from sqlalchemy import Select, func, select

from app.models import Task


def build_search(
    q: str, *, owner_id=None, limit: int = 20
) -> Select:
    tsquery = func.websearch_to_tsquery("english", q)
    rank = func.ts_rank_cd(Task.search_vector, tsquery).label("rank")
    snippet = func.ts_headline(
        "english",
        func.coalesce(Task.description, Task.title),
        tsquery,
        "StartSel=<mark>, StopSel=</mark>, MaxFragments=2",
    ).label("snippet")

    stmt = (
        select(Task, rank, snippet)
        .where(Task.deleted_at.is_(None), Task.search_vector.op("@@")(tsquery))
        .order_by(rank.desc(), Task.created_at.desc())
        .limit(limit)
    )
    if owner_id is not None:
        stmt = stmt.where(Task.owner_id == owner_id)
    return stmt
```

`websearch_to_tsquery` understands `"quoted phrases"`, `OR`, and `-exclusions` without throwing syntax errors on arbitrary user input. Prefer it to `to_tsquery`, which raises on a stray `&`.

### G.4 Typos and prefixes

Full-text search is exact about lexemes: `pyhton` does not match `python`. Add a trigram fallback for short or misspelled queries:

```python
def fuzzy_fallback(q: str, limit: int = 20) -> Select:
    return (
        select(Task)
        .where(Task.deleted_at.is_(None), Task.title.op("%")(q))
        .order_by(func.similarity(Task.title, q).desc())
        .limit(limit)
    )
```

`%` uses the `pg_trgm` similarity threshold (`pg_trgm.similarity_threshold`, default `0.3`). Tune it per column and query length. For example, the typo `deplyo` scores `0.22` against `Deploy the API`, so it only matches after you lower the threshold:

```sql
-- RUN IN: psql (PostgreSQL 19)
SET pg_trgm.similarity_threshold = 0.2;
SELECT title FROM tasks WHERE title % 'deplyo';   -- Deploy the API
```

Trigram indexes also accelerate case-insensitive `ILIKE '%term%'`, which is useful for admin search. Set the threshold deliberately and test it against real misspellings; a threshold that is too low returns unrelated rows and makes the fallback worse than no fallback.

Use the full-text path first, then the trigram path only when it returns nothing. Running both and merging results costs more and complicates ranking.

### G.5 Read the plan

```sql
-- RUN IN: psql (PostgreSQL 19)
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title
FROM tasks
WHERE search_vector @@ websearch_to_tsquery('english', 'deploy rollback')
ORDER BY ts_rank_cd(search_vector, websearch_to_tsquery('english', 'deploy rollback')) DESC
LIMIT 20;
```

Expected shape on a table with a useful number of rows:

```text
Limit
  ->  Sort
        Sort Key: (ts_rank_cd(search_vector, ...)) DESC
        ->  Bitmap Heap Scan on tasks
              Recheck Cond: (search_vector @@ ...)
              ->  Bitmap Index Scan on ix_tasks_search_vector
```

If you see `Seq Scan`, the table may simply be tiny (the planner is right) or the index is missing, invalid, or unused because the query casts the column. `REINDEX INDEX CONCURRENTLY` fixes a bloated or corrupted index.

### G.6 Maintaining the index

- The GIN index updates automatically on insert/update/delete.
- `REINDEX INDEX CONCURRENTLY` rebuilds without blocking writes (PostgreSQL 12+).
- A language or weighting change requires altering the generated column, then rebuilding the index.
- `VACUUM` and autovacuum still matter; GIN indexes benefit from `gin_pending_list_limit` tuning under heavy write load.

### G.7 When to add Elasticsearch

| Signal | PostgreSQL FTS | Elasticsearch |
|---|---|---|
| Data size | up to millions of rows | hundreds of millions+ |
| Facets/aggregations | awkward | native |
| Multilingual analyzers | limited configs | rich |
| Custom relevance | limited | scripted scoring |
| Typo tolerance | `pg_trgm` fallback | fuzzy queries |
| Team and ops cost | already running PG | a second distributed system |

If you adopt it, keep PostgreSQL as the source of truth and feed changes through the outbox. Make indexing idempotent (document id = row id, version = `updated_at`), track a checkpoint, and run a periodic reconciliation job. Search being briefly stale is acceptable; search **lying** after a successful write is a bug.

### G.8 Checkpoint

- [ ] Search uses a GIN index, confirmed by `EXPLAIN`.
- [ ] The title is weighted above the description.
- [ ] `websearch_to_tsquery` handles arbitrary input without a `500`.
- [ ] A trigram fallback handles typos.
- [ ] Snippets are escaped by the client, not trusted as HTML.
- [ ] A language/weight change has a reindex plan.

---
