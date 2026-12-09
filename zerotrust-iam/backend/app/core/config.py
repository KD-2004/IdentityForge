"""ZeroTrust IAM configuration settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "zerotrust-iam"
    environment: str = "development"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "identityforge"
    postgres_password: str = "NexoraPostgres2026!"
    postgres_db: str = "identityforge"
    database_url: str | None = None

    keycloak_url: str = "http://localhost:8081"
    keycloak_public_url: str = "http://localhost:8081"
    keycloak_realm: str = "nexora"
    keycloak_admin: str = "admin"
    keycloak_admin_password: str = "NexoraKeycloak2026!"
    keycloak_oidc_client_id: str = "nexora-portal"
    keycloak_api_client_id: str = "nexora-business-api"
    keycloak_api_client_secret: str = "NexoraBusinessApiSecret2026!"
    keycloak_scim_token: str = "NexoraScimServiceToken2026!"

    ldap_url: str = "ldap://localhost:1389"
    ldap_bind_dn: str = "CN=Administrator,CN=Users,DC=corp,DC=nexora,DC=test"
    ldap_bind_password: str = "NexoraSambaAdmin2026!"
    nexora_base_dn: str = "DC=corp,DC=nexora,DC=test"

    opa_url: str = "http://localhost:8181"
    grafana_url: str = "http://localhost:3030"
    nextcloud_url: str = "http://localhost:8084"
    glpi_url: str = "http://localhost:8082"

    identityforge_jwt_secret: str = "NexoraLocalJwtSigningKey_MustBeAtLeast32BytesLong!"
    identityforge_webhook_secret: str = "NexoraInterServiceWebhookHmacSecret_2026!"

    expected_issuer: str = "https://sso.nexora.test/realms/nexora"
    expected_audience: str = "nexora-business-api"

    @property
    def accepted_issuers(self) -> set[str]:
        realm = self.keycloak_realm
        kc_base = self.keycloak_url.rstrip("/")
        return {
            self.expected_issuer.rstrip("/"),
            f"{kc_base}/realms/{realm}",
            f"http://localhost:8081/realms/{realm}",
            f"http://127.0.0.1:8081/realms/{realm}",
            f"http://keycloak:8080/realms/{realm}",
            f"https://sso.nexora.test/realms/{realm}",
        }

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
        return REPO_ROOT / "shared"


@lru_cache
def get_settings() -> Settings:
    return Settings()
