"""Pydantic schemas for Comment model."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CommentBase(BaseModel):
    content: str


class CommentCreate(CommentBase):
    pass


class CommentRead(CommentBase):
    id: UUID
    task_id: UUID
    author_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
