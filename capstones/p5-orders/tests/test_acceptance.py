from __future__ import annotations

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pika
import pytest
from sqlalchemy import text

os.environ.setdefault("ORDERS_DATABASE_URL", "postgresql+psycopg://p5_orders_app:p5_orders_local_only@127.0.0.1:5455/p5_orders")
os.environ.setdefault("PAYMENTS_DATABASE_URL", "postgresql+psycopg://p5_payments_app:p5_payments_local_only@127.0.0.1:5455/p5_payments")
os.environ.setdefault("INVENTORY_DATABASE_URL", "postgresql+psycopg://p5_inventory_app:p5_inventory_local_only@127.0.0.1:5455/p5_inventory")

from app import core
from app.contracts import OrderCreated, PaymentSucceeded
from app.workers import replay_dlq


@pytest.fixture(autouse=True)
def clean_state() -> None:
    with core.orders_engine.begin() as conn:
        conn.execute(text("TRUNCATE outbox,orders CASCADE"))
    with core.payments_engine.begin() as conn:
        conn.execute(text("TRUNCATE outbox,refunds,payments,processed_events CASCADE"))
    with core.inventory_engine.begin() as conn:
        conn.execute(text("TRUNCATE outbox,reservations,stock,processed_events CASCADE"))
        conn.execute(text("INSERT INTO stock(sku,available) VALUES ('SKU-1',5)"))


def test_m1_contract_rejects_unknown_field_and_invalid_quantity() -> None:
    payload = {"event_id": str(uuid4()), "event_type": "OrderCreated", "order_id": str(uuid4()),
               "customer_id": str(uuid4()), "amount_cents": 2500, "sku": "SKU-1", "quantity": 1}
    assert OrderCreated.model_validate(payload).event_type == "OrderCreated"
    with pytest.raises(ValueError):
        OrderCreated.model_validate({**payload, "quantity": 0})
    with pytest.raises(ValueError):
        OrderCreated.model_validate({**payload, "unexpected": "schema-drift"})
    paid = {"event_id": str(uuid4()), "event_type": "PaymentSucceeded", "order_id": str(uuid4()),
            "amount_cents": 2500, "sku": "SKU-1", "quantity": 1}
    assert PaymentSucceeded.model_validate(paid).sku == "SKU-1"
    with pytest.raises(ValueError):
        PaymentSucceeded.model_validate({**paid, "unexpected": "schema-drift"})


def test_m2_order_and_outbox_are_atomic_and_relay_recovers() -> None:
    order_id = core.create_order(uuid4(), 2500, "SKU-1", 1, "idempotency-001")
    deliveries: list[dict] = []
    def failed_publisher(topic: str, payload: dict) -> None:
        raise RuntimeError("simulated broker outage")
    with pytest.raises(RuntimeError, match="simulated broker outage"):
        core.relay_once(core.orders_engine, failed_publisher)
    with core.orders_engine.connect() as conn:
        pending = conn.execute(text("SELECT count(*) FROM outbox WHERE published_at IS NULL")).scalar_one()
    assert pending == 1
    def publisher(topic: str, payload: dict) -> None:
        deliveries.append(payload)
    assert core.relay_once(core.orders_engine, publisher) == 1
    assert len(deliveries) == 1
    assert core.relay_once(core.orders_engine, publisher) == 0
    # A retry with the same idempotency key returns the original order and never adds a second event.
    assert core.create_order(uuid4(), 2500, "SKU-1", 1, "idempotency-001") == order_id


def test_m3_duplicate_delivery_charges_and_reserves_once() -> None:
    order_id = core.create_order(uuid4(), 2500, "SKU-1", 2, "idempotency-002")
    with core.orders_engine.connect() as conn:
        payload = conn.execute(text("SELECT payload FROM outbox WHERE payload->>'order_id'=:id"),
                               {"id": str(order_id)}).scalar_one()
    event = payload if isinstance(payload, dict) else __import__("json").loads(payload)
    paid = core.charge_payment(event)
    assert core.charge_payment(event)["event_type"] == "PaymentSucceeded"
    reserved = core.reserve_stock(paid | {"sku": "SKU-1", "quantity": 2})
    core.reserve_stock(paid | {"sku": "SKU-1", "quantity": 2})
    with core.payments_engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM payments WHERE order_id=:id"), {"id": order_id}).scalar_one() == 1
    with core.inventory_engine.connect() as conn:
        assert conn.execute(text("SELECT available FROM stock WHERE sku='SKU-1'")).scalar_one() == 3
        assert conn.execute(text("SELECT count(*) FROM reservations WHERE order_id=:id"), {"id": order_id}).scalar_one() == 1
    assert reserved["event_type"] == "StockReserved"


