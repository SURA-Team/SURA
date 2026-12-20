"""`transferUser`: transferencia de propriedade ou de setor (TASK-USER-017, FEAT-USER-005).

Na ordem, para nada mudar numa recusa:

1. permissao `users.users.transfer`, com ou sem escopo (403);
2. usuario (404) e situacao (409 `USER_ALREADY_INACTIVE` ou `USER_INVALID_STATE`);
3. trava do `admin`, local (403);
4. destino igual ao vinculo atual (409 `TRANSFER_SAME_DESTINATION`) e, com `expectedLink`
   no corpo, vinculo atual diferente do esperado (409 `USER_LINK_CHANGED`, SPEC-018);
5. corpo, local: `roles` na troca de cargo, `admin` e perfil inexistente (400) e lista
   vazia de quem nao tem o `admin` (409 `USER_WITHOUT_ROLES`); `primaryManagers` com
   itens quando nenhuma responsabilidade e encerrada (400, SPEC-013);
6. destino em Estrutura Organizacional, pela mesma consulta do convite (400 ou 503);
7. alcance do escopo e trava do cargo inferior, pela arvore de cargos (403 ou 503);
8. responsaveis de propriedade, so na transferencia para outra propriedade de quem tem
   vinculo de origem: `checkUserPropertyManagerChange` em Estrutura Organizacional (409
   `USER_IS_LAST_PROPERTY_MANAGER` ou `USER_IS_PRIMARY_PROPERTY_MANAGER`, 400 em
   `primaryManagers` ou 503), conforme a pesquisa D5 e D6 da SPEC-013 e o ADR-040;
9. gravacao numa so transacao. Em toda transferencia, a invalidacao do cache de
   autorizacao do usuario na Auth API roda antes da confirmacao (ADR-030); sem ela, 503
   e nada muda. Depois dela e antes da confirmacao, `applyUserPropertyManagerChange`, com
   o identificador da transferencia como chave; sem ele, 503 e nada muda no Servico de
   Usuarios. Depois do commit, a invalidacao e repetida como melhor esforco, como em
   `replaceRolePermissions` e no registro do catalogo.
10. so quando a propriedade muda, o Chat recebe a situacao e a lotacao do usuario depois
    do commit (`syncChatMember`, SPEC-022), como melhor esforco: a falha nao desfaz a
    transferencia.

Se a confirmacao falhar depois do `apply`, a responsabilidade ja mudou em Estrutura e o
vinculo nao: o erro fica no log estruturado com a chave da operacao, que a auditoria do
org-api tambem guarda, para a correcao manual (risco residual aceito no ADR-040, D5).

As travas seguem o ADR-030: o cargo atual do transferido precisa ser inferior ao de quem
transfere, exceto para quem tem o `admin`, e um usuario com o `admin` so e transferido por
quem tambem o tem. Com escopo, a origem e o destino precisam estar no alcance (a propria
propriedade, ou a propria propriedade e o proprio setor), e o cargo de destino precisa
ser inferior ao de quem transfere. Regras decididas por Eduardo Kipper em 2026-10-23.
"""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sura_common.logging import build_log_record

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidFieldError,
    PermissionDeniedError,
    TransferSameDestinationError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserLinkChangedError,
    UserNotFoundError,
    UserWithoutRolesError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.chat_member_sync import ChatMemberState, ChatMemberSync
