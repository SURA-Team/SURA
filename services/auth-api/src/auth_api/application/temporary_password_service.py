"""Emissao e revogacao da senha temporaria (`RF-AUTH-27`, ADR-026, TASK-AUTH-037).

A emissao atende ao convite e a reativacao de usuario inativo (ADR-056, item 3).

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
from auth_api.application.authorization_service import AuthorizationService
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
    TemporaryPasswordPurpose,
)

logger = logging.getLogger(__name__)

# Situacoes que aceitam a emissao: convite e reenvio (ADR-026) e reativacao (ADR-056, item 3).
ISSUABLE_STATUSES = {
    TemporaryPasswordPurpose.INVITATION: frozenset({"invited", "invitation_expired"}),
    TemporaryPasswordPurpose.REACTIVATION: frozenset({"inactive"}),
}
# Motivo da revogacao das sessoes na reativacao, na auditoria e nas sessoes.
USER_REACTIVATED_REASON = "user_reactivated"
REQUESTED_BY = "usuarios"


class TemporaryPasswordUserNotFoundError(Exception):
    """O Servico de Usuarios nao conhece o usuario: HTTP 404 `USER_NOT_FOUND`."""


class TemporaryPasswordInvalidStateError(Exception):
    """A situacao do usuario nao aceita a finalidade pedida: HTTP 409 `USER_INVALID_STATE`."""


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
        authorization_service: AuthorizationService | None = None,
        clock: Callable[[], datetime] | None = None,
        password_generator: Callable[[], str] = generate_temporary_password,
    ) -> None:
        self._directory = directory
        self._repository = repository
        self._password_service = password_service
        self._email_sender = email_sender
        self._auth_service = auth_service
        self._audit_repository = audit_repository
        # Cache de autorizacao invalidado na reativacao; o servico HTTP sempre o recebe.
        self._authorization_service = authorization_service
        self._clock = clock or (lambda: datetime.now(UTC))
        self._password_generator = password_generator

    def issue(
        self,
        user_id: str,
        *,
        idempotency_key: str,
        purpose: TemporaryPasswordPurpose = TemporaryPasswordPurpose.INVITATION,
        correlation_id: str | None = None,
    ) -> TemporaryPassword:
        """Emite (ou reemite) a senha e envia o e-mail; so confirma depois do envio.

        A mesma chave devolve a emissao original, sem outra senha nem outro e-mail. Sem o
        Servico de Usuarios ou o envio, a excecao sobe, e nenhuma senha nova fica valida.

        Na finalidade `reactivation`, a senha definitiva e apagada na mesma transacao, e as
        sessoes sao revogadas em toda chamada, tambem na repeticao: se a revogacao falhou
        depois da emissao, repetir com a mesma chave a conclui (ADR-056, item 3).
        """

        issued = self._issue(
            user_id,
            idempotency_key=idempotency_key,
            purpose=purpose,
            correlation_id=correlation_id,
        )

        if purpose is TemporaryPasswordPurpose.REACTIVATION:
            self._end_previous_access(
                user_id, idempotency_key=idempotency_key, correlation_id=correlation_id
            )

        return issued

    def _issue(
        self,
        user_id: str,
        *,
        idempotency_key: str,
        purpose: TemporaryPasswordPurpose,
        correlation_id: str | None,
    ) -> TemporaryPassword:
        existing = self._repository.find_by_idempotency_key(user_id, idempotency_key)
        if existing is not None:
            return existing

        identity = self._directory.get_by_id(user_id)
        if identity is None:
            raise TemporaryPasswordUserNotFoundError
        if identity.status not in ISSUABLE_STATUSES[purpose]:
            raise TemporaryPasswordInvalidStateError

        raw_password = self._password_generator()
        reissue = self._repository.find_active(user_id) is not None
        metadata = {**_request_metadata(idempotency_key), "purpose": purpose.value}
        send_email = self._email_sender.send_invitation_email

        if purpose is TemporaryPasswordPurpose.REACTIVATION:
            metadata["previousPasswordInvalidated"] = self._repository.has_definitive_password(user_id)
            send_email = self._email_sender.send_reactivation_email

        candidate = TemporaryPassword.issue(
            temporary_password_id=str(uuid4()),
            user_id=user_id,
            password_hash=self._password_service.hash_password(raw_password),
            idempotency_key=idempotency_key,
            issued_at=self._clock(),
        )
        issued = self._repository.issue(
            candidate,
            before_commit=lambda: send_email(
                email=identity.email,
                temporary_password=raw_password,
            ),
            purpose=purpose,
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
                metadata={**metadata, "expiresAt": issued.expires_at.isoformat()},
            )

        return issued

    def _end_previous_access(
        self,
        user_id: str,
        *,
        idempotency_key: str,
        correlation_id: str | None,
    ) -> None:
        """Revoga sessoes e refresh tokens e invalida o cache de autorizacao do reativado.

        Os dois passos sao idempotentes. A falha sobe, para a reativacao nunca ser confirmada
        com o acesso anterior de pe.
        """

        metadata = _request_metadata(idempotency_key)

        try:
            self._auth_service.revoke_user(
                user_id,
                reason=USER_REACTIVATED_REASON,
                audit_metadata=metadata,
                correlation_id=correlation_id,
            )
        except Exception:
            self._record(
                AuditEventType.USER_SESSIONS_REVOKED,
                user_id=user_id,
                correlation_id=correlation_id,
                success=False,
                metadata=metadata,
                reason=USER_REACTIVATED_REASON,
            )
            raise

        if self._authorization_service is not None:
            self._authorization_service.invalidate_users((user_id,))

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
        reason: str | None = None,
    ) -> None:
        """Auditoria sem a senha nem o hash; falha nela nao interrompe o comando.

        O recurso e o usuario convidado ou reativado, dono da senha temporaria (TASK-AUTH-021).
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
                    reason=reason,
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
