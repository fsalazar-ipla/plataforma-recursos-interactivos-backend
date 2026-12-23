from typing import Protocol

from app.resources.models import Resource, ResourcePage


class ResourceRepository(Protocol):
    def add(self, resource: Resource) -> None: ...

    def get(self, resource_id: str) -> Resource | None: ...

    def list_by_course(self, course_id: str, limit: int, cursor: str | None) -> ResourcePage:
        """Del más reciente al más antiguo. Lanza InvalidCursor si el cursor no sirve."""
        ...
