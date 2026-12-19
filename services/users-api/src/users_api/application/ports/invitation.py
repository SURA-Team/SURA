"""Ports do convite de funcionario (TASK-USER-005)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Protocol

from users_api.domain.invitation import (
    BatchCancellation,
    BatchCancellationResult,
    ExpiredInvitation,
    InvitationEventType,
    InvitationPage,
    InvitationRecord,
    InvitationRequest,
    Inviter,
    LinkNames,
    OfficialLinkNames,
    PreparedInvitation,
    StartedBatchCancellation,
    StartedCancellation,
)
from users_api.domain.invitation_target import InvitationTarget
from users_api.domain.scope import Reach
from users_api.domain.user import UserStatus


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

    def list_pending(
        self,
        inviter_id: str,
        status: UserStatus | None,
        offset: int,
        limit: int,
        reach: Reach | None = None,
    ) -> InvitationPage:
        """Convites do autor em `invited` ou `invitation_expired` (ou so em `status`), do
        envio mais recente para o mais antigo. Sem envio concluido, o convite fica de fora,
        porque ainda nao foi apresentado como criado. Com `reach` restrito, so os convites
        cujo vinculo indicado esta no alcance (SPEC-020, D8)."""
        ...

    def check_resend(self, user_id: str, inviter_id: str | None) -> InvitationRecord:
        """Recusa, sem alterar nada, o usuario inexistente (UserNotFoundError), o convite
        de outro autor (PermissionDeniedError) e a situacao fora de `invited` e
        `invitation_expired` (UserInvalidStateError)."""
        ...

    def prepare_resend(
        self, user_id: str, inviter_id: str | None, now: datetime
    ) -> PreparedInvitation:
        """Repete as recusas de `check_resend` na mesma transacao, volta o usuario a
        `invited` e cria um envio pendente com chave nova, ou retoma o que ja esta pendente."""
        ...

    def check_cancel(self, user_id: str, inviter_id: str | None) -> InvitationRecord:
        """As recusas de `check_resend`, exceto o cancelamento com a revogacao ainda
        pendente, que a repeticao retoma."""
        ...

    def start_cancellation(
        self, user_id: str, inviter_id: str | None, now: datetime
    ) -> StartedCancellation:
        """Repete as recusas de `check_cancel` na mesma transacao e grava
        `invitation_cancelled` com uma revogacao pendente, ou retoma a pendente."""
        ...

    def confirm_cancellation(self, cancellation_id: str, now: datetime) -> None:
        """Marca a revogacao como confirmada e grava o evento `cancelled`, uma vez so."""
        ...


class InvitationBatchRepository(Protocol):
    """Cancelamento em lote pedido por Estrutura Organizacional (SPEC-010, D2 e D5)."""

    def start_batch_cancellation(
        self,
        cancellation: BatchCancellation,
        targets: Sequence[InvitationTarget],
        requested_by: str | None,
        now: datetime,
    ) -> tuple[StartedBatchCancellation, ...]:
        """Cria um registro pendente por convite dos alvos, ou retoma os da chave, sem mudar
        nenhuma situacao.

        Substitui o registro pendente de outra chave ou do cancelamento individual. Lanca
        OperationKeyConflictError, sem alterar nada, quando a chave ja foi usada com outro
        motivo ou outra origem.
        """
        ...

    def is_unchanged(self, started: StartedBatchCancellation) -> bool:
        """Se o convite continua pendente e sem reenvio, mesmo com o registro substituido."""
        ...

    def confirm_batch_cancellation(
        self,
        cancellation: BatchCancellation,
        started: Sequence[StartedBatchCancellation],
        now: datetime,
    ) -> BatchCancellationResult:
        """Numa so transacao, passa a `invitation_cancelled` os convites ainda pendentes,
        confirma o registro, grava o evento `cancelled` e apaga os envios incompletos (D23).

        O registro do convite aceito ou cancelado nesse meio-tempo e apagado, e ele nao entra
        na quantidade. O registro substituido por outro lote e refeito: o convite continua no
        alcance desta operacao. Lanca InvitationChangedDuringCancellationError, sem mudar
        nada, se algum convite foi reenviado e continua pendente.
        """
        ...


class TemporaryPasswordIssuer(Protocol):
    def issue(
        self,
        user_id: str,
        idempotency_key: str,
        correlation_id: str | None,
        purpose: str | None = None,
    ) -> datetime:
        """`issueTemporaryPassword` da Auth API; devolve `expiresAt`.

        Sem `purpose`, e a emissao do convite; a reativacao informa `reactivation`
        (ADR-056, item 3).

        Lanca TemporaryPasswordUnavailableError sem a confirmacao.
        """
        ...


class TemporaryPasswordRevoker(Protocol):
    def revoke(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        """`revokeTemporaryPassword` da Auth API, no cancelamento do convite.

        Lanca TemporaryPasswordRevocationUnavailableError sem a confirmacao.
        """
        ...


class StructureUnavailableError(Exception):
    """Estrutura Organizacional nao respondeu de forma utilizavel."""


class StructureReadDeniedError(Exception):
    """Estrutura Organizacional recusou quem chama com HTTP 403; o 401 e `AccessTokenRejectedError`."""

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

    def names(
        self,
        property_ids: Iterable[str],
        sector_ids: Iterable[str],
        job_title_ids: Iterable[str],
        access_token: str,
        correlation_id: str | None,
    ) -> LinkNames:
        """Nomes para `officialLink`, uma consulta por identificador distinto.

        Nao valida a situacao. Lanca StructureReadDeniedError e StructureUnavailableError.
        """
        ...
