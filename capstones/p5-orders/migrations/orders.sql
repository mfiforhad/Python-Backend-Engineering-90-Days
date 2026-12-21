CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE orders (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 customer_id uuid NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','paid','confirmed','cancelled','failed')),
 total_cents integer NOT NULL CHECK (total_cents > 0),
 idempotency_key text NOT NULL UNIQUE,
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE outbox (
 event_id uuid PRIMARY KEY,
 topic text NOT NULL,
 payload jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 published_at timestamptz,
 attempts integer NOT NULL DEFAULT 0
);
CREATE INDEX ix_outbox_pending ON outbox(created_at) WHERE published_at IS NULL;

GRANT USAGE ON SCHEMA public TO p5_orders_app;
ALTER TABLE orders OWNER TO p5_orders_app;
ALTER TABLE outbox OWNER TO p5_orders_app;

CREATE UNIQUE INDEX uq_outbox_refund_per_order ON outbox(topic,(payload->>'order_id')) WHERE topic='RefundRequested';
