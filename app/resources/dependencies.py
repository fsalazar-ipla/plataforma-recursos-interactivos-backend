from app.resources.dynamodb import DynamoResourceRepository
from app.resources.service import ResourceService


def get_resource_service() -> ResourceService:
    return ResourceService(DynamoResourceRepository())
