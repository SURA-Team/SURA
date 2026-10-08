"""Resolucao de permissoes pela Auth API (ADR-007).

Os servicos de dominio consultam a Auth API, nunca o Servico de Usuarios, para saber
as permissoes do usuario. A chamada repassa o access token recebido para
`GET /auth/me/permissions` (operacao `getCurrentUserPermissions`) e segue a
secao 5.4 do HLD geral: timeout, retentativa por ser leitura idempotente, circuit
breaker e propagacao do identificador de correlacao.

O caminho e relativo a `AUTH_API_BASE_URL`, que inclui o prefixo publico `/api/v1`
(ADR-012). Assim o mesmo cliente chama a Auth API e o mock gerado do contrato (ADR-021),
que serve as rotas sem o prefixo.

Qualquer falha que nao seja a recusa do token impede a operacao, em modo fail closed.
"""

from __future__ import annotations

import base64
import binascii
import json
from typing import Any

import httpx
from sura_common.tracing import CORRELATION_ID_HEADER

from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolutionUnavailableError,
)
from org_api.domain.permissions import GrantedPermission, Principal
from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)

PERMISSIONS_PATH = "auth/me/permissions"


class AuthApiPermissionResolver:
    """Cliente HTTP sincrono da consulta de permissoes da Auth API."""

    def __init__(
        self,
        client: httpx.Client,
        circuit_breaker: CircuitBreaker,
        max_retries: int = 1,
    ) -> None:
        self._client = client
        self._circuit_breaker = circuit_breaker
        self._max_retries = max_retries

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        try:
            self._circuit_breaker.before_call()
        except CircuitOpenError as exc:
            raise PermissionResolutionUnavailableError from exc

        response = self._get_with_retry(access_token, correlation_id)

        if response.status_code == httpx.codes.UNAUTHORIZED:
            self._circuit_breaker.record_success()
            raise AccessTokenRejectedError

        if response.status_code != httpx.codes.OK:
            self._circuit_breaker.record_failure()
            raise PermissionResolutionUnavailableError

        try:
            permissions = _parse_permissions(response.json())
        except (ValueError, KeyError, TypeError) as exc:
            self._circuit_breaker.record_failure()
            raise PermissionResolutionUnavailableError from exc

        self._circuit_breaker.record_success()

        return Principal(user_id=_subject_from_token(access_token), permissions=permissions)

    def _get_with_retry(self, access_token: str, correlation_id: str | None) -> httpx.Response:
        headers = {"Authorization": f"Bearer {access_token}"}
        if correlation_id:
            headers[CORRELATION_ID_HEADER] = correlation_id

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.get(PERMISSIONS_PATH, headers=headers)
            except httpx.TransportError as exc:
                if attempt < self._max_retries:
                    continue
                self._circuit_breaker.record_failure()
                raise PermissionResolutionUnavailableError from exc

            if response.status_code >= 500 and attempt < self._max_retries:
                continue

            return response

        raise AssertionError("inalcancavel")  # pragma: no cover


def _parse_permissions(body: Any) -> tuple[GrantedPermission, ...]:
    items = body["data"]["permissions"]
    if not isinstance(items, list):
        raise TypeError("permissions deve ser uma lista.")

    permissions: list[GrantedPermission] = []
    for item in items:
        code = item["code"]
        scope = item.get("scope")
        if not isinstance(code, str) or (scope is not None and not isinstance(scope, str)):
            raise TypeError("Permissao em formato invalido.")
        permissions.append(GrantedPermission(code=code, scope=scope))

    return tuple(permissions)


def _subject_from_token(access_token: str) -> str | None:
    """Le a claim `sub` do access token para a auditoria.

    A assinatura nao e conferida aqui: o token acabou de ser aceito pela Auth API, que
    e quem o valida. Se a leitura falhar, a auditoria registra o evento sem usuario.
    """

    parts = access_token.split(".")
    if len(parts) != 3:
        return None

    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (binascii.Error, ValueError):
        return None

    subject = claims.get("sub") if isinstance(claims, dict) else None

    return subject if isinstance(subject, str) else None
