"""Convite de funcionario com vinculo oficial (TASK-USER-005, ADR-026).

Toda operacao exige `users.invitations.create` e, antes de tudo, detecta os convites
vencidos (`_expire`), que passam a `invitation_expired` uma vez so.

`inviteUser`, na ordem: permissao; corpo (data de admissao); e-mail em uso e cargo sem
perfil, locais; vinculo em Estrutura Organizacional; registro do convidado com o envio
pendente; emissao da senha temporaria na Auth API, que envia o e-mail unico do convite
(ADR-026, TASK-USER-020). So depois da confirmacao da Auth API o convite e apresentado
como criado. Sem ela, a resposta e 503 e a repeticao do mesmo autor retoma o envio com a
mesma chave, sem duas senhas validas. Este servico nao envia e-mail.

Lista, reenvio e cancelamento so alcancam os convites do solicitante; quem nao convidou
recebe 403 (decisao de 2026-10-21, PENDENTE no contrato).

Com a permissao so com escopo (ADR-007, ADR-030; SPEC-020, D8): sem vinculo oficial, 403;
no convite, o destino precisa estar no alcance e o cargo de destino precisa ser inferior
ao de quem convida, na arvore de cargos; na lista, no reenvio e no cancelamento, o
vinculo indicado no convite tambem precisa estar no alcance, mesmo para quem convidou.
"""

from __future__ import annotations

import math
import uuid
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import Any

from users_api.application.errors import (
    InvalidFieldError,
    PermissionDeniedError,
    TemporaryPasswordRevocationUnavailableError,
    TemporaryPasswordUnavailableError,
)
from users_api.application.permission_checks import resolve_reach
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.invitation import (
    InvitationRepository,
    StructureDirectory,
    TemporaryPasswordIssuer,
    TemporaryPasswordRevoker,
)
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.transfer import JobTitleHierarchy
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.invitation import (
    MIN_ADMISSION_DATE,
    InvitationEventType,
    InvitationRecord,
    InvitationRequest,
    Inviter,
    OfficialLinkNames,
    PreparedInvitation,
)
from users_api.domain.permissions import INVITATIONS_CREATE, Principal
from users_api.domain.scope import Reach
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds


@dataclass(frozen=True, slots=True)
class InvitedUser:
    """O que as respostas do convite mostram do convidado (`User` do contrato)."""

    user_id: str
    email: str
    created_at: datetime
    link: OfficialLinkNames
    admission_date: date | None
    inviter: Inviter | None
    # Nulos enquanto nenhum envio foi concluido.
    sent_at: datetime | None
    expires_at: datetime | None
    status: UserStatus = UserStatus.INVITED


