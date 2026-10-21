"""`inviteUser`: convite de funcionario com vinculo oficial (TASK-USER-005, ADR-026).

Ordem: permissao; corpo (data de admissao); e-mail em uso e cargo sem perfil, locais;
vinculo em Estrutura Organizacional; registro do convidado com o envio pendente; emissao
da senha temporaria na Auth API; e-mail de download. So depois do envio o convite e
apresentado como criado. Sem a Auth API ou o envio, a resposta e 503 e a repeticao do
mesmo autor retoma o envio com a mesma chave, sem duas senhas validas.

PENDENTE: a avaliacao de escopo `property`/`sector` do ADR-007 e a trava da hierarquia
de cargos (criterios 6 e 7) dependem de Task propria; sem ela, so a permissao sem escopo
convida (fail closed).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from users_api.application.errors import (
    DownloadEmailUnavailableError,
    InvalidFieldError,
    TemporaryPasswordUnavailableError,
)
from users_api.application.permission_checks import require_unrestricted
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.invitation import (
    DownloadEmailSender,
    InvitationRepository,
    StructureDirectory,
    TemporaryPasswordIssuer,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.invitation import (
    MIN_ADMISSION_DATE,
    InvitationEventType,
    InvitationRequest,
    Inviter,
    OfficialLinkNames,
)
from users_api.domain.permissions import INVITATIONS_CREATE, Principal


@dataclass(frozen=True, slots=True)
class InvitedUser:
    """O que a resposta 201 mostra do convidado (`User` do contrato)."""

    user_id: str
    email: str
    created_at: datetime
    link: OfficialLinkNames
    admission_date: date
    inviter: Inviter | None
    sent_at: datetime
    expires_at: datetime


class InvitationService:
    def __init__(
        self,
        repository: InvitationRepository,
        structure: StructureDirectory,
        issuer: TemporaryPasswordIssuer,
        email_sender: DownloadEmailSender,
        audit_trail: AuditTrail,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._structure = structure
        self._issuer = issuer
        self._email_sender = email_sender
        self._audit_trail = audit_trail
        self._clock = clock or (lambda: datetime.now(UTC))

    def invite(
        self,
        principal: Principal,
        request: InvitationRequest,
        access_token: str,
        correlation_id: str | None,
    ) -> InvitedUser:
        require_unrestricted(principal, INVITATIONS_CREATE)
        self._expire(correlation_id)

        now = self._clock()
        if not MIN_ADMISSION_DATE <= request.admission_date <= now.date():
            raise InvalidFieldError("admissionDate")

        # Locais e baratas antes da chamada remota: nada muda numa recusa.
        self._repository.check(request, principal.user_id)
        link = self._structure.resolve_link(
            request.property_id,
            request.sector_id,
            request.job_title_id,
            access_token,
            correlation_id,
        )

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

        try:
            expires_at = self._issuer.issue(prepared.user_id, prepared.send_id, correlation_id)
            self._email_sender.send_download_email(prepared.email)
        except (TemporaryPasswordUnavailableError, DownloadEmailUnavailableError) as exc:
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
        self._repository.complete(prepared.send_id, sent_at, expires_at, InvitationEventType.SENT)
        self._record(
            AuditAction.INVITATION_SENT,
            prepared.user_id,
            principal,
            correlation_id,
            sendId=prepared.send_id,
            expiresAt=expires_at.isoformat(),
        )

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

    def _expire(self, correlation_id: str | None) -> None:
        """Expiracao detectada ao consultar, sem agendador (decisao de 2026-10-21).

        Roda antes de cada operacao de convite; cada convite vencido e auditado uma vez,
        sem autor, porque quem o expira e o sistema.
        """

        for expired in self._repository.expire(self._clock()):
            self._record(
                AuditAction.INVITATION_EXPIRED,
                expired.user_id,
                None,
                correlation_id,
                expiresAt=expired.expires_at.isoformat(),
            )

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
