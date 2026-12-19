-- Self-contained PostgreSQL 19 checkout transaction regression fixture.
DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;

CREATE TYPE order_status AS ENUM ('pending', 'paid', 'shipped', 'cancelled', 'refunded');
CREATE TYPE payment_status AS ENUM ('authorized', 'captured', 'failed', 'refunded');

CREATE TABLE customers (
    id uuid PRIMARY KEY,
    email text NOT NULL UNIQUE,
    full_name text NOT NULL
);

CREATE TABLE addresses (
    id uuid PRIMARY KEY,
    customer_id uuid NOT NULL REFERENCES customers(id),
    line1 text NOT NULL,
    city text NOT NULL,
    postal_code text NOT NULL,
    country char(2) NOT NULL,
    is_default boolean NOT NULL DEFAULT false,
    UNIQUE (customer_id, id)
);

CREATE TABLE products (
    id uuid PRIMARY KEY,
    sku text NOT NULL UNIQUE,
    name text NOT NULL,
    price_cents integer NOT NULL CHECK (price_cents > 0),
    is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE inventory (
    product_id uuid PRIMARY KEY REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity >= 0),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE categories (
    id uuid PRIMARY KEY,
    name text NOT NULL UNIQUE
);

CREATE TABLE product_categories (
    product_id uuid NOT NULL REFERENCES products(id),
    category_id uuid NOT NULL REFERENCES categories(id),
    PRIMARY KEY (product_id, category_id)
);

CREATE TABLE orders (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id uuid NOT NULL REFERENCES customers(id),
    shipping_address_id uuid NOT NULL,
    status order_status NOT NULL DEFAULT 'pending',
    currency char(3) NOT NULL DEFAULT 'USD',
    idempotency_key text NOT NULL,
    request_hash text NOT NULL,
    placed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (customer_id, idempotency_key),
    FOREIGN KEY (customer_id, shipping_address_id)
        REFERENCES addresses(customer_id, id)
);

CREATE TABLE order_items (
    order_id uuid NOT NULL REFERENCES orders(id),
    product_id uuid NOT NULL REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price_cents integer NOT NULL CHECK (unit_price_cents > 0),
    PRIMARY KEY (order_id, product_id)
);

CREATE TABLE payments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id uuid NOT NULL REFERENCES orders(id),
    provider text NOT NULL,
    provider_ref text NOT NULL,
    amount_cents integer NOT NULL CHECK (amount_cents > 0),
    status payment_status NOT NULL DEFAULT 'authorized',
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider, provider_ref)
);

CREATE TABLE reviews (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id uuid NOT NULL REFERENCES customers(id),
    product_id uuid NOT NULL REFERENCES products(id),
    rating smallint NOT NULL CHECK (rating BETWEEN 1 AND 5),
    body text NOT NULL CHECK (length(trim(body)) > 0),
    moderation_status text NOT NULL DEFAULT 'pending'
        CHECK (moderation_status IN ('pending', 'published', 'rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (customer_id, product_id)
);

CREATE INDEX orders_customer_placed_idx ON orders (customer_id, placed_at DESC);
CREATE INDEX orders_status_placed_idx ON orders (status, placed_at DESC);
CREATE INDEX order_items_product_idx ON order_items (product_id);
CREATE INDEX payments_order_idx ON payments (order_id);

CREATE OR REPLACE FUNCTION place_order(
    p_customer_id uuid,
    p_shipping_address_id uuid,
    p_product_id uuid,
    p_quantity integer,
    p_idempotency_key text,
    p_request_hash text,
    p_provider_ref text
) RETURNS uuid
LANGUAGE plpgsql
AS $$
DECLARE
    new_order_id uuid;
    existing_request_hash text;
    reserved_product uuid;
    price integer;
BEGIN
    IF p_quantity <= 0 OR p_idempotency_key = '' OR p_request_hash = '' THEN
        RAISE EXCEPTION 'invalid checkout input' USING ERRCODE = '22023';
    END IF;

    -- Claim the key before touching stock. ON CONFLICT waits for a concurrent
    -- transaction using the same key; the second request then reads its result.
    INSERT INTO orders (
        customer_id, shipping_address_id, status, idempotency_key, request_hash
    )
    VALUES (
        p_customer_id, p_shipping_address_id, 'pending', p_idempotency_key, p_request_hash
    )
    ON CONFLICT (customer_id, idempotency_key) DO NOTHING
    RETURNING id INTO new_order_id;

    IF new_order_id IS NULL THEN
        SELECT id, request_hash
        INTO new_order_id, existing_request_hash
        FROM orders
        WHERE customer_id = p_customer_id
          AND idempotency_key = p_idempotency_key;

        IF existing_request_hash IS DISTINCT FROM p_request_hash THEN
            RAISE EXCEPTION 'idempotency key reused with a different request body'
                USING ERRCODE = '22023';
        END IF;
        RETURN new_order_id;
    END IF;

    SELECT price_cents INTO price
    FROM products
    WHERE id = p_product_id AND is_active
    FOR SHARE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'product unavailable';
    END IF;

    UPDATE inventory
    SET quantity = quantity - p_quantity, updated_at = now()
    WHERE product_id = p_product_id
      AND quantity >= p_quantity
    RETURNING product_id INTO reserved_product;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'insufficient inventory; checkout rolled back';
    END IF;

    INSERT INTO order_items (order_id, product_id, quantity, unit_price_cents)
    VALUES (new_order_id, reserved_product, p_quantity, price);

    -- Payment is only authorized here. External capture happens after commit.
    INSERT INTO payments (order_id, provider, provider_ref, amount_cents, status)
    VALUES (new_order_id, 'test-provider', p_provider_ref, price * p_quantity, 'authorized');

    RETURN new_order_id;
END;
$$;

CREATE OR REPLACE FUNCTION capture_payment(p_provider_ref text)
RETURNS boolean
LANGUAGE plpgsql
AS $$
DECLARE
    target_order_id uuid;
BEGIN
    UPDATE payments
    SET status = 'captured'
    WHERE provider_ref = p_provider_ref AND status = 'authorized'
    RETURNING order_id INTO target_order_id;

    IF target_order_id IS NULL THEN
        IF EXISTS (SELECT 1 FROM payments WHERE provider_ref = p_provider_ref AND status = 'captured') THEN
            RETURN false;
        END IF;
        RAISE EXCEPTION 'payment not found or not capturable';
    END IF;

    UPDATE orders
    SET status = 'paid'
    WHERE id = target_order_id AND status = 'pending';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'order is not pending';
    END IF;
    RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION fail_payment(p_provider_ref text)
RETURNS boolean
LANGUAGE plpgsql
AS $$
DECLARE
    target_order_id uuid;
BEGIN
    UPDATE payments
    SET status = 'failed'
    WHERE provider_ref = p_provider_ref AND status = 'authorized'
    RETURNING order_id INTO target_order_id;

    IF target_order_id IS NULL THEN
        IF EXISTS (SELECT 1 FROM payments WHERE provider_ref = p_provider_ref AND status = 'failed') THEN
            RETURN false;
        END IF;
        RAISE EXCEPTION 'payment not found or not fail-able';
    END IF;

    UPDATE orders
    SET status = 'cancelled'
    WHERE id = target_order_id AND status = 'pending';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'order is not pending';
    END IF;

    UPDATE inventory AS inv
    SET quantity = inv.quantity + oi.quantity, updated_at = now()
    FROM order_items AS oi
    WHERE oi.order_id = target_order_id
      AND inv.product_id = oi.product_id;

    RETURN true;
END;
$$;
