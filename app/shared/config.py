from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración leída de variables de entorno o de .env (ver .env.example)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    aws_region: str = "us-east-1"
    dynamodb_host: str = ""  # vacío: AWS; con valor: servidor local
    dynamodb_table_prefix: str = "dev-"


settings = Settings()
