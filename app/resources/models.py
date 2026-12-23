from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Resource:
    id: str
    course_id: str
    title: str
    created_at: datetime


@dataclass(frozen=True)
class ResourcePage:
    items: list[Resource]
    next_cursor: str | None


class ResourceNotFound(Exception):
    pass
