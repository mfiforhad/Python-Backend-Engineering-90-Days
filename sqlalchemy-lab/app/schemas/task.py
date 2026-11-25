"""Pydantic schemas for Task model.

> **Note:** These schemas are previewed here for demonstration.
> They are **used in Chapter 06 (FastAPI Fundamentals)** for request/response validation.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TaskBase(BaseModel):
    title: str | None = None
    description: str | None = None


class TaskCreate(TaskBase):
    title: str


class TaskUpdate(TaskBase):
    status: str | None = None


class TaskRead(TaskBase):
    id: UUID
    owner_id: UUID
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
