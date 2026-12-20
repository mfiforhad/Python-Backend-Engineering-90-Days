# 03.6 — E-commerce Database Project

Apply relational modeling and PostgreSQL to a realistic store domain with customers, catalog, inventory, orders, payments, and reviews.

## Part I — Design an e-commerce schema

The Task API taught you relationships, constraints, and queries. This part applies the same method to a domain with money, inventory, and audit pressure. You will design the schema that Project P2 uses. The full spec is [P2 — Secure E-commerce Backend](../projects/P2-secure-ecommerce.md).

### I.1 Requirements

A small store needs:

- Customers with one or more addresses.
- Categories that group products; a product may belong to more than one category.
- Products with a unique SKU and a price in integer cents.
- Inventory per product, never negative.
- Orders with one or more line items.
- A line item stores the price at purchase time, not today's price.
- Payments recorded separately from orders.
- Product reviews with a rating, moderation state, and one review per customer/product in this starter design.
- An order total that matches its line items.
- A history that can answer: what did this customer buy, what did we sell, and what is low on stock?

Write these requirements down before typing SQL. A schema is a set of invariants, not a pile of tables.

### I.2 ERD

```text
customers 1---* addresses
customers 1---* orders 1---* order_items *---1 products
orders    1---* payments
products  *---* categories (product_categories)
customers 1---* reviews *---1 products
products  1---1 inventory
```

`order_items` is the join table with payload: quantity and the unit price captured at purchase time. Do not read the current product price when displaying an old order.

### I.3 Create the database

RUN IN: PowerShell

```powershell
psql -h localhost -p 5433 -U app -d postgres -c "CREATE DATABASE shop;"
psql -h localhost -p 5433 -U app -d shop
```

| Shell | Command |
|---|---|
| PowerShell | `psql -h localhost -p 5433 -U app -d shop` |
| CMD | `psql -h localhost -p 5433 -U app -d shop` |
| Git Bash | `psql -h localhost -p 5433 -U app -d shop` |

`EXPECTED:` the `shop=#` prompt.

> **Starting over?** If `shop` already exists, connect to `app` and run `DROP DATABASE shop;`, then create it again. You cannot drop the database you are currently connected to. `DROP DATABASE` permanently deletes it; use it only for your learning database. Steps I.4–I.8 are one-time setup; re-running them without a reset fails on the existing objects.

### I.4 Types and enums

RUN IN: psql

```sql
CREATE TYPE order_status AS ENUM ('pending', 'paid', 'shipped', 'cancelled', 'refunded');
CREATE TYPE payment_status AS ENUM ('authorized', 'captured', 'failed', 'refunded');
```

Enums are good for small, stable state machines. If the business adds states often, use a lookup table instead.

### I.5 Customers and addresses

RUN IN: psql

```sql
CREATE TABLE customers (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email       text NOT NULL UNIQUE,
  full_name   text NOT NULL CHECK (length(trim(full_name)) > 0),
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE addresses (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id  uuid NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
  line1        text NOT NULL,
  line2        text,
  city         text NOT NULL,
  postal_code  text NOT NULL,
  country      char(2) NOT NULL,
  is_default   boolean NOT NULL DEFAULT false,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX one_default_address_per_customer
ON addresses (customer_id)
WHERE is_default;
```

The partial unique index enforces “at most one default address per customer” without a trigger. Email uniqueness is case-sensitive here; production often uses `citext` or a normalized lower-case column.

### I.6 Products and inventory

RUN IN: psql

```sql
CREATE TABLE products (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sku          text NOT NULL UNIQUE,
  name         text NOT NULL CHECK (length(trim(name)) > 0),
  price_cents  integer NOT NULL CHECK (price_cents > 0),
  currency     char(3) NOT NULL DEFAULT 'USD',
  active       boolean NOT NULL DEFAULT true,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE categories (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  slug        text NOT NULL UNIQUE,
  name        text NOT NULL CHECK (length(trim(name)) > 0)
);

CREATE TABLE product_categories (
  product_id  uuid NOT NULL REFERENCES products(id),
  category_id uuid NOT NULL REFERENCES categories(id),
  PRIMARY KEY (product_id, category_id)
);

CREATE TABLE reviews (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id  uuid NOT NULL REFERENCES customers(id),
  product_id   uuid NOT NULL REFERENCES products(id),
  rating       smallint NOT NULL CHECK (rating BETWEEN 1 AND 5),
  body         text NOT NULL CHECK (length(trim(body)) > 0),
  status       text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'published', 'rejected')),
  created_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (customer_id, product_id)
);

CREATE TABLE inventory (
  product_id  uuid PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
  quantity    integer NOT NULL DEFAULT 0 CHECK (quantity >= 0),
  updated_at  timestamptz NOT NULL DEFAULT now()
);

```

