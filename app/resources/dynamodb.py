import base64
import json
from collections.abc import Iterator
from contextlib import contextmanager

from pynamodb.attributes import UnicodeAttribute, UTCDateTimeAttribute
from pynamodb.exceptions import PynamoDBException
from pynamodb.indexes import AllProjection, GlobalSecondaryIndex
from pynamodb.models import Model

from app.resources.models import Resource, ResourcePage
from app.shared.dynamodb import BaseMeta, table_name
from app.shared.errors import DatabaseUnavailable, InvalidCursor


class CourseIndex(GlobalSecondaryIndex):
    class Meta:
        index_name = "course-created-index"
        projection = AllProjection()

    course_id = UnicodeAttribute(hash_key=True)
    created_at = UTCDateTimeAttribute(range_key=True)


class ResourceItem(Model):
    class Meta(BaseMeta):
        table_name = table_name("resources")

    id = UnicodeAttribute(hash_key=True)
    course_id = UnicodeAttribute()
    title = UnicodeAttribute()
    created_at = UTCDateTimeAttribute()
    course_index = CourseIndex()


class DynamoResourceRepository:
    def add(self, resource: Resource) -> None:
        item = ResourceItem(
            id=resource.id,
            course_id=resource.course_id,
            title=resource.title,
            created_at=resource.created_at,
        )
        with _translate_errors():
            item.save()

    def get(self, resource_id: str) -> Resource | None:
        with _translate_errors():
            try:
                return _to_entity(ResourceItem.get(resource_id))
            except ResourceItem.DoesNotExist:
                return None

    def list_by_course(self, course_id: str, limit: int, cursor: str | None) -> ResourcePage:
        start_key = _decode_cursor(cursor, course_id) if cursor else None
        with _translate_errors():
            results = ResourceItem.course_index.query(
                course_id,
                scan_index_forward=False,
                limit=limit,
                last_evaluated_key=start_key,
            )
            items = [_to_entity(item) for item in results]
            last_key = results.last_evaluated_key
        return ResourcePage(items, _encode_cursor(last_key) if last_key else None)


@contextmanager
def _translate_errors() -> Iterator[None]:
    try:
        yield
    except PynamoDBException as error:
        raise DatabaseUnavailable from error


def _to_entity(item: ResourceItem) -> Resource:
    return Resource(
        id=item.id,
        course_id=item.course_id,
        title=item.title,
        created_at=item.created_at,
    )


def _encode_cursor(key: dict) -> str:
    position = [key["id"]["S"], key["created_at"]["S"]]
    return base64.urlsafe_b64encode(json.dumps(position).encode()).decode()


def _decode_cursor(cursor: str, course_id: str) -> dict:
    try:
        resource_id, created_at = json.loads(base64.urlsafe_b64decode(cursor))
    except (ValueError, TypeError) as error:
        raise InvalidCursor from error
    if not all(isinstance(value, str) and value for value in (resource_id, created_at)):
        raise InvalidCursor
    return {
        "id": {"S": resource_id},
        "course_id": {"S": course_id},
        "created_at": {"S": created_at},
    }
