"""Regras puras dos periodos de participacao (modelo de dados da SPEC-022).

Cada participacao e um periodo, com `joined_at` e `left_at`. Quem sai e volta ganha um
periodo novo (DEC-017 q2 e q3). Aqui ficam a abertura e o encerramento do periodo e a
sucessao do dono, sem banco: os repositorios gravam o resultado.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from chat_api.domain.conversation import ParticipantRole
from chat_api.domain.conversation_request import RequestState, RequestStatus


class LeftReason(StrEnum):
    LEFT = "left"
    REMOVED = "removed"
    TRANSFERRED = "transferred"
    INACTIVATED = "inactivated"


class ParticipationClosedError(ValueError):
    """O periodo ja foi encerrado."""


class InvalidSuccessorError(ValueError):
    """O novo dono indicado nao e um participante vigente da conversa, alem do dono."""


class SuccessorRequiredError(ValueError):
    """O dono saiu sem indicar o novo dono e restam outros participantes (FR-010b)."""


@dataclass(frozen=True, slots=True)
class Participation:
    """Periodo de participacao de um colaborador numa conversa."""

    user_id: str
    role: ParticipantRole
    can_publish: bool
    joined_at: datetime
    left_at: datetime | None = None
    left_reason: LeftReason | None = None
    removed_by: str | None = None
    # Ultimo `seq` visto no periodo (SPEC-024, pesquisa R9). Na entrada, o repositorio
    # grava o `last_seq` da conversa naquele momento: quem entra so ve dali em diante
    # (DEC-017 q3). Depois, so avanca.
    last_read_seq: int = 0
    # Ate onde a entrega implicita e a leitura ja gravaram recibos no periodo (SPEC-025,
    # data-model, `delivered_seq`). So o repositorio dos recibos a avanca.
    delivered_seq: int = 0
    # Limites do periodo por `seq` (SPEC-026, pesquisa R1): o `last_seq` da conversa na
    # entrada e na saida, gravados pelo repositorio dentro da trava da conversa.
    joined_seq: int = 0
    left_seq: int | None = None
    # So na conversa 1 pra 1 (SPEC-023, modelo de dados): o estado da solicitacao para
    # este participante, o `seq` da primeira mensagem da solicitacao atual e quando a
    # pessoa restrita autorizou o outro lado a escrever.
    request_status: RequestStatus | None = None
    request_first_seq: int | None = None
    continuation_authorized_at: datetime | None = None

    @property
    def request_state(self) -> RequestState | None:
        """Estado da solicitacao; None nos grupos e canais."""

        if self.request_status is None:
            return None
        return RequestState(self.request_status, self.request_first_seq)

    @property
    def authorized_continuation(self) -> bool:
        return self.continuation_authorized_at is not None

    @property
    def is_current(self) -> bool:
        return self.left_at is None

    def close(
        self,
        at: datetime,
        reason: LeftReason,
        removed_by: str | None = None,
    ) -> Participation:
        """Encerra o periodo. `removed_by` so vale na remocao."""

        if not self.is_current:
            raise ParticipationClosedError
        if removed_by is not None and reason is not LeftReason.REMOVED:
            raise ValueError("removed_by so vale com o motivo removed.")
        return replace(
            self,
            left_at=max(at, self.joined_at),
            left_reason=reason,
            removed_by=removed_by,
        )

    def promote_to_owner(self, *, publishes: bool) -> Participation:
        """Torna o participante dono. No canal manual, o novo dono passa a publicar."""

        if not self.is_current:
            raise ParticipationClosedError
        return replace(
            self, role=ParticipantRole.OWNER, can_publish=self.can_publish or publishes
        )


def open_period(
    user_id: str,
    at: datetime,
    *,
    role: ParticipantRole = ParticipantRole.MEMBER,
    can_publish: bool = False,
    request_status: RequestStatus | None = None,
) -> Participation:
    """Abre um periodo novo, sempre numa linha nova.

    O `last_read_seq` do periodo e o `last_seq` da conversa na entrada, gravado pelo
    repositorio na mesma instrucao que abre o periodo (DEC-017 q3). `request_status` so
    na conversa 1 pra 1 (SPEC-023).
    """

    return Participation(
        user_id=user_id,
        role=role,
        can_publish=can_publish,
        joined_at=at,
        request_status=request_status,
    )


def successor_on_leave(
    owner_id: str,
    current: Sequence[Participation],
    new_owner_id: str | None,
) -> str | None:
    """Sucessor do dono que sai por vontade propria (FR-010b, pesquisa R7).

    Sem outros participantes vigentes, o dono sai sem sucessor (devolve None). Com outros,
    `new_owner_id` e obrigatorio e precisa ser um deles.
    """

    others = {p.user_id for p in current if p.is_current and p.user_id != owner_id}
    if not others:
        return None
    if new_owner_id is None:
        raise SuccessorRequiredError
    if new_owner_id not in others:
        raise InvalidSuccessorError
    return new_owner_id


def successor_on_inactivation(
    owner_id: str, current: Sequence[Participation]
) -> str | None:
    """Sucessor do dono inativado: o participante vigente com o `joined_at` mais antigo.

    O desempate pelo identificador deixa o resultado deterministico. Sem outros
    participantes vigentes, nao ha sucessor.
    """

    candidates = [p for p in current if p.is_current and p.user_id != owner_id]
    if not candidates:
        return None
    return min(candidates, key=lambda p: (p.joined_at, p.user_id)).user_id


@dataclass(frozen=True, slots=True)
class SeqRange:
    """Faixa de `seq` visivel: `seq > after_seq` e (`up_to_seq` nulo ou `seq <= up_to_seq`).

    `up_to_seq` nulo e o periodo vigente, aberto para as mensagens que ainda vao chegar.
    """

    after_seq: int
    up_to_seq: int | None = None

    def contains(self, seq: int) -> bool:
        return seq > self.after_seq and (self.up_to_seq is None or seq <= self.up_to_seq)


def visible_ranges(periods: Sequence[Participation]) -> tuple[SeqRange, ...]:
    """Faixas de `seq` que uma pessoa ve numa conversa (SPEC-026, data-model.md).

    A mensagem e visivel quando esta em pelo menos um dos periodos da pessoa. Sem periodo,
    nenhuma faixa. O periodo encerrado sem mensagem (`left_seq == joined_seq`) nao gera
    faixa, e as faixas que se encostam viram uma so. A ordem e crescente de `seq`.
    """

    ordered = sorted(periods, key=lambda p: p.joined_seq)
    ranges: list[SeqRange] = []
    for period in ordered:
        if period.left_seq is not None and period.left_seq <= period.joined_seq:
            continue
        if ranges:
            last = ranges[-1]
            if last.up_to_seq is None:
                # O periodo vigente ja cobre tudo dali em diante.
                break
            if period.joined_seq <= last.up_to_seq:
                up_to = (
                    None if period.left_seq is None else max(period.left_seq, last.up_to_seq)
                )
                ranges[-1] = SeqRange(last.after_seq, up_to)
                continue
        ranges.append(SeqRange(period.joined_seq, period.left_seq))
    return tuple(ranges)