def test_m4_out_of_stock_compensates_once_and_cancels() -> None:
    order_id = core.create_order(uuid4(), 2500, "SKU-1", 9, "idempotency-003")
    with core.orders_engine.connect() as conn:
        event = conn.execute(text("SELECT payload FROM outbox WHERE payload->>'order_id'=:id"),
                             {"id": str(order_id)}).scalar_one()
    event = event if isinstance(event, dict) else __import__("json").loads(event)
    paid = core.charge_payment(event)
    result = core.reserve_stock(paid | {"sku": "SKU-1", "quantity": 9})
    assert result["event_type"] == "OutOfStock"
    core.apply_saga_result({"event_type": "PaymentSucceeded", "order_id": str(order_id)})
    core.apply_saga_result(result)
    with core.orders_engine.connect() as conn:
        refund_event = conn.execute(text("SELECT payload FROM outbox WHERE topic='RefundRequested'")).scalar_one()
    refund_event = refund_event if isinstance(refund_event, dict) else __import__("json").loads(refund_event)
    refunded = core.refund_payment(refund_event)
    core.refund_payment(refund_event)
    core.apply_saga_result(refunded)
    with core.payments_engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM refunds WHERE order_id=:id"), {"id": order_id}).scalar_one() == 1
    with core.orders_engine.connect() as conn:
        assert conn.execute(text("SELECT status FROM orders WHERE id=:id"), {"id": order_id}).scalar_one() == "cancelled"


def test_m5_rabbitmq_persistent_event_delivery() -> None:
    connection = pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))
    channel = connection.channel()
    channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    queue = channel.queue_declare(queue="", exclusive=True, auto_delete=True).method.queue
    channel.queue_bind(queue=queue, exchange="p5.events", routing_key="OrderCreated")
    payload = {"event_id": str(uuid4()), "event_type": "OrderCreated",
               "order_id": str(uuid4()), "customer_id": str(uuid4()),
               "amount_cents": 1999, "sku": "SKU-1", "quantity": 1,
               "traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"}
    try:
        core.rabbit_publish("OrderCreated", payload)
        method, properties, body = channel.basic_get(queue=queue, auto_ack=False)
        assert method is not None
        assert properties is not None
        assert properties.delivery_mode == 2
        assert properties.headers["traceparent"] == payload["traceparent"]
        assert json.loads(body) == payload
        channel.basic_ack(method.delivery_tag)
    finally:
        connection.close()

def test_m5_poison_message_isolated_and_operator_replay_clears_dlq() -> None:
    connection = pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))
    channel = connection.channel()
    channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    channel.exchange_declare(exchange="p5.dlx", exchange_type="direct", durable=True)
    channel.queue_declare(queue="p5.dlq", durable=True)
    channel.queue_bind(queue="p5.dlq", exchange="p5.dlx", routing_key="p5.dlq")
    channel.queue_purge("p5.dlq")
    queue = f"p5.poison.{uuid4()}"
    channel.queue_declare(queue=queue, durable=True, arguments={
        "x-dead-letter-exchange": "p5.dlx",
        "x-dead-letter-routing-key": "p5.dlq",
    })
    channel.queue_bind(queue=queue, exchange="p5.events", routing_key="OrderCreated")
    try:
        poison = b'{"event_type":"OrderCreated","event_id":"not-a-uuid"}'
        channel.basic_publish(exchange="p5.events", routing_key="OrderCreated", body=poison,
                              properties=pika.BasicProperties(delivery_mode=2))
        method, _, body = channel.basic_get(queue=queue, auto_ack=False)
        assert method is not None and body == poison
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

        # RabbitMQ performs dead-letter routing asynchronously; poll with a bounded
        # deadline rather than assuming the DLX queue is populated in the next frame.
        deadline = time.monotonic() + 3
        dead = None
        dead_body = None
        while time.monotonic() < deadline:
            dead, _, dead_body = channel.basic_get(queue="p5.dlq", auto_ack=False)
            if dead is not None:
                break
            time.sleep(0.05)
        assert dead is not None and dead_body == poison
        channel.basic_ack(dead.delivery_tag)

        valid = {"event_id": str(uuid4()), "event_type": "OrderCreated",
                 "order_id": str(uuid4()), "customer_id": str(uuid4()),
                 "amount_cents": 1999, "sku": "SKU-1", "quantity": 1}
        channel.basic_publish(exchange="p5.events", routing_key="OrderCreated",
                              body=json.dumps(valid).encode(),
                              properties=pika.BasicProperties(delivery_mode=2))
        healthy, _, healthy_body = channel.basic_get(queue=queue, auto_ack=False)
        assert healthy is not None and json.loads(healthy_body) == valid
        channel.basic_ack(healthy.delivery_tag)

        # Operator fixes the contract payload and places the corrected event back in the DLQ.
        channel.basic_publish(exchange="", routing_key="p5.dlq", body=json.dumps(valid).encode(),
                              properties=pika.BasicProperties(delivery_mode=2,
                                                              content_type="application/json"))
        assert replay_dlq(limit=1) == 1
        replayed, _, replayed_body = channel.basic_get(queue=queue, auto_ack=False)
        assert replayed is not None
        assert json.loads(replayed_body)["event_id"] == valid["event_id"]
        channel.basic_ack(replayed.delivery_tag)
    finally:
        channel.queue_purge("p5.dlq")
        channel.queue_delete(queue=queue)
        connection.close()



