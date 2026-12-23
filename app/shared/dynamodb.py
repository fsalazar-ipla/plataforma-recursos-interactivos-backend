from app.shared.config import settings


class BaseMeta:
    """Conexión común; el Meta de cada modelo PynamoDB hereda de esta clase."""

    region = settings.aws_region
    host = settings.dynamodb_host or None
    billing_mode = "PAY_PER_REQUEST"
    if settings.dynamodb_host:
        # El servidor local exige credenciales, pero no las comprueba.
        aws_access_key_id = "local"
        aws_secret_access_key = "local"


def table_name(name: str) -> str:
    return f"{settings.dynamodb_table_prefix}{name}"
