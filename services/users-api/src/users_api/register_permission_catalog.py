"""Registro do catalogo de permissoes de Usuarios no proprio Servico de Usuarios.

Uso: `python -m users_api.register_permission_catalog`. Comando de implantacao (ADR-007,
ADR-030, TASK-USER-014): registra o `PERMISSION_CATALOG` completo pelo mesmo caso de uso
de `registerPermissionCatalog` (`PUT /permission-catalogs/users`), direto no banco do
servico, sem passar pela rota HTTP. Por isso roda logo depois das migrations, antes de o
users-api atender. O efeito e o da operacao: inclui as permissoes novas, descontinua as
ausentes e, nesse caso, so conclui depois que a Auth API confirma a invalidacao de todo o
cache de autorizacao; todo registro gera evento de auditoria (ADR-008).

Repetir com o mesmo catalogo nao muda nada e nao chama a invalidacao. Termina com codigo
de saida 1 quando o registro falha.

PENDENTE: incluir permissoes nao invalida o cache do `admin` (ADR-030, "Invalidacao do
cache de autorizacao"); a revisao do ADR-030 esta em rascunho. Veja o README do servico.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import Any

import httpx
from sqlalchemy.exc import SQLAlchemyError
from sura_common.logging import build_log_record
from sura_common.tracing import generate_correlation_id

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidCatalogError,
)
from users_api.application.permission_catalog_service import PermissionCatalogService
from users_api.domain.authorization import CatalogChange
from users_api.domain.permissions import CATALOG_SERVICE, PERMISSION_CATALOG
from users_api.infrastructure.audit_trail import (
    SERVICE_NAME,
    StructuredLogAuditTrail,
    _json_stdout_logger,
)
from users_api.infrastructure.auth_api_cache_invalidator import (
    AuthApiAuthorizationCacheInvalidator,
)
from users_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.settings import UsersSettings, load_users_settings

LOGGER_NAME = "users_api.permission_catalog"


def build_service(settings: UsersSettings) -> PermissionCatalogService:
    """Monta o caso de uso com os mesmos adaptadores da rota `registerPermissionCatalog`."""

    factory = create_session_factory(create_database_engine(settings.database_url))
    invalidator = AuthApiAuthorizationCacheInvalidator(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
    )

    return PermissionCatalogService(
        PostgresAuthorizationRepository(factory),
        invalidator,
        StructuredLogAuditTrail(env=settings.sura_env),
    )


def main(
    settings: UsersSettings | None = None,
    service_factory: Callable[[UsersSettings], PermissionCatalogService] = build_service,
) -> int:
    logger = _json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    env = settings.sura_env if settings is not None else "unknown"

    try:
        settings = settings or load_users_settings()
        env = settings.sura_env
        change = service_factory(settings).register(
            CATALOG_SERVICE, PERMISSION_CATALOG, correlation_id
        )
    except (
        AuthorizationCacheUnavailableError,
        InvalidCatalogError,
        SQLAlchemyError,
        ValueError,
    ) as exc:
        # So o nome da excecao: a mensagem do banco pode trazer a URL de conexao.
        logger.error(
            _record(
                env,
                "ERROR",
                "Falha no registro do catalogo de permissoes",
                correlation_id,
                reason=type(exc).__name__,
            )
        )
        return 1

    logger.info(
        _record(
            env, "INFO", "Catalogo de permissoes registrado", correlation_id, **_summary(change)
        )
    )
    return 0


def _summary(change: CatalogChange) -> dict[str, Any]:
    return {
        "registered": change.registered,
        "included": list(change.included),
        "discontinued": list(change.discontinued),
    }


def _record(env: str, level: str, message: str, correlation_id: str, **fields: Any) -> str:
    record = build_log_record(
        level=level,
        service=SERVICE_NAME,
        env=env,
        message=message,
        eventType="permission_catalog_registration",
        catalogService=CATALOG_SERVICE,
        permissionsCount=len(PERMISSION_CATALOG),
        correlationId=correlation_id,
        **fields,
    )
    return json.dumps(record, ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main())
