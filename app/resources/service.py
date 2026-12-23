from datetime import UTC, datetime
from uuid import uuid4

from app.resources.models import Resource, ResourceNotFound, ResourcePage
from app.resources.repository import ResourceRepository


class ResourceService:
    def __init__(self, repository: ResourceRepository) -> None:
        self._repository = repository

    def create(self, course_id: str, title: str) -> Resource:
        resource = Resource(
            id=str(uuid4()),
            course_id=course_id,
            title=title,
            created_at=datetime.now(UTC),
        )
        self._repository.add(resource)
        return resource

    def get(self, resource_id: str) -> Resource:
        resource = self._repository.get(resource_id)
        if resource is None:
            raise ResourceNotFound(resource_id)
        return resource

    def list_by_course(self, course_id: str, limit: int, cursor: str | None) -> ResourcePage:
        return self._repository.list_by_course(course_id, limit, cursor)
