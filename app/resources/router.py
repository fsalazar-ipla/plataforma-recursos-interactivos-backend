from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.resources.dependencies import get_resource_service
from app.resources.models import Resource, ResourceNotFound, ResourcePage
from app.resources.schemas import ResourceCreate, ResourcePageRead, ResourceRead
from app.resources.service import ResourceService

router = APIRouter(prefix="/resources", tags=["resources"])

Service = Annotated[ResourceService, Depends(get_resource_service)]


@router.post("", response_model=ResourceRead, status_code=status.HTTP_201_CREATED)
def create_resource(data: ResourceCreate, service: Service) -> Resource:
    return service.create(data.course_id, data.title)


@router.get("", response_model=ResourcePageRead)
def list_resources(
    course_id: Annotated[str, Query(min_length=1, max_length=100)],
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: str | None = None,
) -> ResourcePage:
    return service.list_by_course(course_id, limit, cursor)


@router.get("/{resource_id}", response_model=ResourceRead)
def get_resource(resource_id: str, service: Service) -> Resource:
    try:
        return service.get(resource_id)
    except ResourceNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Recurso no encontrado") from error
