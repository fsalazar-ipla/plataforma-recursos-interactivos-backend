"""Crea las tablas en el servidor DynamoDB local. No funciona contra AWS.

Uso:  python -m scripts.create_local_tables
"""

import sys

from app.resources.dynamodb import ResourceItem
from app.shared.config import settings

MODELS = [ResourceItem]


def main() -> int:
    if not settings.dynamodb_host:
        print("Define DYNAMODB_HOST en .env: este script es solo para desarrollo local.")
        return 1
    for model in MODELS:
        if model.exists():
            print(f"Ya existe: {model.Meta.table_name}")
        else:
            model.create_table(wait=True)
            print(f"Creada: {model.Meta.table_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
