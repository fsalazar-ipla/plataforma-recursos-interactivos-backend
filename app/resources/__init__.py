"""API pública del módulo: lo único que otros módulos pueden importar."""

from app.resources.dependencies import get_resource_service
from app.resources.models import Resource, ResourceNotFound
from app.resources.service import ResourceService

__all__ = ["Resource", "ResourceNotFound", "ResourceService", "get_resource_service"]
