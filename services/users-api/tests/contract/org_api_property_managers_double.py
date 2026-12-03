"""Duble do org-api nas operacoes internas dos responsaveis de propriedade (SPEC-013, T050).

O cliente real (`OrgApiPropertyManagers`) fala com um `httpx.MockTransport` que responde
como `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` do contrato de
Estrutura Organizacional. As respostas sao roteirizadas por cenario: as regras do efeito
sao do org-api (pesquisa D6), e o Servico de Usuarios so orquestra e repassa (D5 e D9).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import httpx

from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_property_managers import (
    OrgApiPropertyManagers,
)

CHECK_PATH = "/api/v1/property-managers/user-changes/check"
APPLY_PREFIX = "/api/v1/property-managers/user-changes/"


@dataclass(frozen=True)
class Call:
    operation: str
    operation_id: str | None
    body: dict[str, Any]
    headers: dict[str, str]


@dataclass
class OrgApiDouble:
    # Respostas em ordem; sem resposta roteirizada, o efeito vazio, sem bloqueio.
    check_responses: list[httpx.Response] = field(default_factory=list)
    apply_responses: list[httpx.Response] = field(default_factory=list)
    calls: list[Call] = field(default_factory=list)

    def client(self) -> OrgApiPropertyManagers:
        return OrgApiPropertyManagers(
            httpx.Client(base_url="http://org/api/v1/", transport=httpx.MockTransport(self._handle)),
            CircuitBreaker(failure_threshold=1000, reset_timeout_seconds=30),
            max_retries=0,
            env="test",
        )

    def of(self, operation: str) -> list[Call]:
        return [call for call in self.calls if call.operation == operation]

    def _handle(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        headers = dict(request.headers)
        if request.method == "POST" and request.url.path == CHECK_PATH:
            self.calls.append(Call("check", None, body, headers))
            return _next(self.check_responses, body)
        if request.method == "PUT" and request.url.path.startswith(APPLY_PREFIX):
            operation_id = request.url.path.removeprefix(APPLY_PREFIX)
            self.calls.append(Call("apply", operation_id, body, headers))
            return _next(self.apply_responses, body)
        raise AssertionError(f"Rota inesperada: {request.method} {request.url.path}")


def _next(responses: list[httpx.Response], body: dict[str, Any]) -> httpx.Response:
    if responses:
        return responses.pop(0)
    return result(body["kind"])


def result(
    kind: str,
    effects: list[dict[str, Any]] | None = None,
    warnings: list[dict[str, Any]] | None = None,
) -> httpx.Response:
    """200 com `UserPropertyManagerChangeEnvelope`."""

    return httpx.Response(
        200,
        json={
            "success": True,
            "data": {
                "userId": "x",
                "kind": kind,
                "effects": effects or [],
                "warnings": warnings or [],
            },
        },
    )


def last_manager(*property_ids: str) -> httpx.Response:
    """409 `USER_IS_LAST_PROPERTY_MANAGER` (`RN-ORG-39`, `RN-USER-85`)."""

    return _error(409, "USER_IS_LAST_PROPERTY_MANAGER", {"propertyIds": list(property_ids)})


def primary_manager(*blocks: tuple[str, str, list[str]]) -> httpx.Response:
    """409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, com `remainingManagerIds` (`RN-ORG-38`)."""

    return _error(
        409,
        "USER_IS_PRIMARY_PROPERTY_MANAGER",
        {
            "properties": [
                {"propertyId": property_id, "propertyName": name, "remainingManagerIds": ids}
                for property_id, name, ids in blocks
            ]
        },
    )


def invalid_primary_managers() -> httpx.Response:
    """400 com `details.field` igual a `primaryManagers` (FR-013)."""

    return _error(400, "VALIDATION_ERROR", {"field": "primaryManagers"})


def unavailable() -> httpx.Response:
    return _error(503, "SERVICE_UNAVAILABLE")


def _error(status: int, code: str, details: dict[str, Any] | None = None) -> httpx.Response:
    return httpx.Response(
        status,
        json={
            "success": False,
            "error": {"code": code, "message": "Mensagem do org-api.", "details": details or {}},
        },
    )
