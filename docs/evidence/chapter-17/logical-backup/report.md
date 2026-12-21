# Test report — Logical backup and restore (`pg_dump` / `pg_restore`)

## Identity

| Field | Value |
|---|---|
| **Test ID** | `17-T6` — logical backup and restore |
| **Acceptance criterion** | Create a custom-format logical backup with `pg_dump` from a database containing representative application data, inspect the archive, restore it with `pg_restore` (error-on-failure) into a completely fresh database, and prove that schema, constraints, indexes, row counts, selected business invariants, sequence usability, and a representative read/write all match. |
| **Result** | **PASS** |
| **Test date** | 2026-12-21 (container timestamps UTC 2026-12-21 00:20–00:22) |
| **Commit under test** | `da0e38e5c55a4182e8c971570e356b143fe0123d` |
| **Working-tree provenance** | `git status --porcelain` empty at execution; branch `docs/topic-based-curriculum-structure`. This report and the evidence files were added by the subsequent commit on the same branch. |
| **PostgreSQL version** | PostgreSQL 19.0 (Debian 19.0-2.pgdg13+1), `postgres:19` image (`sha256:4ea94de574c1…`) |
| **Runtime** | Windows host, Docker Desktop 29.8.2, Git Bash / Docker CLI |

> **Sanitization:** passwords were passed only through container environment variables (`POSTGRES_PASSWORD`, `PGPASSWORD`) or local trust sockets and are redacted below. No secrets, connection strings with credentials, tokens, or production data are included.

## Environment and identities

- Isolated Docker network `lab19_accept_net` (`172.30.0.0/24`), no published host ports, disposable containers and volumes. No production database or credentials involved.
- **Source:** container `lab19_logical_src` (`172.30.0.2`), volume `lab19_logical_src_data`, database `shop`, system identifier `7721545540874211371`, size `8087 kB`.
- **Backup volume:** `lab19_logical_backups`, mounted at `/backups` on both source and restore containers.
- **Restore:** container `lab19_logical_restore` (`172.30.0.3`), fresh cluster on volume `lab19_logical_restore_data`, system identifier `7721545924293423147`, restored database `restore_verification` (plus a transient pristine `restore_digest` used only for the deterministic data digest), size `8167 kB`.
- Both clusters ran the same image and PostgreSQL major/minor version `19.0`; source and restore databases use `en_US.utf8` collation/ctype and `UTF8` encoding.

### Source schema and baseline

- Tables: `customers` (5), `products` (6), `orders` (8), `order_items` (13).
- View: `v_order_totals`.
- 33 constraints (primary keys, unique keys, foreign keys, check constraints, not-null constraints) and 9 indexes (including the 3 non-constraint indexes).
- 3 identity sequences: `customers_customer_id_seq`=5, `orders_order_id_seq`=8, `products_product_id_seq`=6.
- Installed extensions: `plpgsql` 1.0 only (built-in).
- Business invariants: 0 orders without items; 0 `orders.total_amount` mismatches; 0 non-positive product prices; 0 orphan order items; 0 invalid order statuses; paid revenue = `118.23` across 3 paid orders; 5 customers with orders.

## Commands and actual results

All commands below were run inside the disposable containers. Exact output is in
[commands-output.txt](commands-output.txt); the seed/verification SQL is in
[seed_shop.sql](seed_shop.sql), [verify_shop.sql](verify_shop.sql), and
[diff/digest helpers](digest.sql).

