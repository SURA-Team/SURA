"""Emissao e revogacao da senha temporaria do convite (`RF-AUTH-27`, ADR-026, TASK-AUTH-037).

Comandos internos chamados pelo Servico de Usuarios. A senha nasce, e guardada por hash e
e enviada aqui; nunca passa pelo Servico de Usuarios, nem aparece em resposta, log ou
auditoria.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.audit_repository import AuditRepository
from auth_api.application.ports.invitation_email_sender import InvitationEmailSender
from auth_api.application.ports.temporary_password_repository import (
    TemporaryPasswordRepository,
)
from auth_api.application.ports.user_directory import UserDirectory
from auth_api.application.temporary_password_generator import (
    generate_temporary_password,
)
from auth_api.domain.audit import AuditEvent, AuditEventType, audit_resource_type
from auth_api.domain.temporary_password import (
    INVITATION_CANCELLED_REASON,
    TemporaryPassword,
)

logger = logging.getLogger(__name__)

# Reenvio e cancelamento so nestas situacoes (ADR-026).
ISSUABLE_STATUSES = frozenset({"invited", "invitation_expired"})
REQUESTED_BY = "usuarios"


class TemporaryPasswordUserNotFoundError(Exception):
    """O Servico de Usuarios nao conhece o usuario: HTTP 404 `USER_NOT_FOUND`."""


class TemporaryPasswordInvalidStateError(Exception):
    """O usuario nao esta convidado nem com o convite expirado: HTTP 409 `USER_INVALID_STATE`."""


class TemporaryPasswordService:
    def __init__(
        self,
        *,
        directory: UserDirectory,
        repository: TemporaryPasswordRepository,
        password_service: PasswordService,
        email_sender: InvitationEmailSender,
        auth_service: AuthService,
        audit_repository: AuditRepository | None = None,
        clock: Callable[[], datetime] | None = None,
        password_generator: Callable[[], str] = generate_temporary_password,
    ) -> None:
        self._directory = directory
        self._repository = repository
        self._password_service = password_service
        self._email_sender = email_sender
        self._auth_service = auth_service
        self._audit_repository = audit_repository
        self._clock = clock or (lambda: datetime.now(UTC))
        self._password_generator = password_generator

    def issue(
        self,
        user_id: str,
        *,
        idempotency_key: str,
        correlation_id: str | None = None,
    ) -> TemporaryPassword:
        """Emite (ou reemite) a senha e envia o e-mail; so confirma depois do envio.

        A mesma chave devolve a emissao original, sem outra senha nem outro e-mail. Sem o
        Servico de Usuarios ou o envio, a excecao sobe, e nenhuma senha nova fica valida.
        """

        existing = self._repository.find_by_idempotency_key(user_id, idempotency_key)
        if existing is not None:
            return existing

        identity = self._directory.get_by_id(user_id)
        if identity is None:
            raise TemporaryPasswordUserNotFoundError
        if identity.status not in ISSUABLE_STATUSES:
            raise TemporaryPasswordInvalidStateError

        raw_password = self._password_generator()
        reissue = self._repository.find_active(user_id) is not None
        candidate = TemporaryPassword.issue(
            temporary_password_id=str(uuid4()),
            user_id=user_id,
            password_hash=self._password_service.hash_password(raw_password),
            idempotency_key=idempotency_key,
            issued_at=self._clock(),
        )
        issued = self._repository.issue(
            candidate,
            before_commit=lambda: self._email_sender.send_invitation_email(
                email=identity.email,
                temporary_password=raw_password,
            ),
        )

        # Outra requisicao com a mesma chave confirmou primeiro: nada novo a auditar.
        if issued is candidate:
            self._record(
                AuditEventType.TEMPORARY_PASSWORD_REISSUED
                if reissue
                else AuditEventType.TEMPORARY_PASSWORD_ISSUED,
                user_id=user_id,
                correlation_id=correlation_id,
                success=True,
                metadata={
                    **_request_metadata(idempotency_key),
                    "expiresAt": issued.expires_at.isoformat(),
                },
            )

        return issued

    def revoke(
        self,
        user_id: str,
        *,
        idempotency_key: str,
        correlation_id: str | None = None,
    ) -> None:
        """Invalida a senha temporaria e revoga todas as sessoes do usuario (cancelamento).

        Idempotente: repetir nao e erro e nao muda mais nada. A falha e auditada e sobe,
        para nunca ser confirmada como revogacao concluida.
        """

        metadata = _request_metadata(idempotency_key)

        try:
            invalidated = self._repository.invalidate_active(
                user_id, self._clock(), INVITATION_CANCELLED_REASON
            )
            # Mesmo mecanismo da revogacao por usuario (TASK-AUTH-031), sem filtrar a origem.
            self._auth_service.revoke_user(
                user_id,
                reason=INVITATION_CANCELLED_REASON,
                audit_metadata=metadata,
                correlation_id=correlation_id,
            )
        except Exception:
            logger.warning("Falha ao revogar a senha temporaria do convite.", exc_info=True)
            self._record(
                AuditEventType.TEMPORARY_PASSWORD_REVOKED,
                user_id=user_id,
                correlation_id=correlation_id,
                success=False,
                metadata=metadata,
            )
            raise

        self._record(
            AuditEventType.TEMPORARY_PASSWORD_REVOKED,
            user_id=user_id,
            correlation_id=correlation_id,
            success=True,
            metadata={**metadata, "temporaryPasswordsInvalidated": invalidated},
        )

    def _record(
        self,
        event_type: AuditEventType,
        *,
        user_id: str,
        correlation_id: str | None,
        success: bool,
        metadata: dict[str, Any],
    ) -> None:
        """Auditoria sem a senha nem o hash; falha nela nao interrompe o comando.

        O recurso e o usuario convidado, dono da senha temporaria (TASK-AUTH-021).
        """

        if self._audit_repository is None:
            return

        try:
            self._audit_repository.record(
                AuditEvent(
                    event_id=str(uuid4()),
                    event_type=event_type,
                    created_at=self._clock(),
                    user_id=user_id,
                    success=success,
                    metadata=metadata,
                    resource_type=audit_resource_type(event_type),
                    resource_id=user_id,
                    correlation_id=correlation_id,
                )
            )
        except Exception:  # noqa: BLE001
            return


def _request_metadata(idempotency_key: str) -> dict[str, Any]:
    return {"idempotencyKey": idempotency_key, "requestedBy": REQUESTED_BY}
