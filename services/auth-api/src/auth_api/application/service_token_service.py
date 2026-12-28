"""Emissao do token de servico (`issueServiceToken`, ADR-031, SPEC-004).

Ordem das conferencias (pesquisa, R1): o corpo ja chega validado pelo formato; aqui vem
primeiro a credencial (HTTP 401) e so depois o destino cadastrado (HTTP 400), para que
quem nao tem credencial nao use a rota para sondar o cadastro.

A recusa da credencial grava `serviceTokenDenied` (FR-016); a emissao aceita fica so no
log. Nem o segredo, nem o hash, nem a chave, nem o token entram em log ou em auditoria
(FR-012, SC-006).
"""

from __future__ import annotations

import base64
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sura_common.service_auth import (
    SERVICE_TOKEN_ALGORITHM,
    SERVICE_TOKEN_USE,
    SERVICE_TOKEN_USE_CLAIM,
)

from auth_api.application.ports.audit_repository import AuditRepository
from auth_api.application.service_client_registry import (
    ServiceAuthenticationResult,
    ServiceClientRegistry,
)
from auth_api.application.signing_keys import SigningKeySet
from auth_api.domain.audit import AuditEvent, AuditEventType, audit_resource_type
from auth_api.domain.service_client import AUTH_SERVICE_ID, is_registered_service

logger = logging.getLogger(__name__)

# Validade do token de servico: 15 minutos (ADR-031).
SERVICE_TOKEN_TTL_SECONDS = 900
AUDIENCE_NOT_REGISTERED_REASON = "audienceNotRegistered"


class ServiceTokenFailedError(Exception):
    """Servico nao cadastrado ou segredo errado: HTTP 401 `AUTH_SERVICE_TOKEN_FAILED`."""


class ServiceAudienceNotRegisteredError(Exception):
    """Credencial certa, destino fora do cadastro: HTTP 400 com `details.field: audience`."""


@dataclass(frozen=True, slots=True)
class IssuedServiceToken:
    token: str
    expires_in: int

    def __repr__(self) -> str:
        # O token nunca aparece em repr.
        return f"IssuedServiceToken(token=<redacted>, expires_in={self.expires_in!r})"


class ServiceTokenService:
    """Autentica o servico chamador e assina o token de servico."""

    def __init__(
        self,
        *,
        registry: ServiceClientRegistry,
        signing_keys: SigningKeySet,
        issuer: str,
        audit_repository: AuditRepository,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._registry = registry
        self._signing_keys = signing_keys
        self._issuer = issuer
        self._audit_repository = audit_repository
        self._clock = clock

    def issue(
        self,
        service_id: str,
        secret: str,
        audience: str,
        *,
        correlation_id: str | None = None,
    ) -> IssuedServiceToken:
        """Emite o token ou levanta `ServiceTokenFailedError`/`ServiceAudienceNotRegisteredError`."""

        now = self._clock()
        result = self._registry.authenticate(service_id, secret)

        if result is not ServiceAuthenticationResult.ACCEPTED:
            logger.warning(
                "Pedido de token de servico recusado.",
                extra={
                    "service_id": service_id,
                    "audience": audience,
                    "reason": result.value,
                    "correlation_id": correlation_id,
                },
            )
            self._record_denial(service_id, result.value, now=now, correlation_id=correlation_id)
            raise ServiceTokenFailedError

        if not is_registered_service(audience):
            logger.warning(
                "Pedido de token de servico recusado: destino fora do cadastro.",
                extra={
                    "service_id": service_id,
                    "reason": AUDIENCE_NOT_REGISTERED_REASON,
                    "correlation_id": correlation_id,
                },
            )
            raise ServiceAudienceNotRegisteredError

        token = self._sign(service_id, audience, now)
        logger.info(
            "Token de servico emitido.",
            extra={
                "service_id": service_id,
                "audience": audience,
                "kid": self._signing_keys.kid,
                "correlation_id": correlation_id,
            },
        )

        return IssuedServiceToken(token=token, expires_in=SERVICE_TOKEN_TTL_SECONDS)

    def _sign(self, service_id: str, audience: str, now: datetime) -> str:
        return _sign_service_token(self._signing_keys, self._issuer, service_id, audience, now)

    def _record_denial(
        self,
        service_id: str,
        reason: str,
        *,
        now: datetime,
        correlation_id: str | None,
    ) -> None:
        event_type = AuditEventType.SERVICE_TOKEN_DENIED

        try:
            self._audit_repository.record(
                AuditEvent(
                    event_id=str(uuid4()),
                    event_type=event_type,
                    created_at=now,
                    reason=reason,
                    success=False,
                    resource_type=audit_resource_type(event_type),
                    resource_id=service_id,
                    correlation_id=correlation_id,
                )
            )
        # A falha da auditoria nao muda a resposta: a recusa continua sendo recusa.
        except Exception:  # noqa: BLE001
            logger.warning(
                "Falha ao gravar a auditoria da recusa do token de servico.",
                extra={"correlation_id": correlation_id},
            )


class OwnServiceTokenSigner:
    """Assina o token de servico da propria Auth API (DEC-118 q1, TASK-USER-034).

    Quando a Auth API chama as rotas internas de outro servico, ela nao pede o token a si
    mesma por client credentials: assina o proprio token direto, com a chave dos tokens de
    servico e as mesmas claims dos que emite aos outros servicos (ADR-031). Nao depende do
    cadastro dos segredos, para que uma falha nele nao derrube o login.
    """

    def __init__(
        self,
        *,
        signing_keys: SigningKeySet,
        issuer: str,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._signing_keys = signing_keys
        self._issuer = issuer
        self._clock = clock

    def __repr__(self) -> str:
        return f"OwnServiceTokenSigner(issuer={self._issuer!r})"

    def issue_own(self, audience: str, *, correlation_id: str | None = None) -> IssuedServiceToken:
        """Token de `autenticacao-e-acessos` para `audience`, ou `ServiceAudienceNotRegisteredError`."""

        if not is_registered_service(audience):
            raise ServiceAudienceNotRegisteredError

        token = _sign_service_token(
            self._signing_keys, self._issuer, AUTH_SERVICE_ID, audience, self._clock()
        )
        logger.info(
            "Token de servico da propria Auth API assinado.",
            extra={
                "audience": audience,
                "kid": self._signing_keys.kid,
                "correlation_id": correlation_id,
            },
        )

        return IssuedServiceToken(token=token, expires_in=SERVICE_TOKEN_TTL_SECONDS)


def _sign_service_token(
    signing_keys: SigningKeySet,
    issuer: str,
    service_id: str,
    audience: str,
    now: datetime,
) -> str:
    """JWT do token de servico, com as claims do data-model da SPEC-004 (ADR-031)."""

    expires_at = now + timedelta(seconds=SERVICE_TOKEN_TTL_SECONDS)
    header = {"alg": SERVICE_TOKEN_ALGORITHM, "typ": "JWT", "kid": signing_keys.kid}
    payload = {
        "iss": issuer,
        "sub": service_id,
        "aud": audience,
        SERVICE_TOKEN_USE_CLAIM: SERVICE_TOKEN_USE,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    signing_input = f"{_encode_segment(header)}.{_encode_segment(payload)}"
    signature = signing_keys.sign(signing_input.encode("ascii"))

    return f"{signing_input}.{_b64url(signature)}"


def _encode_segment(value: dict[str, object]) -> str:
    return _b64url(json.dumps(value, separators=(",", ":")).encode("utf-8"))


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
