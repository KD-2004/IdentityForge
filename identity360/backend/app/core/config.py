"""Identity360 configuration settings loaded from environment or .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]
LOCAL_SHARED = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "identity360"
    environment: str = "development"

    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "identityforge"
    postgres_password: str = "NexoraPostgres2026!"
    postgres_db: str = "identityforge"
    database_url: str | None = None

    # Samba AD / LDAP
    ldap_url: str = "ldap://localhost:1389"
    ldap_bind_dn: str = "CN=Administrator,CN=Users,DC=corp,DC=nexora,DC=test"
    ldap_bind_password: str = "NexoraSambaAdmin2026!"
    nexora_base_dn: str = "DC=corp,DC=nexora,DC=test"

    # Evolveum midPoint
    midpoint_url: str = "http://localhost:8080/midpoint"
    midpoint_user: str = "administrator"
    midpoint_password: str = "NexoraIdG0v!2026"

    # GLPI REST API v2
    glpi_url: str = "http://localhost:8082"
    glpi_client_id: str = "nexora-glpi-client"
    glpi_client_secret: str = "NexoraGlpiClientSecret2026!"
    glpi_username: str = "glpi"
    glpi_password: str = "glpi"

    # Mailpit SMTP
    smtp_host: str = "localhost"
    smtp_port: int = 1025

    # Cross-service integration
    keycloak_url: str = "http://localhost:8081"
    keycloak_realm: str = "nexora"
    keycloak_scim_token: str = "NexoraScimServiceToken2026!"
    zerotrust_api_url: str = "http://localhost:8002"
    privilegeguard_api_url: str = "http://localhost:8003"

    # Auth & Webhooks
    identityforge_jwt_secret: str = "NexoraLocalJwtSigningKey_MustBeAtLeast32BytesLong!"
    identityforge_webhook_secret: str = "NexoraInterServiceWebhookHmacSecret_2026!"

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def shared_data_root(self) -> Path:
        if (REPO_ROOT / "shared").exists():
            return REPO_ROOT / "shared"
        return LOCAL_SHARED / "seed-data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
