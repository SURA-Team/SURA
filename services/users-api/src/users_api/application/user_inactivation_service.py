"""`inactivateUser`: inativacao com revogacao imediata das sessoes (TASK-USER-002).

A situacao inativa e persistida antes da chamada a Auth API, como pede o contrato da
`revokeUserSessions`: login e renovacao ja sao negados desde esse momento. O sucesso so e
devolvido depois da confirmacao da revogacao. Sem ela, a inativacao fica pendente e uma
nova chamada a retoma com a mesma chave idempotente (ADR-016 e ADR-025).

Confirmada a revogacao, o Chat recebe a situacao inativa, sem propriedade
(`syncChatMember`, SPEC-022), como melhor esforco: a falha nao desfaz a inativacao.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from users_api.application.errors import (
    PermissionDeniedError,
    SessionRevocationUnavailableError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.chat_member_sync import ChatMemberState, ChatMemberSync
from users_api.application.ports.inactivation import (
    InactivationRepository,
    SessionRevoker,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.inactivation import InactivatedUser
from users_api.domain.permissions import USERS_INACTIVATE, Principal


class UserInactivationService:
    def __init__(
        self,
        repository: InactivationRepository,
        revoker: SessionRevoker,
        audit_trail: AuditTrail,
        chat_members: ChatMemberSync,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._revoker = revoker
        self._audit_trail = audit_trail
        self._chat_members = chat_members
        self._clock = clock or (lambda: datetime.now(UTC))

    def inactivate(
        self,
        principal: Principal,
        user_id: str,
        reason: str,
        correlation_id: str | None,
    ) -> InactivatedUser:
        if not principal.has_unrestricted(USERS_INACTIVATE):
            raise PermissionDeniedError(USERS_INACTIVATE)

        user = self._repository.start(user_id, reason, self._clock())
        if not user.resumed:
            self._record(AuditAction.USER_INACTIVATED, user, correlation_id, reason=reason)

        try:
            self._revoker.revoke_all(user.user_id, user.inactivation_id, correlation_id)
        except SessionRevocationUnavailableError:
            self._record(AuditAction.USER_SESSIONS_REVOKED, user, correlation_id, success=False)
            raise

        # A situacao inativa ja foi confirmada em `start`; este momento e posterior a ela,
        # entao nenhuma leitura que ainda viu o usuario ativo tem `effectiveAt` mais novo.
        revoked_at = self._clock()
        self._repository.confirm_revocation(user.inactivation_id, revoked_at)
        self._record(AuditAction.USER_SESSIONS_REVOKED, user, correlation_id)
        self._chat_members.sync(ChatMemberState.inactive(user.user_id, revoked_at), correlation_id)

        return user

    def _record(
        self,
        action: AuditAction,
        user: InactivatedUser,
        correlation_id: str | None,
        *,
        success: bool = True,
        **metadata: str,
    ) -> None:
        # `inactivationId` correlaciona a inativacao e o resultado de cada revogacao.
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=action,
                resource_type="user",
                resource_id=user.user_id,
                user_id=None,
                correlation_id=correlation_id,
                success=success,
                metadata={"inactivationId": user.inactivation_id, **metadata},
            )
        )
