CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE processed_events (
 consumer text NOT NULL,
 event_id uuid NOT NULL,
 processed_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(consumer,event_id)
);
CREATE TABLE stock (
 sku text PRIMARY KEY,
 available integer NOT NULL CHECK (available >= 0)
);
CREATE TABLE reservations (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 order_id uuid NOT NULL UNIQUE,
 sku text NOT NULL,
 quantity integer NOT NULL CHECK (quantity > 0),
 status text NOT NULL CHECK (status IN ('reserved','out_of_stock')),
 created_at timestamptz NOT NULL DEFAULT now()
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

GRANT USAGE ON SCHEMA public TO p5_inventory_app;
ALTER TABLE processed_events OWNER TO p5_inventory_app;
ALTER TABLE stock OWNER TO p5_inventory_app;
ALTER TABLE reservations OWNER TO p5_inventory_app;
ALTER TABLE outbox OWNER TO p5_inventory_app;
