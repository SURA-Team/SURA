"""`reactivateUser`: reativacao de usuario inativo (SPEC-016, FEAT-USER-015, ADR-056).

Na ordem da pesquisa D2, para nada mudar numa recusa:

1. permissao `users.users.reactivate`, que nao aceita escopo (403). Nao ha alcance nem
   trava de cargo: o inativo nao tem vinculo nem cargo atual (ADR-056, item 6);
2. usuario (404);
3. chave ja conhecida do usuario: com outro vinculo, 409 `IDEMPOTENCY_KEY_REUSED`;
   concluida, a mesma resposta, sem novo efeito; pendente, confere o vinculo de novo
   (passos 4 a 6) e retoma no passo 8;
4. situacao diferente de `inactive`, ou inativacao ainda nao concluida (409
   `USER_INVALID_STATE`);
5. novo vinculo em Estrutura Organizacional, pela consulta do convite (400, 403 ou 503);
6. cargo sem perfil (409 `JOB_TITLE_WITHOUT_ROLES`);
7. reativacao pendente, com o usuario ainda inativo;
8. emissao da senha temporaria na Auth API com a finalidade `reactivation`, que apaga a
   senha anterior, revoga as sessoes e envia o e-mail. Sem a confirmacao, 503, e a
   repeticao com a mesma chave retoma a pendente;
9. confirmacao numa transacao: vinculo, perfis do cargo e situacao `active` ou, para quem
   nao concluiu o autocadastro, `registration_pending`. Se outra chave substituiu a
   pendente, 503 e nada e gravado;
10. aviso ao Chat depois do commit (`syncChatMember`, SPEC-022), como melhor esforco. Com o
   cadastro pendente nao ha aviso: ele sai em `completeMyRegistration`.

As responsabilidades de propriedade encerradas na inativacao nao voltam (RN-ORG-112):
nenhuma chamada a Estrutura Organizacional trata delas.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from users_api.application.errors import (
    InvalidFieldError,
    PermissionDeniedError,
    TemporaryPasswordUnavailableError,
)
from users_api.application.permission_checks import require_unrestricted
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.chat_member_sync import ChatMemberState, ChatMemberSync
from users_api.application.ports.invitation import (
    StructureDirectory,
    TemporaryPasswordIssuer,
)
from users_api.application.ports.reactivation import ReactivationRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.invitation import OfficialLinkNames
from users_api.domain.permissions import USERS_REACTIVATE, Principal
from users_api.domain.reactivation import (
    REACTIVATION_PURPOSE,
    PendingReactivation,
    ReactivatedUser,
    ReactivationRequest,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds


def require_reactivation(principal: Principal) -> str:
    """Quem reativa, ou a recusa; sem o autor no token, recusa, como na inativacao."""

    require_unrestricted(principal, USERS_REACTIVATE)
    if principal.user_id is None:
        raise PermissionDeniedError(USERS_REACTIVATE)

    return principal.user_id


class UserReactivationService:
    def __init__(
        self,
        repository: ReactivationRepository,
        users: UserDirectory,
        structure: StructureDirectory,
        issuer: TemporaryPasswordIssuer,
        audit_trail: AuditTrail,
        chat_members: ChatMemberSync,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._users = users
        self._structure = structure
        self._issuer = issuer
        self._audit_trail = audit_trail
        self._chat_members = chat_members
        self._clock = clock or (lambda: datetime.now(UTC))

    def reactivate(
        self,
        principal: Principal,
        request: ReactivationRequest,
        access_token: str,
        correlation_id: str | None,
    ) -> ReactivatedUser:
        actor_id = require_reactivation(principal)

        pending = self._repository.check(request, self._clock())
        if pending is not None and pending.confirmed:
            link = self._concluded_link(request.link, access_token, correlation_id)
        else:
            # Tambem na retomada: a propriedade, o setor ou o cargo podem ter sido inativados
            # enquanto a reativacao esperava a Auth API (RN-USER-88 a RN-USER-95).
            link = self._resolve_link(request.link, access_token, correlation_id)

        if pending is None or not pending.confirmed:
            pending = self._repository.prepare(request, actor_id, self._clock())
            if not pending.resumed:
                self._record(
                    AuditAction.USER_REACTIVATION_REQUESTED, pending, actor_id, correlation_id
                )
        if not pending.confirmed:
            self._issue(pending, actor_id, correlation_id)

        confirmed = self._repository.confirm(pending, self._clock())
        if not confirmed.repeated:
            self._record(
                AuditAction.USER_REACTIVATED,
                pending,
                actor_id,
                correlation_id,
                previousStatus=UserStatus.INACTIVE.value,
                newStatus=confirmed.status.value,
                roles=list(confirmed.roles),
            )
            self._notify_chat(pending.user_id, correlation_id)

        return ReactivatedUser(
            user_id=confirmed.user_id,
            status=confirmed.status,
            name=confirmed.name,
            link=link,
            reactivated_at=confirmed.reactivated_at,
        )

    def _resolve_link(
        self, link: OfficialLinkIds, access_token: str, correlation_id: str | None
    ) -> OfficialLinkNames:
        return self._structure.resolve_link(
            link.property_id, link.sector_id, link.job_title_id, access_token, correlation_id
        )

    def _concluded_link(
        self, link: OfficialLinkIds, access_token: str, correlation_id: str | None
    ) -> OfficialLinkNames:
        """Nomes do vinculo da reativacao ja concluida, na repeticao com a mesma chave.

        Usa primeiro a consulta do pedido original. O vinculo que deixou de ser valido
        depois nao recusa a repeticao: so os nomes contam, e a leitura deles por
        identificador exige tambem a permissao de ler cargos.
        """

        try:
            return self._resolve_link(link, access_token, correlation_id)
        except InvalidFieldError:
            names = self._structure.names(
                [link.property_id],
                [link.sector_id],
                [link.job_title_id],
                access_token,
                correlation_id,
            )
            return names.link(link.property_id, link.sector_id, link.job_title_id)

    def _issue(
        self, pending: PendingReactivation, actor_id: str, correlation_id: str | None
    ) -> None:
        """Senha temporaria da reativacao; a falha e auditada, e o usuario segue inativo."""

        try:
            self._issuer.issue(
                pending.user_id,
                pending.reactivation_id,
                correlation_id,
                purpose=REACTIVATION_PURPOSE,
            )
        except TemporaryPasswordUnavailableError as exc:
            self._audit(
                AuditAction.USER_REACTIVATED,
                pending,
                actor_id,
                correlation_id,
                {"reactivationId": pending.reactivation_id, "failure": type(exc).__name__},
                success=False,
            )
            raise

    def _notify_chat(self, user_id: str, correlation_id: str | None) -> None:
        # O momento vem antes da leitura, como na transferencia: um aviso atrasado nao
        # desfaz um estado mais novo.
        effective_at = self._clock()
        record = self._users.get(user_id)
        state = ChatMemberState.from_record(record, effective_at) if record is not None else None
        if state is not None:
            self._chat_members.sync(state, correlation_id)

    def _record(
        self,
        action: AuditAction,
        pending: PendingReactivation,
        actor_id: str,
        correlation_id: str | None,
        **metadata: Any,
    ) -> None:
        """Evento com os ids do novo vinculo, sem nenhum dado pessoal (ADR-008)."""

        self._audit(
            action,
            pending,
            actor_id,
            correlation_id,
            {
                "reactivationId": pending.reactivation_id,
                "propertyId": pending.link.property_id,
                "sectorId": pending.link.sector_id,
                "jobTitleId": pending.link.job_title_id,
                **metadata,
            },
        )

    def _audit(
        self,
        action: AuditAction,
        pending: PendingReactivation,
        actor_id: str,
        correlation_id: str | None,
        metadata: dict[str, Any],
        *,
        success: bool = True,
    ) -> None:
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=action,
                resource_type="user",
                resource_id=pending.user_id,
                user_id=actor_id,
                correlation_id=correlation_id,
                success=success,
                metadata=metadata,
            )
        )
