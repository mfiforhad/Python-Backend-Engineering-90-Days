# P2 — Secure E-commerce Backend

**Series:** P (multi-chapter, portfolio-grade)
**Chapters:** `03` Part I, `04`, `05`, `06`, `07`, `08`, `09`, `10`, `11`
**Estimated time:** 35–50 hours
**Prerequisite:** P1 or equivalent experience with auth, SQLAlchemy, migrations, and tests.

## 1. Problem statement

Build the backend for a small store: customers browse a catalog, manage a cart, check out atomically, and see their orders. Staff manage products and inventory. Payments are stubbed until the later payments chapter; card data is never stored.

Real-world analogue: the order service behind a direct-to-consumer store.

## 2. Requirements

Functional:

- Customer registration, login, MFA, and password reset.
- Roles: `customer`, `staff`, `admin`.
- Product catalog with SKU, price in integer cents, active flag, and reusable categories (many-to-many).
- Inventory per product, never negative.
- Per-user cart with quantity limits.
- Checkout creates an order, captures unit prices, decrements inventory, and records a payment intent in one transaction.
- Order history and order detail for the owner; staff can view all.
- Product reviews with a 1–5 rating, moderation state, one review per customer/product in the starter scope, and purchase verification before submission.
- Admin-only product and inventory writes.
- Idempotent checkout.
- Audit rows for login, role change, price change, inventory change, and checkout.

Non-functional:

- PostgreSQL 19 with the base schema from Chapter 03 Part I, extended with `carts`, `cart_items`, and `audit_events` as the project needs them.
- SQLAlchemy 2.1, Alembic, FastAPI, async runtime from Chapter 09.
- `pytest` suite with integration and security tests.
- OpenAPI schema and RFC 9457 errors.
- Structured logs and request ids.
- No card numbers, no secrets in logs.

## 3. Architecture

```text
client -> FastAPI -> auth/policy -> cart/checkout service -> repositories -> PostgreSQL
                           |                    |
                           |                    +-> inventory conditional update
                           +-> role + object checks
                                      |
                                      +-> payment provider (stubbed)
```

Checkout is the critical transaction. Keep the payment call outside the database transaction when the provider is real; use an outbox or a two-step intent.

## 4. Database and API design

