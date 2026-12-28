"""Troca de senha pelo usuario autenticado, na mesma rota `changePassword`.

- Sessao restrita: troca obrigatoria do primeiro acesso, com a senha temporaria vigente como
  senha atual (`RF-AUTH-26`, `RN-AUTH-38`, ADR-026, TASK-AUTH-039).
- Sessao comum: alteracao com a senha definitiva como senha atual (`RF-AUTH-24`,
  TASK-AUTH-032).

Nenhuma das senhas, nem os hashes, aparece em resposta, log ou auditoria.
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from auth_api.application.auth_service import AuthenticatedContext
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.audit_repository import AuditRepository
from auth_api.application.ports.credential_repository import CredentialRepository
from auth_api.application.ports.password_change_unit import (
    PasswordChange,
    PasswordChangeUnit,
)
from auth_api.application.ports.temporary_password_repository import (
    TemporaryPasswordRepository,
)
from auth_api.domain.audit import AuditEvent, AuditEventType, audit_resource_type

logger = logging.getLogger(__name__)


class PasswordChangeResult(str, Enum):
    CHANGED = "changed"
    # Senha atual incorreta, sem senha definitiva, ou temporaria vencida ou invalidada: 401.
    INVALID_CURRENT_PASSWORD = "invalid_current_password"
    # Nova senha igual a temporaria (`RN-AUTH-40`): HTTP 400 no campo `newPassword`.
    SAME_AS_TEMPORARY_PASSWORD = "same_as_temporary_password"


class PasswordChangeService:
    def __init__(
        self,
        *,
        repository: TemporaryPasswordRepository,
        credentials: CredentialRepository,
        unit: PasswordChangeUnit,
        password_service: PasswordService,
        audit_repository: AuditRepository | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._credentials = credentials
        self._unit = unit
        self._password_service = password_service
        self._audit_repository = audit_repository
        self._clock = clock or (lambda: datetime.now(UTC))

    def change(
        self,
        context: AuthenticatedContext,
        *,
        current_password: str,
        new_password: str,
        correlation_id: str,
    ) -> PasswordChangeResult:
        """Confere a senha atual e confirma a troca pela unidade transacional.

        A politica do ADR-006 ja foi aplicada na validacao do corpo. Uma falha da unidade e
        auditada e sobe, sem nada alterado.
        """

        first_access = context.session.password_change_required
        # Eventos distintos para a troca obrigatoria e a alteracao comum (`RN-AUTH-22`).
        event_type = (
            AuditEventType.FIRST_ACCESS_PASSWORD_CHANGED
            if first_access
            else AuditEventType.PASSWORD_CHANGED
        )

        def record(*, success: bool, reason: str, metadata: dict[str, Any] | None = None) -> None:
            self._record(
                context,
                correlation_id,
                event_type,
                success=success,
                reason=reason,
                metadata=metadata,
            )

        prepared = (
            self._prepare_first_access(context, current_password, new_password)
            if first_access
            else self._prepare_common(context, current_password, new_password)
        )

        if isinstance(prepared, PasswordChangeResult):
            record(success=False, reason=prepared.value)
            return prepared

        try:
            outcome = self._unit.complete(prepared)
        except Exception:
            logger.warning("Falha ao confirmar a troca de senha.", exc_info=True)
            record(success=False, reason="confirmation_failed")
            raise

        # Reenvio, cancelamento, outra troca ou logout no meio: a senha validada deixou de valer.
        if not outcome.completed:
            record(success=False, reason=PasswordChangeResult.INVALID_CURRENT_PASSWORD.value)
            return PasswordChangeResult.INVALID_CURRENT_PASSWORD

        metadata: dict[str, Any] = {
            "sessionsRevoked": outcome.sessions_revoked,
            "refreshTokensRevoked": outcome.refresh_tokens_revoked,
        }

        if prepared.first_access:
            metadata["temporaryPasswordId"] = prepared.temporary_password_id

        record(success=True, reason="password_changed", metadata=metadata)

        return PasswordChangeResult.CHANGED

    def _prepare_first_access(
        self,
        context: AuthenticatedContext,
        current_password: str,
        new_password: str,
    ) -> PasswordChange | PasswordChangeResult:
        """Sessao restrita: a senha atual e a temporaria vigente (TASK-AUTH-039)."""

        temporary_password = self._repository.find_active(context.user_id)

        if (
            temporary_password is None
            or temporary_password.is_expired(self._clock())
            or not self._password_service.verify_password(
                current_password, temporary_password.password_hash
            )
        ):
            return PasswordChangeResult.INVALID_CURRENT_PASSWORD

        # A senha atual ja conferiu com a temporaria: comparar com ela basta (`RN-AUTH-40`).
        if hmac.compare_digest(new_password.encode("utf-8"), current_password.encode("utf-8")):
            return PasswordChangeResult.SAME_AS_TEMPORARY_PASSWORD

        return PasswordChange(
            user_id=context.user_id,
            session_id=context.session_id,
            temporary_password_id=temporary_password.temporary_password_id,
            new_password_hash=self._password_service.hash_password(new_password),
        )

    def _prepare_common(
        self,
        context: AuthenticatedContext,
        current_password: str,
        new_password: str,
    ) -> PasswordChange | PasswordChangeResult:
        """Sessao comum: a senha atual e a definitiva; sem ela, a troca e recusada (TASK-AUTH-032)."""

        credential = self._credentials.get_by_id(context.user_id)
        current_hash = credential.password_hash if credential is not None else None

        if current_hash is None or not self._password_service.verify_password(
            current_password, current_hash
        ):
            return PasswordChangeResult.INVALID_CURRENT_PASSWORD

        return PasswordChange(
            user_id=context.user_id,
            session_id=context.session_id,
            # A unidade confere, sob as travas, que nenhuma outra troca veio no meio.
            current_password_hash=current_hash,
            new_password_hash=self._password_service.hash_password(new_password),
        )

    def _record(
        self,
        context: AuthenticatedContext,
        correlation_id: str,
        event_type: AuditEventType,
        *,
        success: bool,
        reason: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Evento com usuario, sessao, recurso e correlacao (ADR-008, TASK-AUTH-021); falha nele
        nao interrompe a troca. O recurso e o usuario cuja senha muda."""

        if self._audit_repository is None:
            return

        try:
            self._audit_repository.record(
                AuditEvent(
                    event_id=str(uuid4()),
                    event_type=event_type,
                    created_at=self._clock(),
                    user_id=context.user_id,
                    session_id=context.session_id,
                    reason=reason,
                    success=success,
                    metadata=dict(metadata or {}),
                    resource_type=audit_resource_type(event_type),
                    resource_id=context.user_id,
                    correlation_id=correlation_id,
                )
            )
        except Exception:  # noqa: BLE001
            return
