from __future__ import annotations

import json
import os
from collections.abc import Callable
from typing import Any
from uuid import UUID, uuid4, uuid5

import pika
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.telemetry import traceparent

ORDERS_URL = os.getenv("ORDERS_DATABASE_URL", "postgresql+psycopg://p5_orders_app:p5_orders_local_only@127.0.0.1:5455/p5_orders")
PAYMENTS_URL = os.getenv("PAYMENTS_DATABASE_URL", "postgresql+psycopg://p5_payments_app:p5_payments_local_only@127.0.0.1:5455/p5_payments")
INVENTORY_URL = os.getenv("INVENTORY_DATABASE_URL", "postgresql+psycopg://p5_inventory_app:p5_inventory_local_only@127.0.0.1:5455/p5_inventory")
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://p5:p5_local_only@127.0.0.1:5673/%2F")
orders_engine = create_engine(ORDERS_URL, pool_pre_ping=True)
payments_engine = create_engine(PAYMENTS_URL, pool_pre_ping=True)
inventory_engine = create_engine(INVENTORY_URL, pool_pre_ping=True)
SQLAlchemyInstrumentor().instrument(engine=orders_engine)
SQLAlchemyInstrumentor().instrument(engine=payments_engine)
SQLAlchemyInstrumentor().instrument(engine=inventory_engine)


def create_order(customer_id: UUID, amount_cents: int, sku: str, quantity: int, key: str) -> UUID:
    """Atomically claim the idempotency key and write exactly one order event.

    The unique constraint is the concurrency arbiter: concurrent retries cannot
    both pass a SELECT-before-INSERT check and race into a 500 response.
    """
    order_id, event_id = uuid4(), uuid4()
    payload = {"event_id": str(event_id), "event_type": "OrderCreated", "order_id": str(order_id),
               "customer_id": str(customer_id), "amount_cents": amount_cents,
               "sku": sku, "quantity": quantity, "traceparent": traceparent()}
    with orders_engine.begin() as conn:
        inserted = conn.execute(text("""INSERT INTO orders(id,customer_id,total_cents,idempotency_key)
            VALUES (:id,:customer,:amount,:key)
            ON CONFLICT (idempotency_key) DO NOTHING
            RETURNING id"""),
            {"id": order_id, "customer": customer_id, "amount": amount_cents, "key": key}).scalar_one_or_none()
        if inserted is None:
            existing = conn.execute(text("SELECT id FROM orders WHERE idempotency_key=:key"),
                                    {"key": key}).scalar_one()
            return existing
        conn.execute(text("""INSERT INTO outbox(event_id,topic,payload)
            VALUES (:event,'OrderCreated',CAST(:payload AS jsonb))"""),
            {"event": event_id, "payload": json.dumps(payload)})
    return order_id


def relay_once(engine: Engine, publish: Callable[[str, dict[str, Any]], None], batch_size: int = 50) -> int:
    sent = 0
    # Keep the row locked through broker confirmation and DB update. A crash after broker ACK
    # but before commit can duplicate; the stable event_id and consumer inbox make that safe.
    with engine.begin() as conn:
        rows = conn.execute(text("""SELECT event_id,topic,payload FROM outbox
            WHERE published_at IS NULL ORDER BY created_at LIMIT :limit
            FOR UPDATE SKIP LOCKED"""), {"limit": batch_size}).mappings().all()
        for row in rows:
            payload = row["payload"] if isinstance(row["payload"], dict) else json.loads(row["payload"])
            publish(row["topic"], payload)
            conn.execute(text("""UPDATE outbox SET published_at=now(),attempts=attempts+1
                WHERE event_id=:id"""), {"id": row["event_id"]})
            sent += 1
    return sent


def _publisher_channel(connection: pika.BlockingConnection) -> Any:
    channel = connection.channel()
    channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    channel.confirm_delivery()
    return channel


def _publish(channel: Any, topic: str, payload: dict[str, Any]) -> None:
    headers = {"traceparent": payload["traceparent"]} if payload.get("traceparent") else {}
    channel.basic_publish(exchange="p5.events", routing_key=topic, body=json.dumps(payload),
                          properties=pika.BasicProperties(delivery_mode=2,
                              content_type="application/json", message_id=payload["event_id"],
                              headers=headers))


def rabbit_publish(topic: str, payload: dict[str, Any]) -> None:
    connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    try:
        _publish(_publisher_channel(connection), topic, payload)
    finally:
        connection.close()


def relay_to_rabbit(engine: Engine, batch_size: int = 50) -> int:
    with engine.begin() as conn:
        rows = conn.execute(text("""SELECT event_id,topic,payload FROM outbox
            WHERE published_at IS NULL ORDER BY created_at LIMIT :limit
            FOR UPDATE SKIP LOCKED"""), {"limit": batch_size}).mappings().all()
        if not rows:
            return 0
        connection = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
        try:
            channel = _publisher_channel(connection)
            for row in rows:
                payload = row["payload"] if isinstance(row["payload"], dict) else json.loads(row["payload"])
                _publish(channel, row["topic"], payload)
                conn.execute(text("""UPDATE outbox SET published_at=now(),attempts=attempts+1
                    WHERE event_id=:id"""), {"id": row["event_id"]})
            return len(rows)
        finally:
            connection.close()


def _claim_event(conn: Any, consumer: str, event_id: UUID) -> bool:
    result = conn.execute(text("""INSERT INTO processed_events(consumer,event_id)
        VALUES (:consumer,:event) ON CONFLICT DO NOTHING RETURNING event_id"""),
        {"consumer": consumer, "event": event_id})
    return result.first() is not None