@dataclass(frozen=True, slots=True)
class InvitationListResult:
    items: tuple[InvitedUser, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class InvitationService:
    def __init__(
        self,
        repository: InvitationRepository,
        structure: StructureDirectory,
        issuer: TemporaryPasswordIssuer,
        revoker: TemporaryPasswordRevoker,
        audit_trail: AuditTrail,
        links: OfficialLinkRepository,
        hierarchy: JobTitleHierarchy,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._structure = structure
        self._issuer = issuer
        self._revoker = revoker
        self._audit_trail = audit_trail
        self._links = links
        self._hierarchy = hierarchy
        self._clock = clock or (lambda: datetime.now(UTC))

    def invite(
        self,
        principal: Principal,
        request: InvitationRequest,
        access_token: str,
        correlation_id: str | None,
    ) -> InvitedUser:
        reach = resolve_reach(principal, INVITATIONS_CREATE, self._links)
        self._expire(correlation_id)

        now = self._clock()
        if not MIN_ADMISSION_DATE <= request.admission_date <= now.date():
            raise InvalidFieldError("admissionDate")
        # Destino fora do alcance: 403 antes de qualquer consulta, sem revelar se o e-mail
        # esta em uso.
        target = OfficialLinkIds(request.property_id, request.sector_id, request.job_title_id)
        if not reach.covers(target):
            raise PermissionDeniedError(INVITATIONS_CREATE)

        # E-mail em uso, local e barato, antes da chamada remota: nada muda numa recusa.
        # O cargo sem perfil so e conferido no `prepare`, depois da Estrutura: um cargo
        # inexistente e 400 antes de ser 409 (TASK-INFRA-019).
        self._repository.check(request, principal.user_id)
        link = self._structure.resolve_link(
            request.property_id,
            request.sector_id,
            request.job_title_id,
            access_token,
            correlation_id,
        )
        self._require_lower_job_title(reach, target, access_token, correlation_id)

        prepared = self._repository.prepare(request, principal.user_id, now)
        if not prepared.resumed:
            self._record(
                AuditAction.USER_INVITED,
                prepared.user_id,
                principal,
                correlation_id,
                sendId=prepared.send_id,
                propertyId=request.property_id,
                sectorId=request.sector_id,
                jobTitleId=request.job_title_id,
            )

        sent_at, expires_at = self._send(prepared, principal, correlation_id, InvitationEventType.SENT)

        return InvitedUser(
            user_id=prepared.user_id,
            email=prepared.email,
            created_at=prepared.created_at,
            link=link,
            admission_date=request.admission_date,
            inviter=self._repository.inviter(principal.user_id),
            sent_at=sent_at,
            expires_at=expires_at,
        )

    def resend(
        self,
        principal: Principal,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> InvitedUser:
        """Reenvio: nova senha temporaria, com chave nova; a Auth API envia de novo o
        e-mail unico do convite (ADR-026).

        Os nomes do vinculo sao buscados antes de mudar algo: sem Estrutura, 503 e nada
        muda. Sem a confirmacao da Auth API, o envio fica pendente e a repeticao o retoma
        com a mesma chave, como no `inviteUser`.
        """

        reach = resolve_reach(principal, INVITATIONS_CREATE, self._links)
        self._expire(correlation_id)

        record = self._repository.check_resend(user_id, principal.user_id)
        _require_in_reach(reach, record)
        [user] = self._present(principal, (record,), access_token, correlation_id)

        prepared = self._repository.prepare_resend(user_id, principal.user_id, self._clock())
        if not prepared.resumed:
            self._record(
                AuditAction.INVITATION_RESENT,
                user_id,
                principal,
                correlation_id,
                sendId=prepared.send_id,
            )

        sent_at, expires_at = self._send(
            prepared, principal, correlation_id, InvitationEventType.RESENT
        )

        return replace(user, status=UserStatus.INVITED, sent_at=sent_at, expires_at=expires_at)

    def cancel(
        self,
        principal: Principal,
        user_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> InvitedUser:
        """Cancelamento, como a inativacao da TASK-USER-002.

        `invitation_cancelled` e gravado antes da chamada a Auth API, para o login ja ser
        negado (RN-AUTH-01), e o sucesso so e devolvido depois da confirmacao da
        revogacao. Sem ela, 503, e a repeticao retoma com a mesma chave.
        """

        reach = resolve_reach(principal, INVITATIONS_CREATE, self._links)
        self._expire(correlation_id)

        record = self._repository.check_cancel(user_id, principal.user_id)
        _require_in_reach(reach, record)
        [user] = self._present(principal, (record,), access_token, correlation_id)

        started = self._repository.start_cancellation(user_id, principal.user_id, self._clock())
        if not started.resumed:
            self._record(
                AuditAction.INVITATION_CANCELLED,
                user_id,
                principal,
                correlation_id,
                cancellationId=started.cancellation_id,
            )

        try:
            self._revoker.revoke(user_id, started.cancellation_id, correlation_id)
        except TemporaryPasswordRevocationUnavailableError:
            self._record(
                AuditAction.TEMPORARY_PASSWORD_REVOKED,
                user_id,
                principal,
                correlation_id,
                success=False,
                cancellationId=started.cancellation_id,
            )
            raise

        self._repository.confirm_cancellation(started.cancellation_id, self._clock())
        self._record(
            AuditAction.TEMPORARY_PASSWORD_REVOKED,
            user_id,
            principal,
            correlation_id,
            cancellationId=started.cancellation_id,
        )

        return replace(user, status=UserStatus.INVITATION_CANCELLED)

    def _send(
        self,
        prepared: PreparedInvitation,
        principal: Principal,
        correlation_id: str | None,
        event: InvitationEventType,
    ) -> tuple[datetime, datetime]:
        """Emissao da senha temporaria e conclusao do envio.

        A Auth API envia o e-mail unico do convite e so confirma a emissao depois de o
        envio ser aceito; o convite e apresentado como enviado assim que ela confirma
        (ADR-026, TASK-USER-020). Devolve `sentAt` e `expiresAt`. Cada resultado e
        auditado, sem a senha.
        """

        try:
            expires_at = self._issuer.issue(prepared.user_id, prepared.send_id, correlation_id)
        except TemporaryPasswordUnavailableError as exc:
            self._record(
                AuditAction.INVITATION_SENT,
                prepared.user_id,
                principal,
                correlation_id,
                success=False,
                sendId=prepared.send_id,
                failure=type(exc).__name__,
            )
            raise

        sent_at = self._clock()
        self._repository.complete(prepared.send_id, sent_at, expires_at, event)
        self._record(
            AuditAction.INVITATION_SENT,
            prepared.user_id,
            principal,
            correlation_id,
            sendId=prepared.send_id,
            expiresAt=expires_at.isoformat(),
        )

        return sent_at, expires_at

    def list_invitations(
        self,
        principal: Principal,
        status: UserStatus | None,
        page: int,
        page_size: int,
        access_token: str,
        correlation_id: str | None,
    ) -> InvitationListResult:
        """Convites pendentes do solicitante. Pagina alem da ultima devolve a ultima, como
        o parametro `page` do contrato."""

        reach = resolve_reach(principal, INVITATIONS_CREATE, self._links)
        self._expire(correlation_id)

        # Sem usuario no token, nao ha convites dele.
        if principal.user_id is None:
            return InvitationListResult((), page, page_size, 0, 0)

        effective_page = page
        result = self._repository.list_pending(
            principal.user_id, status, (page - 1) * page_size, page_size, reach
        )
        total_pages = math.ceil(result.total_items / page_size)
        if total_pages and page > total_pages:
            effective_page = total_pages
            result = self._repository.list_pending(
                principal.user_id, status, (total_pages - 1) * page_size, page_size, reach
            )

        return InvitationListResult(
            items=self._present(principal, result.items, access_token, correlation_id),
            page=effective_page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=total_pages,
        )

    def _present(
        self,
        principal: Principal,
        records: tuple[InvitationRecord, ...],
        access_token: str,
        correlation_id: str | None,
    ) -> tuple[InvitedUser, ...]:
        """Os convites com os nomes de Estrutura, buscados uma vez por id distinto."""

        if not records:
            return ()

        names = self._structure.names(
            [record.property_id for record in records],
            [record.sector_id for record in records],
            [record.job_title_id for record in records],
            access_token,
            correlation_id,
        )
        # So o autor ve, reenvia e cancela os convites: quem convidou e o solicitante.
        inviter = self._repository.inviter(principal.user_id)

        return tuple(
            InvitedUser(
                user_id=record.user_id,
                email=record.email,
                created_at=record.created_at,
                link=names.link(record.property_id, record.sector_id, record.job_title_id),
                admission_date=record.admission_date,
                inviter=inviter,
                sent_at=record.sent_at,
                expires_at=record.expires_at,
                status=record.status,
            )
            for record in records
        )

    def _require_lower_job_title(
        self,
        reach: Reach,
        target: OfficialLinkIds,
        access_token: str,
        correlation_id: str | None,
    ) -> None:
        """Com escopo, o cargo de destino precisa estar abaixo do de quem convida (ADR-030).

        So consulta a arvore de cargos quando a permissao veio apenas com escopo.
        """

        if reach.unrestricted or reach.link is None:
            return

        ancestors = self._hierarchy.ancestors(target.job_title_id, access_token, correlation_id)
        if reach.link.job_title_id not in ancestors:
            raise PermissionDeniedError(INVITATIONS_CREATE)

    def _expire(self, correlation_id: str | None) -> None:
        expire_overdue(self._repository, self._audit_trail, self._clock(), correlation_id)

    def _record(
        self,
        action: AuditAction,
        user_id: str,
        principal: Principal | None,
        correlation_id: str | None,
        *,
        success: bool = True,
        **metadata: Any,
    ) -> None:
        """Campos do ADR-008: quem executou, acao, recurso, resultado, data e correlacao."""

        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=action,
                resource_type="user",
                resource_id=user_id,
                user_id=principal.user_id if principal is not None else None,
                correlation_id=correlation_id,
                success=success,
                metadata=metadata,
            )
        )


def _require_in_reach(reach: Reach, record: InvitationRecord) -> None:
    """O convite fora do alcance responde 403, mesmo para quem convidou (SPEC-020, D8)."""

    link = OfficialLinkIds(record.property_id, record.sector_id, record.job_title_id)
    if not reach.covers(link):
        raise PermissionDeniedError(INVITATIONS_CREATE)


def expire_overdue(
    repository: InvitationRepository,
    audit_trail: AuditTrail,
    now: datetime,
    correlation_id: str | None,
) -> None:
    """Expiracao detectada ao consultar, sem agendador (decisao de 2026-10-21).

    Roda antes de cada operacao de convite e da consulta de usuarios (TASK-USER-006);
    cada convite vencido e auditado uma vez, sem autor, porque quem o expira e o sistema.
    """

    for expired in repository.expire(now):
        audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.INVITATION_EXPIRED,
                resource_type="user",
                resource_id=expired.user_id,
                user_id=None,
                correlation_id=correlation_id,
                success=True,
                metadata={"expiresAt": expired.expires_at.isoformat()},
            )
        )
