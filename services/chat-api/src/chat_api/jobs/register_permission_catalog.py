"""Registro do catalogo de permissoes do Chat no Servico de Usuarios.

Uso: `python -m chat_api.jobs.register_permission_catalog`. Comando de implantacao (ADR-007
e ADR-030; pesquisa da SPEC-022, R8): envia o `PERMISSION_CATALOG` completo a
`registerPermissionCatalog` (`PUT /permission-catalogs/chat`), em `USERS_API_BASE_URL`.
Repetir nao muda nada. Termina com codigo de saida 1 quando o registro falha.

Com `SERVICE_CLIENT_SECRET`, o pedido leva o token de servico do Chat para `usuarios` em
`Authorization` (ADR-031, T086); sem ele, so `local` e `test` aceitam o registro.

Todas as permissoes vao com `allowedScopes: []`: nenhuma permissao do Chat aceita escopo
(modelo de dados da SPEC-022, Permissoes registradas).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any

import httpx
from sura_common.logging import build_log_record
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError
from sura_common.tracing import CORRELATION_ID_HEADER, generate_correlation_id

from chat_api.domain.permissions import PERMISSION_CATALOG, PERMISSION_DESCRIPTIONS
from chat_api.infrastructure.clients.service_token import (
    USERS_AUDIENCE,
    build_service_token_provider,
)
from chat_api.infrastructure.json_logging import json_stdout_logger
from chat_api.settings import ChatSettings, load_chat_settings

CATALOG_SERVICE = "chat"
CATALOG_PATH = f"permission-catalogs/{CATALOG_SERVICE}"
LOGGER_NAME = "chat_api.permission_catalog"
SERVICE_NAME = "chat-api"


class CatalogRegistrationError(Exception):
    """O Servico de Usuarios nao confirmou o registro do catalogo."""

    def __init__(self, reason: str, status_code: int | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class CatalogRegistration:
    """Resposta de `registerPermissionCatalog`."""

    registered: int
    discontinued: tuple[str, ...]


def catalog_payload() -> dict[str, Any]:
    """Corpo `PermissionCatalogInput`: o catalogo completo, com descricao e sem escopo."""

    return {
        "permissions": [
            {
                "code": code,
                "description": PERMISSION_DESCRIPTIONS[code],
                "allowedScopes": [],
            }
            for code in PERMISSION_CATALOG
        ]
    }


def register_catalog(
    client: httpx.Client,
    correlation_id: str,
    max_retries: int = 1,
    service_tokens: ServiceTokenProvider | None = None,
) -> CatalogRegistration:
    """Envia o catalogo; o `PUT` e idempotente, entao a falha de rede ou 5xx e repetida."""

    headers = {CORRELATION_ID_HEADER: correlation_id}
    if service_tokens is not None:
        try:
            token = service_tokens.token_for(USERS_AUDIENCE, correlation_id)
        except ServiceTokenUnavailableError as exc:
            raise CatalogRegistrationError(
                "service_token_unavailable", status_code=exc.status_code
            ) from exc
        headers["Authorization"] = f"Bearer {token}"
    response: httpx.Response | None = None

    for attempt in range(max_retries + 1):
        try:
            response = client.put(CATALOG_PATH, json=catalog_payload(), headers=headers)
        except httpx.TransportError as exc:
            if attempt < max_retries:
                continue
            raise CatalogRegistrationError(type(exc).__name__) from exc

        if response.status_code >= 500 and attempt < max_retries:
            continue
        break

    assert response is not None
    if response.status_code != httpx.codes.OK:
        raise CatalogRegistrationError("http_status", status_code=response.status_code)

    try:
        data = response.json()["data"]
        registered = data["registered"]
        discontinued = data["discontinued"]
        if isinstance(registered, bool) or not isinstance(registered, int):
            raise TypeError("registered deve ser inteiro.")
        if not isinstance(discontinued, list) or not all(
            isinstance(code, str) for code in discontinued
        ):
            raise TypeError("discontinued deve ser uma lista de codigos.")
    except (ValueError, KeyError, TypeError) as exc:
        raise CatalogRegistrationError("invalid_response") from exc

    return CatalogRegistration(registered=registered, discontinued=tuple(discontinued))


def main(
    settings: ChatSettings | None = None,
    client: httpx.Client | None = None,
    service_tokens: ServiceTokenProvider | None = None,
) -> int:
    settings = settings or load_chat_settings()
    service_tokens = service_tokens or build_service_token_provider(settings)
    logger = json_stdout_logger(LOGGER_NAME)
    correlation_id = generate_correlation_id()
    http_client = client or httpx.Client(
        base_url=settings.users_api.base_url,
        timeout=settings.users_api.timeout_seconds,
    )

    try:
        registration = register_catalog(
            http_client,
            correlation_id,
            max_retries=settings.users_api.max_retries,
            service_tokens=service_tokens,
        )
    except CatalogRegistrationError as exc:
        logger.error(
            _record(
                settings,
                "ERROR",
                "Falha no registro do catalogo de permissoes",
                correlation_id,
                reason=exc.reason,
                statusCode=exc.status_code,
            )
        )
        return 1
    finally:
        if client is None:
            http_client.close()

    logger.info(
        _record(
            settings,
            "INFO",
            "Catalogo de permissoes registrado",
            correlation_id,
            registered=registration.registered,
            discontinued=list(registration.discontinued),
        )
    )
    return 0


def _record(
    settings: ChatSettings,
    level: str,
    message: str,
    correlation_id: str,
    **fields: Any,
) -> str:
    record = build_log_record(
        level=level,
        service=SERVICE_NAME,
        env=settings.sura_env,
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
