"""`inactivateUser`: inativacao com revogacao imediata das sessoes (TASK-USER-002).

A situacao inativa e persistida antes da chamada a Auth API, como pede o contrato da
`revokeUserSessions`: login e renovacao ja sao negados desde esse momento. O sucesso so e
devolvido depois da confirmacao da revogacao. Sem ela, a inativacao fica pendente e uma
nova chamada a retoma com a mesma chave idempotente (ADR-016 e ADR-025).

Responsaveis de propriedade (SPEC-013, ADR-040; `RN-ORG-111` e `RN-USER-85`), na ordem da
pesquisa D5:

1. as recusas locais (usuario, situacao e minimo de administradores), sem alterar nada;
2. `checkUserPropertyManagerChange` em Estrutura Organizacional, antes de iniciar: o
   bloqueio (`USER_IS_LAST_PROPERTY_MANAGER` ou `USER_IS_PRIMARY_PROPERTY_MANAGER`), o 400
   em `primaryManagers` e a indisponibilidade respondem sem alterar a situacao e sem
   revogar as sessoes;
3. inicio da inativacao, que persiste a situacao inativa;
4. `applyUserPropertyManagerChange` com o `inactivationId` como chave, antes da revogacao.
   Sem ele, a inativacao fica pendente (503), e a retomada repete o `apply` com a mesma
   chave, sem novo `check`: o org-api devolve o resultado ja gravado, ou aplica agora.
   Se o `apply` responder um bloqueio (outra mudanca na lista entre o `check` e o `apply`,
   ou antes da retomada), a situacao inativa ja esta gravada: as sessoes sao revogadas
   mesmo assim, a inativacao fica pendente das responsabilidades e a resposta continua
   sendo o 409 (ou o 400 em `primaryManagers`). A retomada, depois de definido outro
   responsavel, conclui (revisao do Tech Lead no #150, 2026-12-09; ADR-040, decisao 6).

Confirmada a revogacao, o Chat recebe a situacao inativa, sem propriedade
(`syncChatMember`, SPEC-022), como melhor esforco: a falha nao desfaz a inativacao.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from users_api.application.errors import (
    InvalidFieldError,
    PermissionDeniedError,
    SessionRevocationUnavailableError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.chat_member_sync import ChatMemberState, ChatMemberSync
from users_api.application.ports.inactivation import (
    InactivationRepository,
    SessionRevoker,
)
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
    PropertyManagers,
)
from users_api.application.ports.structure_names import StructureNames
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.ports.user_repository import UserRepository
from users_api.application.property_manager_changes import PropertyManagerChanges
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.inactivation import InactivatedUser
from users_api.domain.permissions import USERS_INACTIVATE, Principal
from users_api.domain.property_managers import (
    ManagerChangeKind,
    PrimaryManagerChoice,
    PropertyManagerChange,
)


class UserInactivationService:
    def __init__(
        self,
        repository: InactivationRepository,
        revoker: SessionRevoker,
        audit_trail: AuditTrail,
        chat_members: ChatMemberSync,
        clock: Callable[[], datetime] | None = None,
        *,
        property_managers: PropertyManagers,
        names: UserRepository,
        transfers: TransferRepository,
        hierarchy: JobTitleHierarchy,
        structure_names: StructureNames | None = None,
    ) -> None:
        self._transfers = transfers
        self._hierarchy = hierarchy
        self._repository = repository
        self._revoker = revoker
        self._audit_trail = audit_trail
        self._chat_members = chat_members
        self._clock = clock or (lambda: datetime.now(UTC))
        self._managers = PropertyManagerChanges(property_managers, names, structure_names)

    def inactivate(
        self,
        principal: Principal,
        user_id: str,
        reason: str,
        correlation_id: str | None,
        primary_managers: tuple[PrimaryManagerChoice, ...] | None = None,
        access_token: str = "",
    ) -> InactivatedUser:
        if not principal.has_unrestricted(USERS_INACTIVATE):
            raise PermissionDeniedError(USERS_INACTIVATE)
        # `requestedBy` e o autor no historico da propriedade (pesquisa D8): sem saber quem
        # pede, a inativacao nao e feita.
        if principal.user_id is None:
            raise PermissionDeniedError(USERS_INACTIVATE)

        self._authorize(principal.user_id, user_id, access_token, correlation_id)

        resuming = self._repository.check(user_id)
        change = PropertyManagerChange(
            user_id=user_id,
            kind=ManagerChangeKind.INACTIVATION,
            requested_by=principal.user_id,
            primary_managers=primary_managers,
        )
        if not resuming:
            self._managers.check(change, correlation_id)

        user = self._repository.start(user_id, reason, self._clock())
        if not user.resumed:
            self._record(AuditAction.USER_INACTIVATED, user, correlation_id, reason=reason)

        # Encerra as responsabilidades antes da revogacao (RN-ORG-111, pesquisa D5).
        try:
            self._managers.apply(user.inactivation_id, change, correlation_id)
        except (LastPropertyManagerError, PrimaryPropertyManagerError, InvalidFieldError):
            # Bloqueio depois de iniciar: a situacao inativa ja vale, entao as sessoes nao
            # podem continuar abertas. A revogacao nao e confirmada: a inativacao fica
            # pendente das responsabilidades, e a retomada repete o `apply` (revisao do Tech
            # Lead no #150). Sem a Auth API, vale o 503 da revogacao, como no caminho comum.
            self._revoke(user, correlation_id)
            self._record(AuditAction.USER_SESSIONS_REVOKED, user, correlation_id)
            raise

        self._revoke(user, correlation_id)

        # A situacao inativa ja foi confirmada em `start`; este momento e posterior a ela,
        # entao nenhuma leitura que ainda viu o usuario ativo tem `effectiveAt` mais novo.
        revoked_at = self._clock()
        self._repository.confirm_revocation(user.inactivation_id, revoked_at)
        self._record(AuditAction.USER_SESSIONS_REVOKED, user, correlation_id)
        self._chat_members.sync(ChatMemberState.inactive(user.user_id, revoked_at), correlation_id)

        return user

    def _authorize(
        self, requester_id: str, user_id: str, access_token: str, correlation_id: str | None
    ) -> None:
        """Travas do ADR-030, que valem mesmo com a permissao sem escopo; recusa com 403.

        1. quem nao tem o `admin` so inativa quem esta abaixo dele na arvore de cargos;
        2. quem tem o `admin` so e inativado por quem tambem o tem.

        Usuario inexistente nao e tratado aqui: `check` responde o 404. A arvore de cargos so
        e consultada para quem nao tem o `admin`.
        """

        subject = self._transfers.subject(user_id)
        if subject is None:
            return

        requester = self._transfers.requester(requester_id)
        if requester.is_admin:
            return

        if subject.is_admin or requester.link is None or subject.link is None:
            raise PermissionDeniedError(USERS_INACTIVATE)

        ancestors = self._hierarchy.ancestors(
            subject.link.job_title_id, access_token, correlation_id
        )
        if requester.link.job_title_id not in ancestors:
            raise PermissionDeniedError(USERS_INACTIVATE)

    def _revoke(self, user: InactivatedUser, correlation_id: str | None) -> None:
        try:
            self._revoker.revoke_all(user.user_id, user.inactivation_id, correlation_id)
        except SessionRevocationUnavailableError:
            self._record(AuditAction.USER_SESSIONS_REVOKED, user, correlation_id, success=False)
            raise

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
