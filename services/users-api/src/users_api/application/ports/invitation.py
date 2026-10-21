"""Ports do convite de funcionario (TASK-USER-005)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from users_api.domain.invitation import (
    ExpiredInvitation,
    InvitationEventType,
    InvitationRequest,
    Inviter,
    OfficialLinkNames,
    PreparedInvitation,
)


class InvitationRepository(Protocol):
    def check(self, request: InvitationRequest, inviter_id: str | None) -> None:
        """Recusa, sem alterar nada, o e-mail em uso e o cargo sem perfil.

        Lanca uma `InvitationConflictError`. O envio pendente do mesmo autor nao e
        conflito: a repeticao retoma o envio.
        """
        ...

    def prepare(
        self, request: InvitationRequest, inviter_id: str | None, now: datetime
    ) -> PreparedInvitation:
        """Registra o convidado em `invited`, com vinculo, admissao, copia dos perfis do
        cargo e um envio pendente; ou retoma o envio pendente do mesmo autor.

        Repete as verificacoes de `check` na mesma transacao.
        """
        ...

    def complete(
        self, send_id: str, sent_at: datetime, expires_at: datetime, event: InvitationEventType
    ) -> None:
        """Marca o envio como concluido, grava a validade da senha temporaria e o evento
        do historico (`sent` ou `resent`). Um envio ja concluido nao muda."""
        ...

    def expire(self, now: datetime) -> tuple[ExpiredInvitation, ...]:
        """Passa a `invitation_expired` os convidados com a validade vencida e grava a
        expiracao no historico, na mesma transacao.

        A condicao `invited` faz cada convite expirar uma vez so; quem tem envio pendente
        fica de fora, porque a repeticao do envio troca a validade.
        """
        ...

    def inviter(self, user_id: str | None) -> Inviter | None:
        """Quem convidou, com o nome ou, sem ele, o e-mail."""
        ...


class TemporaryPasswordIssuer(Protocol):
    def issue(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> datetime:
        """`issueTemporaryPassword` da Auth API; devolve `expiresAt`.

        Lanca TemporaryPasswordUnavailableError sem a confirmacao.
        """
        ...


class DownloadEmailSender(Protocol):
    def send_download_email(self, email: str) -> None:
        """E-mail com o link de download do aplicativo (ADR-026), sem segredo.

        Lanca DownloadEmailUnavailableError se o envio nao for aceito.
        """
        ...


class StructureUnavailableError(Exception):
    """Estrutura Organizacional nao respondeu de forma utilizavel."""


class StructureReadDeniedError(Exception):
    """Estrutura Organizacional recusou quem chama com HTTP 401 ou 403."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


class StructureDirectory(Protocol):
    def resolve_link(
        self,
        property_id: str,
        sector_id: str,
        job_title_id: str,
        access_token: str,
        correlation_id: str | None,
    ) -> OfficialLinkNames:
        """Valida o vinculo e devolve os nomes.

        Propriedade inexistente ou inativa, setor fora do tipo da propriedade ou inativo
        e cargo inativo ou fora do setor lancam InvalidFieldError com o campo recusado.
        Lanca tambem StructureReadDeniedError e StructureUnavailableError.
        """
        ...
