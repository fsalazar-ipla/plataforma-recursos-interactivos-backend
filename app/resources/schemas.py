from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResourceCreate(BaseModel):
    course_id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=200)


class ResourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: str
    title: str
    created_at: datetime


class ResourcePageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[ResourceRead]
    next_cursor: str | None