from users_api.application.ports.invitation import StructureDirectory
from users_api.application.ports.property_managers import PropertyManagers
from users_api.application.ports.structure_names import StructureNames
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.application.ports.user_repository import UserRepository
from users_api.application.property_manager_candidate_queries import _json_stdout_logger
from users_api.application.property_manager_changes import PropertyManagerChanges
from users_api.application.user_queries import UserView
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.permissions import USERS_TRANSFER, Principal
from users_api.domain.property_managers import (
    ManagerChangeKind,
    PropertyManagerChange,
    PropertyManagerChangeResult,
    PropertyManagerWarning,
)
from users_api.domain.scope import in_scope
from users_api.domain.transfer import (
    TRANSFER_SCOPES,
    TRANSFERABLE_STATUSES,
    Requester,
    TransferRequest,
    TransferResult,
    TransferSubject,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds

logger = logging.getLogger(__name__)
# Log do risco residual do ADR-040 (pesquisa D5), uma linha JSON por registro.
PROPERTY_MANAGERS_LOGGER_NAME = "users_api.property_managers"


def is_above(
    hierarchy: JobTitleHierarchy,
    requester_link: OfficialLinkIds,
    job_title_id: str,
    access_token: str,
    correlation_id: str | None,
) -> bool:
    """Se o cargo de quem transfere esta na cadeia de superiores de `job_title_id` (ADR-030)."""

    ancestors = hierarchy.ancestors(job_title_id, access_token, correlation_id)
    return requester_link.job_title_id in ancestors


def require_admin_lock(requester: Requester, subject: TransferSubject) -> None:
    """Trava 2 do ADR-030, local: o `admin` so e transferido por quem tem o `admin` (403).

    Compartilhada com `getUserTransferOptions` (SPEC-019, research D8).
    """

    if subject.is_admin and not requester.is_admin:
        raise PermissionDeniedError(USERS_TRANSFER)


def require_lower_subject(
    hierarchy: JobTitleHierarchy,
    requester: Requester,
    subject: TransferSubject,
    access_token: str,
    correlation_id: str | None,
) -> None:
    """Trava 1 do ADR-030: quem nao tem o `admin` so transfere quem esta abaixo dele na
    arvore (403). Compartilhada com `getUserTransferOptions` (SPEC-019, research D8)."""

    if requester.is_admin:
        return
    if requester.link is None or subject.link is None:
        raise PermissionDeniedError(USERS_TRANSFER)
    if not is_above(hierarchy, requester.link, subject.link.job_title_id, access_token, correlation_id):
        raise PermissionDeniedError(USERS_TRANSFER)


@dataclass(frozen=True, slots=True)
class TransferOutcome:
    """O usuario com o novo vinculo e os avisos sobre os responsaveis (`TransferEnvelope`)."""

    view: UserView
    warnings: tuple[PropertyManagerWarning, ...] = ()


class UserTransferService:
    def __init__(
        self,
        repository: TransferRepository,
        users: UserDirectory,
        structure: StructureDirectory,
        hierarchy: JobTitleHierarchy,
        invalidator: AuthorizationCacheInvalidator,
        audit_trail: AuditTrail,
        chat_members: ChatMemberSync,
        clock: Callable[[], datetime] | None = None,
        *,
        property_managers: PropertyManagers,
        names: UserRepository,
        structure_names: StructureNames | None = None,
        env: str = "local",
        logger: logging.Logger | None = None,
    ) -> None:
        self._repository = repository
        self._users = users
        self._structure = structure
        self._hierarchy = hierarchy
        self._invalidator = invalidator
        self._audit_trail = audit_trail
        self._chat_members = chat_members
        self._clock = clock or (lambda: datetime.now(UTC))
        self._managers = PropertyManagerChanges(property_managers, names, structure_names)
        self._env = env
        self._logger = logger or _json_stdout_logger(PROPERTY_MANAGERS_LOGGER_NAME)

    def transfer(
        self,
        principal: Principal,
        user_id: str,
        request: TransferRequest,
        access_token: str,
        correlation_id: str | None,
    ) -> TransferOutcome:
        scopes = principal.scopes_of(USERS_TRANSFER)
        if None not in scopes and not scopes & TRANSFER_SCOPES:
            raise PermissionDeniedError(USERS_TRANSFER)

        subject = self._repository.subject(user_id)
        if subject is None:
            raise UserNotFoundError
        if subject.status == UserStatus.INACTIVE:
            raise UserAlreadyInactiveError
        if subject.status not in TRANSFERABLE_STATUSES:
            raise UserInvalidStateError

        requester = self._repository.requester(principal.user_id)
        require_admin_lock(requester, subject)
        # Nada a transferir: sem historico novo (decisao de 2026-10-23).
        if subject.link == request.target:
            raise TransferSameDestinationError
        # Depois do destino igual, para a repeticao de uma transferencia ja feita ser
        # reconhecida (SPEC-018, pesquisa D2). Uma mudanca entre esta leitura e a gravacao e
        # recusada pelo repositorio, que confere o usuario de novo na transacao.
        if request.expected_link is not None and subject.link != request.expected_link:
            raise UserLinkChangedError

        final_roles = self._final_roles(subject, request)
        moves_property = subject.link is not None and subject.link.property_id != request.property_id
        # Sem origem ou na mesma propriedade, nenhuma responsabilidade de propriedade e
        # encerrada: nao ha principal encerrado para `primaryManagers` (pesquisa D6, FR-014).
        if not moves_property and request.primary_managers:
            raise InvalidFieldError("primaryManagers")
        # Quem sai do setor, mesmo sem sair da propriedade, deixa de ser responsavel por ele
        # (SPEC-009, FR-004, caso 9 da historia 2; ADR-036, item 4).
        leaves_sector = subject.link is not None and (
            moves_property or subject.link.sector_id != request.sector_id
        )

        # Valida o destino; sem Estrutura, StructureUnavailableError sobe: HTTP 503.
        link = self._structure.resolve_link(
            request.property_id,
            request.sector_id,
            request.job_title_id,
            access_token,
            correlation_id,
        )
        self._authorize(scopes, requester, subject, request.target, access_token, correlation_id)

        # Responsaveis de propriedade (SPEC-013, ADR-040): so a origem muda, e so quando
        # o usuario sai dela (pesquisa D6). O bloqueio responde antes de gravar (D5). A
        # SPEC-009 acrescenta a saida das listas do setor: a chamada tambem acontece na troca
        # de setor dentro da propriedade, sem efeito nos responsaveis da propriedade.
        change = (
            self._manager_change(principal, subject, request, moves_property)
            if leaves_sector
            else None
        )
        if change is not None:
            self._managers.check(change, correlation_id)

        # O gestor vem do responsavel principal da propriedade de destino (RN-ORG-118), lido
        # antes de gravar: sem Estrutura, nada muda.
        manager = self._structure.names(
            [request.property_id], [], [], access_token, correlation_id
        ).managers.get(request.property_id)

        transfer_id = str(uuid.uuid4())
        applied: list[PropertyManagerChangeResult] = []

        # Toda transferencia invalida o cache do usuario (ADR-030): o alcance das
        # permissoes com escopo depende do vinculo, e nao so dos perfis. Depois, e antes da
        # confirmacao, o efeito sobre os responsaveis, com a chave da transferencia (D5).
        # Falha na Auth API nao chama o `apply`; falha no `apply` desfaz a transacao.
        def before_commit(result: TransferResult) -> None:
            try:
                self._invalidator.invalidate_users([user_id], correlation_id)
                if change is not None:
                    applied.append(self._managers.apply(transfer_id, change, correlation_id))
            except Exception:
                self._record(principal, user_id, request, result, transfer_id, correlation_id, success=False)
                raise

        try:
            result = self._repository.transfer(
                subject, request.target, final_roles, principal.user_id, self._clock(), before_commit
            )
        except Exception:
            if applied:
                self._log_applied_without_commit(transfer_id, correlation_id)
            raise
        # Entre a primeira invalidacao e o commit, a Auth API pode ter recarregado o cache
        # com o vinculo e os perfis anteriores. A segunda, depois do commit, fecha essa
        # janela; e de melhor esforco, porque a transferencia ja foi gravada.
        try:
            self._invalidator.invalidate_users([user_id], correlation_id)
        except AuthorizationCacheUnavailableError:
            logger.warning(
                "Segunda invalidacao do cache de autorizacao falhou",
                extra={"correlationId": correlation_id, "userId": user_id},
            )
        self._record(principal, user_id, request, result, transfer_id, correlation_id)

        # O momento e tomado antes da leitura do estado: o estado enviado ao Chat e sempre
        # tao ou mais novo que o `effectiveAt`, e um aviso atrasado nao desfaz um mais novo.
        effective_at = self._clock()
        record = self._users.get(user_id)
        if record is None:  # pragma: no cover - o usuario acabou de ser gravado
            raise UserNotFoundError

        previous_property = subject.link.property_id if subject.link is not None else None
        if previous_property != request.property_id:
            state = ChatMemberState.from_record(record, effective_at)
            if state is not None:
                self._chat_members.sync(state, correlation_id)

        warnings = applied[0].warnings if applied else ()

        return TransferOutcome(UserView(record, link, manager), warnings)

    def _manager_change(
        self,
        principal: Principal,
        subject: TransferSubject,
        request: TransferRequest,
        moves_property: bool,
    ) -> PropertyManagerChange:
        """`UserPropertyManagerChangeInput` da transferencia para outra propriedade ou para
        outro setor da mesma propriedade.

        `requestedBy` e quem transfere (pesquisa D8); as travas ja recusaram quem nao e
        identificado nem tem vinculo, entao a recusa abaixo nao deve ocorrer.
        `destinationSectorId` vai sempre (SPEC-009, pesquisa D3). `primaryManagers` so vai
        quando o usuario sai da propriedade: na mesma propriedade, nenhuma responsabilidade
        de propriedade e encerrada.
        """

        if subject.link is None or principal.user_id is None:  # pragma: no cover - travas
            raise PermissionDeniedError(USERS_TRANSFER)

        return PropertyManagerChange(
            user_id=subject.user_id,
            kind=ManagerChangeKind.TRANSFER,
            requested_by=principal.user_id,
            origin_property_id=subject.link.property_id,
            destination_property_id=request.property_id,
            primary_managers=request.primary_managers if moves_property else None,
            destination_sector_id=request.sector_id,
        )

    def _log_applied_without_commit(self, transfer_id: str, correlation_id: str | None) -> None:
        """Risco residual do ADR-040 (pesquisa D5): Estrutura aplicou, e o Servico de
        Usuarios nao confirmou. A chave permite a correcao manual pela auditoria do org-api."""

        record = build_log_record(
            level="ERROR",
            service="users-api",
            env=self._env,
            message="Transferencia nao confirmada depois de aplicar os responsaveis de propriedade",
            eventType="property_managers_applied_without_commit",
            operationId=transfer_id,
            correlationId=correlation_id,
        )
        self._logger.error(json.dumps(record, ensure_ascii=False))

    def _final_roles(
        self, subject: TransferSubject, request: TransferRequest
    ) -> frozenset[str] | None:
        """A lista final de perfis na troca de cargo; None quando o cargo nao muda.

        Sem vinculo, ha troca de cargo: o usuario passa a ter um. O `admin` que o usuario
        ja tem e mantido, e a transferencia nunca o atribui (ADR-030).
        """

        job_title_changes = subject.link is None or subject.link.job_title_id != request.job_title_id
        if not job_title_changes:
            if request.roles is not None:
                raise InvalidFieldError("roles")
            return None

        if request.roles is None or ADMIN_ROLE_CODE in request.roles:
            raise InvalidFieldError("roles")
        if self._repository.unknown_roles(request.roles):
            raise InvalidFieldError("roles")
        # Com o `admin` mantido, a lista vazia nao deixa o usuario sem perfil (decisao de
        # 2026-10-23).
        if not request.roles and not subject.is_admin:
            raise UserWithoutRolesError

        kept_admin = {ADMIN_ROLE_CODE} if subject.is_admin else set()

        return frozenset(request.roles) | kept_admin

    def _authorize(
        self,
        scopes: frozenset[str | None],
        requester: Requester,
        subject: TransferSubject,
        target: OfficialLinkIds,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        """Alcance do escopo e trava do cargo inferior (ADR-030); recusa com 403.

        So consulta a arvore de cargos quando precisa: quem tem o `admin` e a permissao sem
        escopo nao depende dela.
        """

        def above(requester_link: OfficialLinkIds, job_title_id: str) -> bool:
            return is_above(self._hierarchy, requester_link, job_title_id, access_token, correlation_id)

        if None not in scopes:
            if requester.link is None or subject.link is None:
                raise PermissionDeniedError(USERS_TRANSFER)
            # Origem e destino no alcance do mesmo escopo (decisao de 2026-10-23).
            reachable = any(
                in_scope(scope, requester.link, target)
                and in_scope(scope, requester.link, subject.link)
                for scope in scopes
                if scope
            )
            if not reachable or not above(requester.link, target.job_title_id):
                raise PermissionDeniedError(USERS_TRANSFER)

        require_lower_subject(self._hierarchy, requester, subject, access_token, correlation_id)

    def _record(
        self,
        principal: Principal,
        user_id: str,
        request: TransferRequest,
        result: TransferResult,
        transfer_id: str,
        correlation_id: str | None,
        *,
        success: bool = True,
    ) -> None:
        """Campos do ADR-008, com o vinculo anterior, o novo e os perfis, sem segredo."""

        metadata: dict[str, Any] = {
            "transferId": transfer_id,
            "previousLink": _link(result.previous_link),
            "officialLink": _link(request.target),
            "rolesChanged": result.roles_changed,
        }
        if result.roles_changed:
            metadata |= {
                "previousRoles": sorted(result.previous_roles),
                "roles": sorted(result.roles),
            }

        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.USER_TRANSFERRED,
                resource_type="user",
                resource_id=user_id,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                success=success,
                metadata=metadata,
            )
        )


def _link(link: OfficialLinkIds | None) -> dict[str, str] | None:
    if link is None:
        return None

    return {
        "propertyId": link.property_id,
        "sectorId": link.sector_id,
        "jobTitleId": link.job_title_id,
    }