Schema: see [Chapter 03 Part I](../03-sql-and-database-design/06-ecommerce-database-project.md#part-i--design-an-e-commerce-schema) for `customers`, `addresses`, `categories`, `product_categories`, `products`, `inventory`, `orders`, `order_items`, `payments`, and `reviews`. This project adds `carts`, `cart_items` (M2.2) and `audit_events` (cross-cutting).

Routes:

| Method | Path | Purpose |
|---|---|---|
| GET | `/v1/products` | List active products with cursor pagination |
| GET | `/v1/products/{id}` | Read one product |
| POST | `/v1/products` | Admin: create a product |
| PATCH | `/v1/products/{id}` | Admin: update price or active flag |
| PATCH | `/v1/inventory/{product_id}` | Staff: adjust stock with a reason |
| GET | `/v1/cart` | Read the caller's cart |
| POST | `/v1/cart/items` | Add or update a cart line |
| DELETE | `/v1/cart/items/{product_id}` | Remove a line |
| POST | `/v1/checkout` | Idempotent checkout |
| GET | `/v1/orders` | List the caller's orders |
| GET | `/v1/orders/{id}` | Read one order, owner or staff |
| POST | `/v1/orders/{id}/refund` | Admin: refund a captured payment |

## 5. Milestones and acceptance tests

### M2.1 — Catalog and inventory

- [ ] Products have unique SKUs and positive integer-cent prices.
- [ ] Products can be assigned to multiple categories; duplicate product/category pairs are rejected.
- [ ] Reviews enforce rating bounds, moderation states, and the one-review-per-customer/product rule; only published reviews appear publicly.
- [ ] Inventory cannot go negative.
- [ ] Only staff/admin can change price or stock.
- [ ] A price change writes an audit row.

### M2.2 — Cart

- [ ] A customer sees only their own cart.
- [ ] Quantity is positive and capped.
- [ ] Adding the same product updates the line, not a duplicate.
- [ ] A cart line snapshots the current price for display but checkout recalculates.

### M2.3 — Checkout

- [ ] Checkout is idempotent by `Idempotency-Key`.
- [ ] The order, items, payment intent, and inventory decrement commit together or not at all.
- [ ] Two concurrent checkouts for the last unit: one succeeds, one gets `409`.
- [ ] The order total equals the sum of line items.
- [ ] A failed payment leaves stock unchanged.

### M2.4 — Orders and refunds

- [ ] A customer cannot read another customer's order.
- [ ] Staff can list and inspect all orders.
- [ ] A refund changes payment and order state without deleting history.
- [ ] Refund is idempotent.

### M2.5 — Security and operations

- [ ] IDOR tests for cart, order, and address.
- [ ] Mass assignment cannot change `customer_id`, `unit_price_cents`, any computed total, or `status` from an untrusted body.
- [ ] Rate limits on login, checkout, and refund.
- [ ] `/health` checks the database.
- [ ] Logs include request id, route template, status, and latency; no card data or secrets.

## 6. Testing, security, deployment, performance

- Testing: unit tests for totals and stock; integration tests for checkout concurrency; security tests for IDOR, mass assignment, price tampering, negative quantity, and replay.
- Security: Argon2id, MFA, hashed refresh tokens, object-level authorization, CSRF-safe cookies, audit log, dependency audit.
- Deployment: migrations as a release step; run checkout with a database transaction and a provider timeout; health check and alerts.
- Performance: product list `p95 < 150 ms`; checkout `p95 < 500 ms` excluding the payment provider; document seed size.

## 7. Rubric

| Criterion | Points |
|---|---|
| Catalog and inventory invariants | 15 |
| Cart and object authorization | 15 |
| Checkout transaction and idempotency | 25 |
| Orders and refunds | 15 |
| Security tests | 15 |
| Operations and documentation | 15 |

Extension challenges:

- Add discount codes with a usage limit enforced transactionally.
- Add a low-stock alert worker using `SKIP LOCKED`.
- Add an outbox for payment webhooks.
- Add a staff-only CSV export of daily revenue.

## 8. Practice

Database design (time-box: 25 minutes each):

1. Design `carts` and `cart_items` with one cart per customer, a quantity cap, and the rule that adding the same product updates a line.
2. Design `audit_events` for login, role change, price change, inventory change, and checkout. Choose what goes in `before`/`after` and what must be redacted.
3. Design refunds on top of captured payments without editing or deleting the original payment. State the invariant that ties refunds to the order total.
4. Add a partial index for active catalog listings and justify it against a full index.
5. Write the reconciliation query that finds orders whose payments do not equal `sum(quantity * unit_price_cents)`.

Coding (time-box: 30 minutes each):

6. Implement idempotent checkout keyed by `Idempotency-Key`, including the replay and conflict cases.
7. Implement the conditional inventory decrement and a concurrency test with two buyers on the last unit.
8. Add object-level authorization tests proving a customer cannot read another customer's cart or order.

## 9. Chapter links

- [Chapter 03 — SQL and database design](../03-sql-and-database-design/README.md)
- [Chapter 04 — PostgreSQL engineering](../04-postgresql-engineering/README.md)
- [Chapter 05 — Python, SQLAlchemy, Alembic](../05-python-sqlalchemy-alembic/README.md)
- [Chapter 06 — FastAPI fundamentals](../06-fastapi-fundamentals/README.md)
- [Chapter 07 — Professional FastAPI](../07-professional-fastapi/README.md)
- [Chapter 08 — Auth, authorization, security](../08-auth-authorization-security/README.md)
- [Chapter 09 — Async Python and concurrency](../09-async-python-concurrency/README.md)
