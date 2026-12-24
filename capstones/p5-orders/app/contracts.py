from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EventBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: UUID
    order_id: UUID
    traceparent: str | None = None


class OrderCreated(EventBase):
    event_type: Literal["OrderCreated"] = "OrderCreated"
    customer_id: UUID
    amount_cents: int = Field(gt=0)
    sku: str = Field(min_length=1, max_length=80)
    quantity: int = Field(gt=0)


class PaymentSucceeded(EventBase):
    event_type: Literal["PaymentSucceeded"] = "PaymentSucceeded"
    amount_cents: int = Field(gt=0)
    sku: str = Field(min_length=1, max_length=80)
    quantity: int = Field(gt=0)


class StockReserved(EventBase):
    event_type: Literal["StockReserved"] = "StockReserved"
    sku: str
    quantity: int = Field(gt=0)


class OutOfStock(EventBase):
    event_type: Literal["OutOfStock"] = "OutOfStock"
    sku: str
    quantity: int = Field(gt=0)


class RefundRequested(EventBase):
    event_type: Literal["RefundRequested"] = "RefundRequested"
    amount_cents: int = Field(gt=0)


class Refunded(EventBase):
    event_type: Literal["Refunded"] = "Refunded"
    amount_cents: int = Field(gt=0)