def test_m2_concurrent_retries_claim_one_order_and_one_outbox_event() -> None:
    key = "concurrent-idempotency-key"
    customer_ids = [uuid4() for _ in range(8)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        order_ids = list(pool.map(
            lambda customer_id: core.create_order(customer_id, 2500, "SKU-1", 1, key),
            customer_ids,
        ))

    assert len(set(order_ids)) == 1
    with core.orders_engine.connect() as conn:
        assert conn.execute(
            text("SELECT count(*) FROM orders WHERE idempotency_key=:key"), {"key": key}
        ).scalar_one() == 1
        assert conn.execute(
            text("""SELECT count(*) FROM outbox
                WHERE topic='OrderCreated' AND payload->>'order_id'=:order_id"""),
            {"order_id": str(order_ids[0])},
        ).scalar_one() == 1



def test_m2_crash_after_broker_confirm_redelivers_same_event_safely() -> None:
    connection = pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))
    channel = connection.channel()
    channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    queue = f"p5.crash-window.{uuid4()}"
    channel.queue_declare(queue=queue, durable=True, auto_delete=True)
    channel.queue_bind(queue=queue, exchange="p5.events", routing_key="OrderCreated")
    try:
        core.create_order(uuid4(), 4200, "SKU-1", 1, "crash-after-confirm")

        def publish_then_crash(topic: str, payload: dict) -> None:
            core.rabbit_publish(topic, payload)
            raise RuntimeError("simulated relay crash after broker confirmation")

        with pytest.raises(RuntimeError, match="after broker confirmation"):
            core.relay_once(core.orders_engine, publish_then_crash)

        with core.orders_engine.connect() as conn:
            assert conn.execute(text(
                "SELECT count(*) FROM outbox WHERE topic='OrderCreated' AND published_at IS NULL"
            )).scalar_one() == 1

        assert core.relay_once(core.orders_engine, core.rabbit_publish) == 1

        deliveries: list[dict] = []
        for _ in range(2):
            method, _, body = channel.basic_get(queue=queue, auto_ack=False)
            assert method is not None
            deliveries.append(json.loads(body))
            channel.basic_ack(method.delivery_tag)

        assert len(deliveries) == 2
        assert deliveries[0]["event_id"] == deliveries[1]["event_id"]
        core.charge_payment(deliveries[0])
        core.charge_payment(deliveries[1])

        order_id = deliveries[0]["order_id"]
        with core.payments_engine.connect() as conn:
            assert conn.execute(
                text("SELECT count(*) FROM payments WHERE order_id=:id"), {"id": order_id}
            ).scalar_one() == 1
            assert conn.execute(
                text("""SELECT count(*) FROM processed_events
                    WHERE consumer='payments.order-created' AND event_id=:event"""),
                {"event": deliveries[0]["event_id"]},
            ).scalar_one() == 1
    finally:
        channel.queue_delete(queue=queue)
        connection.close()



def test_m6_consumer_restart_after_effect_before_ack_does_not_double_charge() -> None:
    queue = f"p5.consumer-restart.{uuid4()}"
    setup = pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))
    setup_channel = setup.channel()
    setup_channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    setup_channel.queue_declare(queue=queue, durable=True, auto_delete=True)
    setup_channel.queue_bind(queue=queue, exchange="p5.events", routing_key="OrderCreated")
    try:
        core.create_order(uuid4(), 5100, "SKU-1", 1, "consumer-restart-key")
        assert core.relay_orders_once() == 1

        first_connection = pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))
        first_channel = first_connection.channel()
        first_method, _, first_body = first_channel.basic_get(queue=queue, auto_ack=False)
        assert first_method is not None
        event = json.loads(first_body)

        # Simulate a worker that commits its DB effect and dies before ACK.
        core.charge_payment(event)
        first_connection.close()

        restarted = pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))
        restarted_channel = restarted.channel()
        try:
            redelivered, _, redelivered_body = restarted_channel.basic_get(
                queue=queue, auto_ack=False
            )
            assert redelivered is not None
            assert redelivered.redelivered is True
            replay = json.loads(redelivered_body)
            assert replay["event_id"] == event["event_id"]
            core.charge_payment(replay)
            restarted_channel.basic_ack(redelivered.delivery_tag)

            with core.payments_engine.connect() as conn:
                assert conn.execute(
                    text("SELECT count(*) FROM payments WHERE order_id=:id"),
                    {"id": event["order_id"]},
                ).scalar_one() == 1
                assert conn.execute(
                    text("""SELECT count(*) FROM processed_events
                        WHERE consumer='payments.order-created' AND event_id=:event"""),
                    {"event": event["event_id"]},
                ).scalar_one() == 1
        finally:
            restarted.close()
    finally:
        setup_channel.queue_delete(queue=queue)
        setup.close()
