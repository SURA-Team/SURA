"""Port do cancelamento dos convites pendentes ao concluir uma operacao (SPEC-010, D1 a D3).

Os convites pertencem ao Servico de Usuarios (ADR-001), que os cancela em
`cancelPendingInvitations`. O org-api chama a operacao antes de confirmar a propria transacao.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CancellationTarget:
    """Alcance do cancelamento: o convite bate com todos os campos informados.

    `property_ids` vazio quer dizer "em qualquer propriedade".
    """

    property_ids: tuple[str, ...] = ()
    sector_id: str | None = None
    job_title_id: str | None = None


@dataclass(frozen=True, slots=True)
class CancellationRequest:
    """Pedido de cancelamento de uma operacao, com a chave gerada para a requisicao (D5)."""

    operation_key: str
    reason: str
    operation: str
    resource_type: str
    resource_id: str
    targets: tuple[CancellationTarget, ...]


class CancellationOutcome(str, Enum):
    """O que aconteceu com os convites quando a estrutura nao mudou (D13, D22 e D24)."""

    CONFIRMED = "confirmed"
    UNKNOWN = "unknown"
    PARTIAL = "partial"


class InvitationCancellationError(Exception):
    """O cancelamento nao foi confirmado, e a operacao nao pode ser concluida (D22).

    `outcome` e None quando se sabe que nenhum convite mudou de situacao: nenhuma chamada
    saiu, ou todas tiveram como resposta 503 `SERVICE_UNAVAILABLE` ou 4xx. `cancelled_count` e a
    quantidade dos blocos ja concluidos (D24). `status_code` e `error_code` sao os da ultima
    resposta, e `refused` indica o 4xx, um defeito de integracao ou de configuracao.
    """

    def __init__(
        self,
        outcome: CancellationOutcome | None = None,
        cancelled_count: int = 0,
        status_code: int | None = None,
        error_code: str | None = None,
        refused: bool = False,
    ) -> None:
        super().__init__(outcome, status_code, error_code)
        self.outcome = outcome
        self.cancelled_count = cancelled_count
        self.status_code = status_code
        self.error_code = error_code
        self.refused = refused


class InvitationCanceller(Protocol):
    def cancel(self, request: CancellationRequest) -> int:
        """Cancela os convites pendentes do alcance e devolve quantos foram cancelados.

        Lanca InvitationCancellationError quando o Servico de Usuarios nao confirma.
        """
        ...


@dataclass(frozen=True, slots=True)
class CancellationFailure:
    """Falha a registrar no log de erro, sem dado pessoal (D13 e D22)."""

    operation_key: str
    operation: str
    resource_type: str
    resource_id: str
    correlation_id: str | None
    outcome: CancellationOutcome | None
    cancelled_invitations_count: int | None = None
    status_code: int | None = None
    error_code: str | None = None
    error_type: str | None = None


class CancellationFailureLog(Protocol):
    """Log de erro da excecao da spec e da recusa do Servico de Usuarios."""

    def record(self, failure: CancellationFailure) -> None: ...
