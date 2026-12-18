from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID

import psycopg
import pytest

DATABASE_URL = os.environ["DATABASE_URL"]
CUSTOMER = UUID("00000000-0000-0000-0000-000000000001")
ADDRESS = UUID("00000000-0000-0000-0000-000000000101")
PRODUCT = UUID("00000000-0000-0000-0000-000000000301")


@pytest.fixture(scope="session", autouse=True)
def create_schema():
    sql = Path("sql/03-ecommerce-checkout.sql").read_text(encoding="utf-8")
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(sql, prepare=False)


@pytest.fixture(autouse=True)
def seed():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(
            "TRUNCATE payments, order_items, orders, inventory, reviews, "
            "product_categories, categories, products, addresses, customers CASCADE"
        )
        conn.execute(
            "INSERT INTO customers (id, email, full_name) VALUES (%s, %s, %s)",
            (CUSTOMER, "ada@example.com", "Ada Lovelace"),
        )
        conn.execute(
            "INSERT INTO addresses (id, customer_id, line1, city, postal_code, country) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (ADDRESS, CUSTOMER, "1 Analytical Engine Way", "London", "N1 1AA", "GB"),
        )
        conn.execute(
            "INSERT INTO products (id, sku, name, price_cents) VALUES (%s, %s, %s, %s)",
            (PRODUCT, "NOTEBOOK-001", "Notebook", 1999),
        )
        conn.execute(
            "INSERT INTO inventory (product_id, quantity) VALUES (%s, 10)",
            (PRODUCT,),
        )


def place_order(key: str, body_hash: str = "hash-q2", quantity: int = 2, provider_ref: str = "provider-ref-1"):
    with psycopg.connect(DATABASE_URL) as conn:
        row = conn.execute(
            "SELECT place_order(%s, %s, %s, %s, %s, %s, %s)",
            (CUSTOMER, ADDRESS, PRODUCT, quantity, key, body_hash, provider_ref),
        ).fetchone()
        return row[0]


def inventory_quantity() -> int:
    with psycopg.connect(DATABASE_URL) as conn:
        return conn.execute(
            "SELECT quantity FROM inventory WHERE product_id = %s", (PRODUCT,)
        ).fetchone()[0]


def test_successful_checkout_and_sequential_replay_reserve_once():
    first = place_order("checkout-1")
    second = place_order("checkout-1")
    assert first == second
    assert inventory_quantity() == 8
    with psycopg.connect(DATABASE_URL) as conn:
        assert conn.execute("SELECT status FROM orders WHERE id = %s", (first,)).fetchone()[0] == "pending"
        assert conn.execute("SELECT status FROM payments WHERE order_id = %s", (first,)).fetchone()[0] == "authorized"


def test_concurrent_same_idempotency_key_returns_same_order_and_reserves_once():
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(place_order, "checkout-concurrent") for _ in range(2)]
        order_ids = [future.result(timeout=15) for future in futures]
    assert order_ids[0] == order_ids[1]
    assert inventory_quantity() == 8


def test_same_key_with_different_body_is_rejected_without_second_reservation():
    place_order("checkout-mismatch", "hash-q2", 2, "provider-mismatch-1")
    with pytest.raises(psycopg.Error):
        place_order("checkout-mismatch", "hash-q3", 3, "provider-mismatch-2")
    assert inventory_quantity() == 8


def test_insufficient_stock_rolls_back_order_and_payment():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("UPDATE inventory SET quantity = 1 WHERE product_id = %s", (PRODUCT,))
    with pytest.raises(psycopg.Error):
        place_order("checkout-too-many", "hash-q2", 2, "provider-too-many")
    assert inventory_quantity() == 1
    with psycopg.connect(DATABASE_URL) as conn:
        assert conn.execute("SELECT count(*) FROM orders").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM payments").fetchone()[0] == 0


def test_concurrent_buyers_cannot_oversell_last_unit():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("UPDATE inventory SET quantity = 1 WHERE product_id = %s", (PRODUCT,))

    def attempt(key: str):
        try:
            return place_order(key, f"hash-{key}", 1, f"provider-{key}")
        except psycopg.Error:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, ["buyer-a", "buyer-b"]))
    assert sum(result is not None for result in results) == 1
    assert inventory_quantity() == 0
    with psycopg.connect(DATABASE_URL) as conn:
        assert conn.execute("SELECT count(*) FROM orders").fetchone()[0] == 1


def test_capture_webhook_is_idempotent_and_marks_order_paid():
    order_id = place_order("checkout-capture", "hash-q2", 2, "provider-capture")
    with psycopg.connect(DATABASE_URL) as conn:
        assert conn.execute("SELECT capture_payment(%s)", ("provider-capture",)).fetchone()[0] is True
        assert conn.execute("SELECT capture_payment(%s)", ("provider-capture",)).fetchone()[0] is False
        assert conn.execute("SELECT status FROM orders WHERE id = %s", (order_id,)).fetchone()[0] == "paid"
        assert conn.execute("SELECT status FROM payments WHERE order_id = %s", (order_id,)).fetchone()[0] == "captured"


def test_failed_payment_cancels_order_and_releases_stock_once():
    order_id = place_order("checkout-failed", "hash-q2", 2, "provider-failed")
    with psycopg.connect(DATABASE_URL) as conn:
        assert conn.execute("SELECT fail_payment(%s)", ("provider-failed",)).fetchone()[0] is True
        assert conn.execute("SELECT fail_payment(%s)", ("provider-failed",)).fetchone()[0] is False
        assert conn.execute("SELECT status FROM orders WHERE id = %s", (order_id,)).fetchone()[0] == "cancelled"
    assert inventory_quantity() == 10
