from __future__ import annotations

from uuid import UUID

from fastapi import FastAPI, Header, HTTPException
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core import create_order, orders_engine

app = FastAPI(title="P5 Orders API", version="0.1.0")
FastAPIInstrumentor.instrument_app(app)


class OrderIn(BaseModel):
    customer_id: UUID
    amount_cents: int = Field(gt=0)
    sku: str = Field(min_length=1, max_length=80)
    quantity: int = Field(gt=0)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/orders", status_code=202)
def place_order(payload: OrderIn, idempotency_key: str = Header(alias="Idempotency-Key")) -> dict[str, str]:
    if not idempotency_key or len(idempotency_key) > 128:
        raise HTTPException(422, "A bounded Idempotency-Key is required")
    order_id = create_order(payload.customer_id, payload.amount_cents, payload.sku,
                            payload.quantity, idempotency_key)
    trace.get_current_span().set_attribute("p5.order_id", str(order_id))
    return {"order_id": str(order_id), "status": "pending"}


@app.get("/api/v1/orders/{order_id}")
def get_order(order_id: UUID) -> dict[str, str | int]:
    with orders_engine.connect() as conn:
        row = conn.execute(text("SELECT id,status,total_cents FROM orders WHERE id=:id"),
                           {"id": order_id}).mappings().first()
    if row is None:
        raise HTTPException(404, "Order not found")
    return {"order_id": str(row["id"]), "status": row["status"], "total_cents": row["total_cents"]}
