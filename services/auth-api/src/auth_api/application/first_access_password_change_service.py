"""Troca de senha no primeiro acesso (`RF-AUTH-26`, `RN-AUTH-38`, ADR-026, TASK-AUTH-039).

So a sessao restrita troca a senha por aqui, com a senha temporaria vigente como senha
atual. A troca na sessao comum e da TASK-AUTH-032. Nenhuma das senhas, nem os hashes,
aparece em resposta, log ou auditoria.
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
from auth_api.application.ports.first_access_password_change_unit import (
    FirstAccessPasswordChange,
    FirstAccessPasswordChangeUnit,
)
from auth_api.application.ports.temporary_password_repository import (
    TemporaryPasswordRepository,
)
from auth_api.domain.audit import AuditEvent, AuditEventType

logger = logging.getLogger(__name__)


class FirstAccessPasswordChangeResult(str, Enum):
    CHANGED = "changed"
    # Sessao comum: HTTP 403 `FORBIDDEN` ate a TASK-AUTH-032.
    SESSION_NOT_RESTRICTED = "session_not_restricted"
    # Senha atual incorreta, ou temporaria vencida ou invalidada: HTTP 401.
    INVALID_CURRENT_PASSWORD = "invalid_current_password"
    # Nova senha igual a temporaria (`RN-AUTH-40`): HTTP 400 no campo `newPassword`.
    SAME_AS_TEMPORARY_PASSWORD = "same_as_temporary_password"


class FirstAccessPasswordChangeService:
    def __init__(
        self,
        *,
        repository: TemporaryPasswordRepository,
        unit: FirstAccessPasswordChangeUnit,
        password_service: PasswordService,
        audit_repository: AuditRepository | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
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
    ) -> FirstAccessPasswordChangeResult:
        """Confere a senha atual e confirma a troca pela unidade transacional.

        A politica do ADR-006 ja foi aplicada na validacao do corpo. Uma falha da unidade e
        auditada e sobe, sem nada alterado.
        """

        def deny(result: FirstAccessPasswordChangeResult) -> FirstAccessPasswordChangeResult:
            self._record(context, correlation_id, success=False, reason=result.value)
            return result

        if not context.session.password_change_required:
            return deny(FirstAccessPasswordChangeResult.SESSION_NOT_RESTRICTED)

        temporary_password = self._repository.find_active(context.user_id)

        if (
            temporary_password is None
            or temporary_password.is_expired(self._clock())
            or not self._password_service.verify_password(
                current_password, temporary_password.password_hash
            )
        ):
            return deny(FirstAccessPasswordChangeResult.INVALID_CURRENT_PASSWORD)

        # A senha atual ja conferiu com a temporaria: comparar com ela basta (`RN-AUTH-40`).
        if hmac.compare_digest(new_password.encode("utf-8"), current_password.encode("utf-8")):
            return deny(FirstAccessPasswordChangeResult.SAME_AS_TEMPORARY_PASSWORD)

        change = FirstAccessPasswordChange(
            user_id=context.user_id,
            session_id=context.session_id,
            temporary_password_id=temporary_password.temporary_password_id,
            new_password_hash=self._password_service.hash_password(new_password),
        )

        try:
            outcome = self._unit.complete(change)
        except Exception:
            logger.warning("Falha ao confirmar a troca de senha do primeiro acesso.", exc_info=True)
            self._record(context, correlation_id, success=False, reason="confirmation_failed")
            raise

        # Reenvio, cancelamento ou logout no meio: a senha validada deixou de valer.
        if not outcome.completed:
            return deny(FirstAccessPasswordChangeResult.INVALID_CURRENT_PASSWORD)

        self._record(
            context,
            correlation_id,
            success=True,
            reason="password_changed",
            metadata={
                "temporaryPasswordId": temporary_password.temporary_password_id,
                "sessionsRevoked": outcome.sessions_revoked,
                "refreshTokensRevoked": outcome.refresh_tokens_revoked,
            },
        )

        return FirstAccessPasswordChangeResult.CHANGED

    def _record(
        self,
        context: AuthenticatedContext,
        correlation_id: str,
        *,
        success: bool,
        reason: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Evento com usuario, sessao e correlacao (ADR-008); falha nele nao interrompe a troca."""

        if self._audit_repository is None:
            return

        try:
            self._audit_repository.record(
                AuditEvent(
                    event_id=str(uuid4()),
                    event_type=AuditEventType.FIRST_ACCESS_PASSWORD_CHANGED,
                    created_at=self._clock(),
                    user_id=context.user_id,
                    session_id=context.session_id,
                    reason=reason,
                    success=success,
                    metadata={"correlationId": correlation_id, **(metadata or {})},
                )
            )
        except Exception:  # noqa: BLE001
            return