def charge_payment(event: dict[str, Any]) -> dict[str, Any]:
    order_id, event_id = UUID(event["order_id"]), UUID(event["event_id"])
    amount = int(event["amount_cents"])
    output_id = uuid5(order_id, "p5:PaymentSucceeded")
    output = {"event_id": str(output_id), "event_type": "PaymentSucceeded",
              "order_id": str(order_id), "amount_cents": amount,
              "sku": str(event["sku"]), "quantity": int(event["quantity"]), "traceparent": traceparent()}
    with payments_engine.begin() as conn:
        _claim_event(conn, "payments.order-created", event_id)
        conn.execute(text("""INSERT INTO payments(order_id,amount_cents,status)
            VALUES (:order,:amount,'charged') ON CONFLICT(order_id) DO NOTHING"""),
            {"order": order_id, "amount": amount})
        conn.execute(text("""INSERT INTO outbox(event_id,topic,payload)
            VALUES (:event,'PaymentSucceeded',CAST(:payload AS jsonb))
            ON CONFLICT(event_id) DO NOTHING"""),
            {"event": output_id, "payload": json.dumps(output)})
    return output


def reserve_stock(event: dict[str, Any]) -> dict[str, Any]:
    order_id, event_id = UUID(event["order_id"]), UUID(event["event_id"])
    sku, quantity = str(event["sku"]), int(event["quantity"])
    with inventory_engine.begin() as conn:
        _claim_event(conn, "inventory.payment-succeeded", event_id)
        inserted = conn.execute(text("""INSERT INTO reservations(order_id,sku,quantity,status)
            VALUES (:order,:sku,:qty,'reserved') ON CONFLICT(order_id) DO NOTHING RETURNING id"""),
            {"order": order_id, "sku": sku, "qty": quantity}).scalar_one_or_none()
        if inserted is None:
            state = conn.execute(text("SELECT status FROM reservations WHERE order_id=:order"),
                                 {"order": order_id}).scalar_one()
        else:
            changed = conn.execute(text("""UPDATE stock SET available=available-:qty
                WHERE sku=:sku AND available>=:qty RETURNING available"""),
                {"sku": sku, "qty": quantity}).first()
            state = "reserved" if changed else "out_of_stock"
            conn.execute(text("UPDATE reservations SET status=:status WHERE id=:id"),
                         {"status": state, "id": inserted})
        event_type = "StockReserved" if state == "reserved" else "OutOfStock"
        output_id = uuid5(order_id, f"p5:{event_type}")
        output = {"event_id": str(output_id), "event_type": event_type,
                  "order_id": str(order_id), "sku": sku, "quantity": quantity, "traceparent": traceparent()}
        conn.execute(text("""INSERT INTO outbox(event_id,topic,payload)
            VALUES (:event,:topic,CAST(:payload AS jsonb))
            ON CONFLICT(event_id) DO NOTHING"""),
            {"event": output_id, "topic": event_type, "payload": json.dumps(output)})
    return output


def refund_payment(event: dict[str, Any]) -> dict[str, Any]:
    order_id, event_id = UUID(event["order_id"]), UUID(event["event_id"])
    amount = int(event["amount_cents"])
    output_id = uuid5(order_id, "p5:Refunded")
    output = {"event_id": str(output_id), "event_type": "Refunded",
              "order_id": str(order_id), "amount_cents": amount, "traceparent": traceparent()}
    with payments_engine.begin() as conn:
        _claim_event(conn, "payments.refund-requested", event_id)
        conn.execute(text("""INSERT INTO refunds(order_id,amount_cents)
            VALUES (:order,:amount) ON CONFLICT(order_id) DO NOTHING"""),
            {"order": order_id, "amount": amount})
        conn.execute(text("UPDATE payments SET status='refunded' WHERE order_id=:order"), {"order": order_id})
        conn.execute(text("""INSERT INTO outbox(event_id,topic,payload)
            VALUES (:event,'Refunded',CAST(:payload AS jsonb))
            ON CONFLICT(event_id) DO NOTHING"""),
            {"event": output_id, "payload": json.dumps(output)})
    return output


def apply_saga_result(event: dict[str, Any]) -> None:
    order_id = UUID(event["order_id"])
    event_type = event["event_type"]
    with orders_engine.begin() as conn:
        if event_type == "PaymentSucceeded":
            conn.execute(text("UPDATE orders SET status='paid',updated_at=now() WHERE id=:id AND status='pending'"),
                         {"id": order_id})
        elif event_type == "StockReserved":
            conn.execute(text("UPDATE orders SET status='confirmed',updated_at=now() WHERE id=:id AND status='paid'"),
                         {"id": order_id})
        elif event_type == "OutOfStock":
            order = conn.execute(text("SELECT total_cents FROM orders WHERE id=:id FOR UPDATE"),
                                 {"id": order_id}).mappings().first()
            if order:
                refund_id = uuid5(order_id, "p5:RefundRequested")
                payload = {"event_id": str(refund_id), "event_type": "RefundRequested",
                           "order_id": str(order_id), "amount_cents": int(order["total_cents"]), "traceparent": traceparent()}
                conn.execute(text("""INSERT INTO outbox(event_id,topic,payload)
                    VALUES (:id,'RefundRequested',CAST(:payload AS jsonb)) ON CONFLICT DO NOTHING"""),
                    {"id": refund_id, "payload": json.dumps(payload)})
        elif event_type == "Refunded":
            conn.execute(text("UPDATE orders SET status='cancelled',updated_at=now() WHERE id=:id"),
                         {"id": order_id})


def relay_orders_once() -> int:
    return relay_to_rabbit(orders_engine)


def relay_payments_once() -> int:
    return relay_to_rabbit(payments_engine)


def relay_inventory_once() -> int:
    return relay_to_rabbit(inventory_engine)