A category is reusable across products, so the many-to-many join table has a composite primary key. The starter review rule allows one review per customer/product; the service should additionally verify a completed purchase before accepting a review. Only moderated `published` reviews belong in public catalog responses. Keep rejected/pending rows for moderation audit.

Money is stored in integer cents. Floating point is not a currency type. The `CHECK (quantity >= 0)` is the last line of defense; the application still needs a conditional update so two buyers cannot both take the last unit.

### I.7 Orders and line items

RUN IN: psql

```sql
CREATE TABLE orders (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id          uuid NOT NULL REFERENCES customers(id),
  shipping_address_id  uuid NOT NULL REFERENCES addresses(id),
  status               order_status NOT NULL DEFAULT 'pending',
  currency             char(3) NOT NULL DEFAULT 'USD',
  idempotency_key      text NOT NULL,
  request_hash         text NOT NULL,
  placed_at            timestamptz NOT NULL DEFAULT now(),
  UNIQUE (customer_id, idempotency_key)
);

CREATE TABLE order_items (
  order_id          uuid NOT NULL REFERENCES orders(id),
  product_id        uuid NOT NULL REFERENCES products(id),
  quantity          integer NOT NULL CHECK (quantity > 0),
  unit_price_cents  integer NOT NULL CHECK (unit_price_cents > 0),
  PRIMARY KEY (order_id, product_id)
);

CREATE TABLE payments (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id       uuid NOT NULL REFERENCES orders(id),
  provider       text NOT NULL,
  provider_ref   text NOT NULL,
  amount_cents   integer NOT NULL CHECK (amount_cents > 0),
  status         payment_status NOT NULL DEFAULT 'authorized',
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, provider_ref)
);
```

`order_items` uses a composite primary key because a product appears at most once per order. If the business allows the same product with different options, add an `options` column to the key or introduce a line-item id.

Both foreign keys deliberately have **no** `ON DELETE CASCADE`. Orders, line items, and payments are financial history; deleting an order would silently erase revenue and audit evidence. Correct orders instead of deleting them: use a `cancelled`/`refunded` status and keep the rows. The `order_items` and `payments` rows also block deleting a `products` or `customers` row that still has history.

The order total is **derived**, not stored: `sum(order_items.quantity * order_items.unit_price_cents)` for the order. The checkout transaction must write a `payments` row whose `amount_cents` equals that sum, and reconciliation should flag any order where the two disagree.

The `shipping_address_id` foreign key does not prove the address belongs to the order's customer. Enforce that in the checkout service, or add a unique constraint on `addresses (customer_id, id)` plus a composite foreign key `(customer_id, shipping_address_id)` to `addresses(customer_id, id)`.

### I.8 Indexes for the real queries

RUN IN: psql

```sql
CREATE INDEX orders_customer_placed_idx
ON orders (customer_id, placed_at DESC);

CREATE INDEX orders_status_placed_idx
ON orders (status, placed_at DESC);

CREATE INDEX order_items_product_idx
ON order_items (product_id);

CREATE INDEX payments_order_idx
ON payments (order_id);
```

Index for the queries you actually run:

- Customer order history: `(customer_id, placed_at DESC)`.
- Operations queue: `(status, placed_at DESC)`.
- Product sales report: `(product_id)` on `order_items`.
- Payment reconciliation: `(order_id)` on `payments`.

Do not index every column. Every index costs writes and disk.

### I.9 Place an order atomically

The critical invariant is: stock is decremented and the order is created, or neither happens.

RUN IN: psql

