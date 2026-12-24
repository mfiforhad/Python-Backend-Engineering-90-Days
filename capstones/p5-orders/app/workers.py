from __future__ import annotations

import json
import logging
import os
import sys
import time
from collections.abc import Callable
from typing import Any

import pika
from opentelemetry import trace
from opentelemetry.propagate import extract
from prometheus_client import Counter, Histogram, start_http_server
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app import core
from app.contracts import (
    OrderCreated,
    OutOfStock,
    PaymentSucceeded,
    Refunded,
    RefundRequested,
    StockReserved,
)

logger = logging.getLogger(__name__)

CONSUMER_MESSAGES = Counter(
    "p5_consumer_messages_total",
    "Messages handled by P5 consumers",
    ["consumer", "event_type", "outcome"],
)
CONSUMER_DURATION = Histogram(
    "p5_consumer_message_duration_seconds",
    "P5 consumer message processing duration",
    ["consumer", "event_type"],
)

CONTRACTS = {
    "OrderCreated": OrderCreated,
    "PaymentSucceeded": PaymentSucceeded,
    "StockReserved": StockReserved,
    "OutOfStock": OutOfStock,
    "RefundRequested": RefundRequested,
    "Refunded": Refunded,
}


def _connection() -> pika.BlockingConnection:
    return pika.BlockingConnection(pika.URLParameters(core.RABBITMQ_URL))


def consume(queue: str, topics: list[str], handler: Callable[[dict[str, Any]], None]) -> None:
    connection = _connection()
    channel = connection.channel()
    channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    channel.exchange_declare(exchange="p5.dlx", exchange_type="direct", durable=True)
    channel.queue_declare(queue="p5.dlq", durable=True)
    channel.queue_bind(queue="p5.dlq", exchange="p5.dlx", routing_key="p5.dlq")
    channel.queue_declare(queue=queue, durable=True, arguments={
        "x-dead-letter-exchange": "p5.dlx",
        "x-dead-letter-routing-key": "p5.dlq",
    })
    for topic in topics:
        channel.queue_bind(queue=queue, exchange="p5.events", routing_key=topic)
    channel.basic_qos(prefetch_count=10)

    def callback(ch: Any, method: Any, properties: Any, body: bytes) -> None:
        started = time.perf_counter()
        event_label = "invalid"
        outcome = "error"
        try:
            payload = json.loads(body)
            event_type = payload["event_type"]
            event_label = event_type if event_type in CONTRACTS else "invalid"
            CONTRACTS[event_type].model_validate(payload)
            carrier = dict(properties.headers or {}) if properties and properties.headers else {}
            if "traceparent" not in carrier and payload.get("traceparent"):
                carrier["traceparent"] = payload["traceparent"]
            parent_context = extract(carrier)
            with trace.get_tracer("p5-workers").start_as_current_span(
                queue + "." + event_type, context=parent_context
            ) as span:
                span.set_attribute("p5.order_id", str(payload.get("order_id", "")))
                span.set_attribute("p5.event_id", str(payload.get("event_id", "")))
                span.set_attribute("p5.event_type", event_type)
                handler(payload)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, ValidationError):
            # Malformed/schema-drift messages are isolated in the DLQ.
            outcome = "dead_lettered"
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        except (SQLAlchemyError, pika.exceptions.AMQPError, OSError, TimeoutError):
            # Transient DB/broker failures are retried; the inbox/outbox make retries safe.
            outcome = "retry"
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        else:
            ch.basic_ack(delivery_tag=method.delivery_tag)
            outcome = "acked"
        finally:
            CONSUMER_MESSAGES.labels(queue, event_label, outcome).inc()
            CONSUMER_DURATION.labels(queue, event_label).observe(time.perf_counter() - started)

    channel.basic_consume(queue=queue, on_message_callback=callback, auto_ack=False)
    try:
        channel.start_consuming()
    finally:
        if connection.is_open:
            connection.close()


def payment_handler(event: dict[str, Any]) -> None:
    if event["event_type"] == "OrderCreated":
        core.charge_payment(event)
    elif event["event_type"] == "RefundRequested":
        core.refund_payment(event)


def inventory_handler(event: dict[str, Any]) -> None:
    core.reserve_stock(event)


def orders_handler(event: dict[str, Any]) -> None:
    core.apply_saga_result(event)


def relay_forever() -> None:
    while True:
        try:
            sent = core.relay_orders_once() + core.relay_payments_once() + core.relay_inventory_once()
        except Exception:
            logger.exception("Outbox relay failed; pending rows will be retried")
            time.sleep(1)
            continue
        if sent == 0:
            time.sleep(0.25)


def replay_dlq(limit: int = 100) -> int:
    connection = _connection()
    channel = connection.channel()
    channel.exchange_declare(exchange="p5.events", exchange_type="topic", durable=True)
    channel.confirm_delivery()
    channel.queue_declare(queue="p5.dlq", durable=True)
    replayed = 0
    try:
        for _ in range(limit):
            method, _, body = channel.basic_get(queue="p5.dlq", auto_ack=False)
            if method is None:
                break
            try:
                payload = json.loads(body)
                event_type = payload["event_type"]
                CONTRACTS[event_type].model_validate(payload)
                channel.basic_publish(
                    exchange="p5.events", routing_key=event_type, body=json.dumps(payload),
                    properties=pika.BasicProperties(delivery_mode=2, content_type="application/json",
                                                    message_id=payload["event_id"]),
                )
            except (json.JSONDecodeError, KeyError, TypeError, ValueError, ValidationError):
                # Leave malformed messages in the DLQ for operator inspection/fix.
                channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                break
            channel.basic_ack(delivery_tag=method.delivery_tag)
            replayed += 1
    finally:
        connection.close()
    return replayed


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command in {"payments", "inventory", "orders"}:
        ports = {"payments": 9465, "inventory": 9466, "orders": 9467}
        start_http_server(
            int(os.getenv("P5_METRICS_PORT", str(ports[command]))),
            addr=os.getenv("P5_METRICS_ADDR", "127.0.0.1"),
        )
        if command == "payments":
            consume("p5.payments", ["OrderCreated", "RefundRequested"], payment_handler)
        elif command == "inventory":
            consume("p5.inventory", ["PaymentSucceeded"], inventory_handler)
        else:
            consume("p5.orders", ["PaymentSucceeded", "StockReserved", "OutOfStock", "Refunded"], orders_handler)
    elif command == "relay":
        relay_forever()
    elif command == "replay-dlq":
        print(f"replayed={replay_dlq()}")
    else:
        raise SystemExit("Usage: python -m app.workers {payments|inventory|orders|relay|replay-dlq}")