```bash
# 1. Seed source database `shop` on lab19_logical_src (sanitized)
docker exec lab19_logical_src psql -v ON_ERROR_STOP=1 -U postgres -d shop -f /tmp/seed_shop.sql
# rc=0 — 4 tables, 1 view, 3 indexes, 33 constraints, 5/6/8/13 rows

# 2. Record source identity/schema/data/invariants
docker exec lab19_logical_src psql -U postgres -d shop -f /tmp/verify_shop.sql
# rc=0 — see commands-output.txt (source section)

# 3. Custom-format logical backup (no owner/ACL metadata)
docker exec lab19_logical_src sh -c '
  start=$(date +%s%N)
  pg_dump --format=custom --no-owner --no-acl \
    --dbname="host=/var/run/postgresql user=postgres dbname=shop" \
    --file=/backups/logical-backup.dump
  rc=$?
  end=$(date +%s%N)
  echo "pg_dump_rc=$rc"; echo "duration_ms=$(( (end-start)/1000000 ))"
  ls -l /backups/logical-backup.dump'
# pg_dump (PostgreSQL) 19.0 (Debian 19.0-2.pgdg13+1)
# pg_dump_rc=0
# duration_ms=476
# -rw-r--r-- 1 root root 10681 Dec 21 00:21 /backups/logical-backup.dump

# 4. Inspect archive
docker exec lab19_logical_src pg_restore --list /backups/logical-backup.dump
# rc=0 — custom format, gzip compression, 31 TOC entries, dumped by 19.0

# 5. Fresh restore cluster/database and restore
docker run -d --name lab19_logical_restore --network lab19_accept_net \
  -e POSTGRES_PASSWORD=<redacted> -e POSTGRES_DB=postgres \
  -v lab19_logical_restore_data:/var/lib/postgresql \
  -v lab19_logical_backups:/backups postgres:19
docker exec lab19_logical_restore psql -U postgres -d postgres -c "CREATE DATABASE restore_verification;"
docker exec lab19_logical_restore sh -c '
  start=$(date +%s%N)
  pg_restore --exit-on-error --no-owner --no-acl \
    --dbname="host=/var/run/postgresql user=postgres dbname=restore_verification" \
    /backups/logical-backup.dump
  rc=$?
  end=$(date +%s%N)
  echo "pg_restore_rc=$rc"; echo "duration_ms=$(( (end-start)/1000000 ))"'
# pg_restore_rc=0
# duration_ms=611

# 6. Verify restored schema/data/invariants
docker exec lab19_logical_restore psql -U postgres -d restore_verification -f /tmp/verify_shop.sql
# rc=0 — schema, 33 constraints, 9 indexes, counts, invariants and aggregates match

# 7. Deterministic row-data digest against a pristine second restore of the same archive
#    (restore_verification was then intentionally mutated by the write test below)
# digests matched on all four tables (see commands-output.txt)

# 8. Sequence usability + representative write/read on the restored database
docker exec lab19_logical_restore psql -v ON_ERROR_STOP=1 -U postgres -d restore_verification -c "
  INSERT INTO customers (email, full_name) VALUES ('frank@example.com','Frank Foster') RETURNING customer_id;
  INSERT INTO orders (customer_id, status, total_amount)
    VALUES (currval('customers_customer_id_seq'), 'pending', 9.99) RETURNING order_id;
  INSERT INTO order_items (order_id, product_id, qty, unit_price)
    VALUES (currval('orders_order_id_seq'), 1, 1, 9.99);
  SELECT o.order_id, o.customer_id, o.status, v.item_lines, v.order_total
    FROM orders o JOIN v_order_totals v USING (order_id)
   WHERE o.order_id = currval('orders_order_id_seq');"
# customer_id=6, order_id=9; view returned item_lines=1, order_total=9.99; read succeeded
```

## Expected vs actual

| Check | Expected | Actual | Result |
|---|---|---|---|
| Archive format | PostgreSQL custom format, readable by 19.0 tools | custom, dump version 1.16-0, gzip, 31 TOC entries | PASS |
| `pg_dump` exit code | 0 | 0 | PASS |
| Restore exit code (`--exit-on-error`) | 0 | 0 | PASS |
| Tables / view | `customers`, `products`, `orders`, `order_items`, `v_order_totals` | identical set | PASS |
| Constraints | 33 present | 33 present; normalized set diff empty | PASS |
| Indexes | 9 present | 9 present; normalized set diff empty | PASS |
| Row counts | 5 / 6 / 8 / 13 | 5 / 6 / 8 / 13 | PASS |
| Row data digests | Equal per table | All 4 MD5 digests identical | PASS |
| Business invariants | All `0`; paid revenue `118.23`; 5 customers with orders | All `0`; paid revenue `118.23`; 5 | PASS |
| Sequence state | 5 / 8 / 6 | 5 / 8 / 6 | PASS |
| Sequence usability | New identities continue above prior max | `customer_id=6`, `order_id=9` | PASS |
| Representative write/read | Insert succeeds and query returns new row | Inserted and read back `order_total=9.99` | PASS |

Note: the `pg_constraint` listing ordered by `conrelid::regclass` uses OID order,
so raw listing order differed between the two clusters; the sorted constraint
and index sets are identical (34 lines including the header; diff empty).

## Timing and artifact sizes

- Backup duration: **476 ms**
- Backup artifact: **`/backups/logical-backup.dump`, 10,681 bytes** (custom format, gzip-compressed, 31 TOC entries)
- Restore duration into `restore_verification`: **611 ms**
- Second pristine restore into `restore_digest` (digest comparison): `rc=0`
- Database sizes: source `shop` 8087 kB; restored `restore_digest` 8167 kB (fresh-cluster catalog/alignment overhead; logical content identical)

## Limitations and scope

- `--no-owner --no-acl` intentionally omits object ownership and ACL/GRANT metadata; restored objects are owned by the restoring superuser (`postgres`). Role definitions, role attributes, passwords, and membership are **not** part of a logical dump.
- `pg_dump` does not dump cluster-level state (roles, tablespaces, per-database configuration such as `ALTER DATABASE … SET`) or physical WAL history. It is not a substitute for PITR; the physical/PITR evidence is in the sibling Chapter 17 report.
- Extensions: only built-in `plpgsql` was installed, so no third-party extension objects were exercised. A dump containing extensions would require those extensions to be installed in the target cluster (and may need superuser privileges).
- No large objects, custom collations, or non-default tablespaces were present in this dataset.
- Both clusters used the same image and locale (`en_US.utf8`, `UTF8`), so collation/encoding compatibility was not challenged by a cross-platform restore.
- `--clean` was never run against the source database; restore targeted a brand-new database in a brand-new disposable cluster.
- This proves logical backup/restore and validated data equivalence for this representative dataset; it does not claim production RPO/RTO or performance benchmarks.