```sql
INSERT INTO customers (id, email, full_name)
VALUES ('00000000-0000-0000-0000-000000000001', 'ada@example.com', 'Ada Lovelace')
ON CONFLICT DO NOTHING;

INSERT INTO addresses (id, customer_id, line1, city, postal_code, country, is_default)
VALUES ('00000000-0000-0000-0000-000000000101',
        '00000000-0000-0000-0000-000000000001',
        '1 Analytical Engine Way', 'London', 'N1 1AA', 'GB', true)
ON CONFLICT DO NOTHING;

INSERT INTO products (id, sku, name, price_cents)
VALUES ('00000000-0000-0000-0000-000000000301', 'NOTEBOOK-001', 'Notebook', 1999)
ON CONFLICT DO NOTHING;

INSERT INTO inventory (product_id, quantity)
VALUES ('00000000-0000-0000-0000-000000000301', 10)
ON CONFLICT (product_id) DO NOTHING;

BEGIN;

-- Fixed IDs make this lab repeatable. In a real API, claim an idempotency
-- key plus request hash before doing work; a key reused with a different
-- request body must return 409.
DO $$
DECLARE
    reserved_product uuid;
    existing_request_hash text;
BEGIN
    -- The unique (customer_id, idempotency_key) constraint arbitrates races.
    SELECT request_hash INTO existing_request_hash
    FROM orders
    WHERE customer_id = '00000000-0000-0000-0000-000000000001'
      AND idempotency_key = 'checkout-ada-001';

    IF FOUND THEN
        IF existing_request_hash <> 'sha256:example-normalized-request-hash' THEN
            RAISE EXCEPTION 'idempotency key reused with a different request body';
        END IF;
        RAISE NOTICE 'matching idempotent replay; return the stored order';
    ELSE
        -- Claim the idempotency key BEFORE reserving inventory. A concurrent
        -- duplicate blocks on the unique constraint and fails here, before stock changes.
        INSERT INTO orders (id, customer_id, shipping_address_id, status, idempotency_key, request_hash)
        VALUES ('00000000-0000-0000-0000-000000000201',
                '00000000-0000-0000-0000-000000000001',
                '00000000-0000-0000-0000-000000000101', 'pending',
                'checkout-ada-001', 'sha256:example-normalized-request-hash');

        -- UPDATE locks the inventory row and succeeds only when stock exists.
        UPDATE inventory
        SET quantity = quantity - 2, updated_at = now()
        WHERE product_id = '00000000-0000-0000-0000-000000000301'
          AND quantity >= 2
        RETURNING product_id INTO reserved_product;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'insufficient inventory; checkout rolled back';
        END IF;

        INSERT INTO order_items (order_id, product_id, quantity, unit_price_cents)
        VALUES ('00000000-0000-0000-0000-000000000201', reserved_product, 2, 1999);

        INSERT INTO payments (id, order_id, provider, provider_ref, amount_cents, status)
        VALUES ('00000000-0000-0000-0000-000000000401',
                '00000000-0000-0000-0000-000000000201',
                'stub', 'stub-000000000201', 3998, 'authorized');
    END IF;
END $$;

COMMIT;
```

If the conditional inventory update finds no row, `RAISE EXCEPTION` aborts the transaction: neither order, item, nor payment commits. Two buyers competing for the last units serialize on the inventory row; only the request whose predicate still holds can proceed. An existing idempotency key with the same request hash is treated as a replay. The order row claims the key before inventory is touched. Two simultaneous submissions can both pass the initial lookup, but the unique constraint on `(customer_id, idempotency_key)` makes the second insert wait and then fail before its inventory update. The application must catch that conflict after rollback, fetch by `(customer_id, idempotency_key)`, compare the stored hash of the normalized request, and return the stored result; mismatched requests return `409`. The unique constraint on `(customer_id, idempotency_key)` is the concurrency gate; production must persist both the key and normalized-request hash before returning success. The order is pending and the payment is only authorized in this local transaction. Do not mark an order paid or a payment captured until a verified provider response/webhook confirms capture; process that event idempotently in a separate transaction and reconcile provider state. Keep real payment-provider calls outside this transaction; use an outbox or payment-intent workflow and reconciliation for external side effects.

**Executable PostgreSQL 19 regression harness:** the self-contained fixture in `sql/03-ecommerce-checkout.sql` and tests in `tests/test_ecommerce_checkout.py` cover same-key replay, concurrent same-key requests, body mismatch, insufficient stock rollback, last-unit contention, idempotent capture, and failed-payment stock release. Run with PostgreSQL 19 and `DATABASE_URL` set; `.github/workflows/checkout-integrity.yml` runs the same suite on every push and pull request. Provider webhook signature verification remains an application-layer responsibility and must happen before calling the payment transition functions.

### I.10 Report queries

RUN IN: psql

Revenue by day:

```sql
SELECT date_trunc('day', o.placed_at) AS day,
       sum(oi.quantity * oi.unit_price_cents) AS revenue_cents
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
WHERE o.status IN ('paid', 'shipped')
GROUP BY day
ORDER BY day;
```

Top products by units sold:

```sql
SELECT p.sku, p.name, sum(oi.quantity) AS units
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o ON o.id = oi.order_id
WHERE o.status IN ('paid', 'shipped')
GROUP BY p.id, p.sku, p.name
ORDER BY units DESC
LIMIT 10;
```

Low stock:

```sql
SELECT p.sku, p.name, i.quantity
FROM inventory i
JOIN products p ON p.id = i.product_id
WHERE i.quantity < 10
ORDER BY i.quantity, p.sku;
```

### I.11 Write the schema document

Create `docs/ecommerce-schema.md` with:

- The ERD and the meaning of each relationship.
- The invariants: non-negative stock, one default address, unique SKU, captured unit price.
- The index rationale for each index.
- The transaction boundary for placing an order.
- The reporting queries and their expected filters.

`EXPECTED:` a document a new engineer can read before changing the schema. If an invariant is not written down, it will be broken.

### I.12 Business rules the schema must survive

The `shop` schema is a starting point. Production commerce adds rules that a demo usually skips. Write each rule down before you change the DDL; if it is not enforced by a constraint, it must be enforced by a transaction and tested.

- **Reservation is not deduction.** `inventory.quantity` is physical stock on hand; `quantity_reserved` is stock promised to open checkouts; **available-to-promise** (ATP) is `quantity - quantity_reserved`; committed stock is allocated to orders, and deducted stock has been removed from on-hand because the sale is final. The point at which stock is deducted — authorization, capture, order confirmation, or fulfillment — is a **business decision**; document which one this system uses and why. Implement reservations with a counter (`quantity_reserved`) or a `reservations` table with an expiry; either way, create the reservation with an atomic conditional operation that cannot oversell, then convert it to a deduction or release it when the cart expires, payment fails, or the order is cancelled. Make reserve, confirm, deduct, and release **idempotent**: a retried webhook or job must not reserve or deduct twice. Payment state lives with an external provider while inventory lives in PostgreSQL, so the two cannot be assumed to commit atomically; use an outbox, reconciliation job, or compensating action, and test the crash between the two writes. Never let a reservation silently reduce `quantity`, or abandoned carts will look like sales.
- **Cancellation and refunds preserve history.** Cancel by changing `orders.status`; refund by inserting a `refunds` row tied to the captured payment. Do not delete or edit the original order, item, or payment rows. A refund must not exceed the captured amount, and a partial refund is a new row, not an overwrite.
- **Partial payments and multiple attempts are normal.** One order can have several `payments` rows: failed attempts, a deposit now, the balance later. Derive paid state from the sum of captured amounts, and keep `UNIQUE (provider, provider_ref)` so a repeated webhook cannot double-count a charge.
- **Snapshot price and name at purchase time.** `order_items.unit_price_cents` already freezes price. Also store `product_name` (and currency) on the line so an old receipt does not change when the catalog is renamed. The order must never depend on `products.price_cents` at read time.
- **Addresses can change after checkout.** `orders.shipping_address_id` points at a mutable address row. Either make addresses append-only (edit creates a new row) or snapshot the shipping fields onto the order. A history report must show where the parcel actually went.
- **Soft delete and retain financial records.** Add `deleted_at` to `customers` and `products`; hide them from normal reads but keep their rows. Anonymize PII when retention expires, but keep the order and payment rows needed for accounting and tax. Do not put `ON DELETE CASCADE` on financial or audit relationships: a customer deletion must not erase revenue.

### I.13 Practice

Extend the schema and prove each choice:

1. **Carts.** Add `carts` (one per customer) and `cart_items` (one row per product per cart, positive quantity with a cap). Decide whether a cart line stores a price snapshot and justify the answer against checkout behavior.
2. **Audit.** Add `audit_events (id, actor_id, action, entity, entity_id, before jsonb, after jsonb, created_at)` and index the lookups you would actually run. Write one `INSERT` for a price change.
3. **Refunds.** Add a `refunds` table tied to a captured payment. Write the two statements that record a full refund without deleting or editing the original payment row.
4. **Active products.** Add a partial index that serves `WHERE active` catalog listings, and explain why a full index is worse.
5. **Reconciliation.** Write a query that returns orders whose captured payment total differs from `sum(quantity * unit_price_cents)`.
6. **Reservations.** Add `quantity_reserved` to `inventory` and a conditional `UPDATE` that reserves stock. Write the release statement for an expired reservation or failed payment, and the statement that converts a reservation into a deduction under your chosen policy. Explain why the same row lock must cover reservation, deduction, and release, and how you make a replayed reserve or release idempotent.
7. **Order snapshots.** Add `product_name` to `order_items`, backfill it from `products`, and write the checkout `INSERT` that copies it. Then rename a product and prove the old order total and name do not change.
8. **Partial payments.** Record a 50% deposit and a later balance for one order. Write the query that decides the order is fully paid, and explain why the check is not `SELECT status FROM payments LIMIT 1`.
9. **Address change.** Change a customer's default address after an order. Show that the order still reports the address used at checkout, using either an append-only address table or snapshot columns on `orders`.
10. **Retention.** Add `deleted_at` to `customers`. Write the soft-delete statement, the anonymization statement that clears `email` and `full_name` after the retention period, and a query proving the order and payment rows still exist.
11. **Cascade audit.** List every `ON DELETE CASCADE` in the schema and classify it as safe (owned child data) or unsafe (financial/audit history). Replace the unsafe ones with `RESTRICT` or a soft-delete policy.

Acceptance: each change has a written invariant, the DDL enforces what it can, and the queries run on PostgreSQL 19.

### Checkpoint I

You can explain why `order_items` stores `unit_price_cents`, why inventory needs a conditional update, why money is not a float, which index serves customer order history, why reservation differs from deduction and why the deduction point is a policy decision, and why financial history must survive a customer deletion.

## Active recall — Part I

Answer with the book closed.

**Basic (5)**
1. Why store money in integer cents?
2. What does the composite primary key on `order_items` prevent?
3. Which table holds current stock?
4. What does the partial unique index on `addresses` enforce?
5. Why is `payments` separate from `orders`?

**Conceptual (5)**
6. Why capture `unit_price_cents` at purchase time?
7. Why is `CHECK (quantity >= 0)` not enough by itself?
8. When would you use a lookup table instead of an enum for order status?
9. Why index `(customer_id, placed_at DESC)` instead of `customer_id` alone?
10. What transaction boundary protects order creation and stock decrement?

**Coding (3)**
11. Write the conditional `UPDATE` that decrements stock safely.
12. Write a query for revenue by day for paid and shipped orders.
13. Write a query for the top 10 products by units sold.

**Real-world scenario (2)**
14. Two customers buy the last unit at the same time. Walk through what your transaction does.
15. A refund is issued. Which rows change, and which rows must not be deleted?

**Explain it to a child (1)**
16. How would you explain why an old receipt must keep its old price?

<details>
<summary>Show answers</summary>

1. Integer cents avoid floating-point rounding errors and make totals exact.
2. The same product appearing twice in one order, which would make quantity ambiguous.
3. `inventory`.
4. At most one default address per customer.
5. An order can have multiple payment attempts, and payment state changes independently of order state.
6. The product price can change later; the order must preserve what the customer agreed to pay.
7. Two concurrent transactions can both pass a check and then write; the conditional update and row lock make the check atomic.
8. When states change frequently, need metadata, or are managed by business users rather than code.
9. The composite index supports both the customer filter and the newest-first order without a sort.
10. A single transaction that inserts the order and items and conditionally decrements inventory, with rollback on a zero-row update.
11. `UPDATE inventory SET quantity = quantity - :qty WHERE product_id = :id AND quantity >= :qty;`
12. `SELECT date_trunc('day', o.placed_at) AS day, sum(oi.quantity * oi.unit_price_cents) AS revenue_cents FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE o.status IN ('paid','shipped') GROUP BY day ORDER BY day;`
13. `SELECT p.sku, p.name, sum(oi.quantity) AS units FROM order_items oi JOIN products p ON p.id = oi.product_id JOIN orders o ON o.id = oi.order_id WHERE o.status IN ('paid','shipped') GROUP BY p.id, p.sku, p.name ORDER BY units DESC LIMIT 10;`
14. Both transactions try the conditional update. The first locks the row and decrements; the second waits, then rechecks `quantity >= :qty` and updates zero rows, so the application rolls back its order.
15. Insert a refund payment or update the payment status; update the order status to `refunded` when appropriate. Do not delete the order, items, or captured payment history.

</details>
