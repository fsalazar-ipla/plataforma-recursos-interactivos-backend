import os

# Antes de importar la app: ninguna prueba debe llegar a AWS ni usar el .env local.
os.environ.update(
    AWS_ACCESS_KEY_ID="test",
    AWS_SECRET_ACCESS_KEY="test",
    AWS_REGION="us-east-1",
    DYNAMODB_HOST="",
    DYNAMODB_TABLE_PREFIX="test-",
)

import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

from app.resources.dynamodb import ResourceItem
from main import app


@pytest.fixture
def client():
    with mock_aws():
        ResourceItem.create_table(wait=True)
        yield TestClient(app)


@pytest.fixture
def client_without_tables():
    with mock_aws():
        yield TestClient(app)
