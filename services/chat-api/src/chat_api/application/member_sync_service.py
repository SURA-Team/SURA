"""Sincronizacao da participacao nos canais automaticos com a lotacao (ADR-042; R3).

Recebe o estado atual do colaborador no Servico de Usuarios, e nao um evento, e ajusta a
participacao conforme a decisao pura de `domain/member.py` e a tabela de transicoes do
modelo de dados:

- `active`: participa do canal geral e, com propriedade, do canal dela, criado na
  primeira vez; sai do canal de outra propriedade (`transferred`);
- `inactive`: sai de todos os grupos e canais (`inactivated`); nos grupos e canais
  manuais de que era dono, o participante vigente com a entrada mais antiga vira dono;
  as conversas 1 pra 1 ficam como estao (DEC-007 q2);
- reativacao: volta so aos canais automaticos.

Tudo numa transacao por colaborador, com o historico na mesma transacao (ADR-029) e uma
trava por colaborador, para que avisos simultaneos nao se misturem. As entradas e saidas
automaticas vao so para o historico, sem evento de auditoria (pesquisa R11).

Na mudanca de situacao, a presenca e ajustada na mesma transacao (SPEC-027): a
inativacao apaga as linhas de presenca do colaborador e as duas mudancas avisam quem o
assina.

Na inativacao, depois do commit, as conexoes em tempo real do colaborador sao fechadas
em todas as instancias com `connection.closing` `userInactivated` (SPEC-024, FR-008). Uma
falha nesse aviso fica no log e nao desfaz a sincronizacao: a sessao ja foi revogada
(ADR-005), e a conexao vence no prazo do token.

Ordem das travas: primeiro a do colaborador, depois a de cada grupo ou canal manual, na
ordem dos identificadores. A criacao e a adicao de participantes seguem a mesma ordem
(`group_and_channel_service.py`), para que uma nao espere pela outra em ciclo.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from chat_api.application.errors import OwnerPromotionFailedError
from chat_api.application.ports.realtime import RealtimeLogPort, UserConnectionCloser
from chat_api.application.ports.repositories import (
    ConversationRepository,
    CurrentParticipation,
    HistoryRepository,
    Repositories,
    UnitOfWork,
)
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.history import HistoryAction, HistoryEntry, HistoryReason
from chat_api.domain.member import (
    AutomaticReason,
    MemberState,
    MemberStatus,
    MemberSyncDecision,
    decide,
)
from chat_api.domain.participation import (
    LeftReason,
    open_period,
    successor_on_inactivation,
)
from chat_api.domain.realtime import CloseReason


@dataclass(frozen=True, slots=True)
class MemberSyncResult:
    """O que a sincronizacao fez, para os testes e o resumo da reconciliacao."""

    ignored: bool = False
    changed: bool = False
    joined: tuple[str, ...] = ()
    departed: tuple[str, ...] = ()


def utc_now() -> datetime:
    return datetime.now(UTC)


class MemberSyncService:
    """Aplica o estado do colaborador a participacao, numa transacao por colaborador."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        clock: Callable[[], datetime] = utc_now,
        *,
        connections: UserConnectionCloser | None = None,
        log: RealtimeLogPort | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._connections = connections
        self._log = log

    def apply(
        self, user_id: str, incoming: MemberState, correlation_id: str | None
    ) -> MemberSyncResult:
        """Aplica o estado recebido de `syncChatMember`. Repetir nao muda nada."""

        with self._unit_of_work() as repos:
            result = _apply(repos, user_id, incoming, correlation_id, self._clock())
        self._after_commit(user_id, incoming.status, result, correlation_id)
        return result

    def apply_if_changed(
        self,
        user_id: str,
        status: MemberStatus,
        property_id: str | None,
        correlation_id: str | None,
        read_at: datetime,
    ) -> MemberSyncResult:
        """Correcao no acesso e reconciliacao: aplica so se o Chat estiver diferente.

        `read_at` e o momento em que o estado foi lido no Servico de Usuarios e vale como
        `effectiveAt` (modelo de dados, `chat_members.effective_at`). Assim, uma leitura
        anterior a um aviso `syncChatMember` ja aplicado e ignorada e nao desfaz o aviso.
        Sem diferenca, nada e gravado, nem a data.
        """

        with self._unit_of_work() as repos:
            repos.members.lock(user_id)
            stored = repos.members.get(user_id)
            current = repos.conversations.list_current_for_user(user_id)
            if _is_up_to_date(stored, status, property_id, current):
                return MemberSyncResult()
            incoming = MemberState(
                status, property_id if status is MemberStatus.ACTIVE else None, read_at
            )
            result = _apply(repos, user_id, incoming, correlation_id, self._clock())
        self._after_commit(user_id, status, result, correlation_id)
        return result

    def _after_commit(
        self,
        user_id: str,
        status: MemberStatus,
        result: MemberSyncResult,
        correlation_id: str | None,
    ) -> None:
        """Na inativacao aplicada, fecha as conexoes em tempo real do colaborador."""

        if status is not MemberStatus.INACTIVE or result.ignored or self._connections is None:
            return
        try:
            self._connections.close_user_connections(
                user_id, CloseReason.USER_INACTIVATED.value, correlation_id
            )
        except Exception as exc:  # noqa: BLE001 - a sincronizacao ja foi gravada
            if self._log is not None:
                self._log.close_user_failure(
                    correlation_id=correlation_id, error_type=type(exc).__name__
                )


def _is_up_to_date(
    stored: MemberState | None,
    status: MemberStatus,
    property_id: str | None,
    current: list[CurrentParticipation],
) -> bool:
    expected_property = property_id if status is MemberStatus.ACTIVE else None
    if stored is None:
        return False
    if stored.status is not status or stored.property_id != expected_property:
        return False
    automatic = {
        item.conversation.shape.channel_kind: item.conversation.shape.property_id
        for item in current
        if item.conversation.shape.is_automatic_channel
    }
    property_channels = [
        item.conversation.shape.property_id
        for item in current
        if item.conversation.shape.channel_kind is ChannelKind.PROPERTY
    ]
    if status is MemberStatus.INACTIVE:
        return not any(
            item.conversation.shape.type is not ConversationType.DIRECT for item in current
        )
    expected_channels = [expected_property] if expected_property else []
    return ChannelKind.GENERAL in automatic and property_channels == expected_channels


def _apply(
    repos: Repositories,
    user_id: str,
    incoming: MemberState,
    correlation_id: str | None,
    now: datetime,
) -> MemberSyncResult:
    members = repos.members
    conversations = repos.conversations
    history = repos.history

    members.lock(user_id)
    stored = members.get(user_id)
    current = conversations.list_current_for_user(user_id)
    property_channel_ids = tuple(
        item.conversation.shape.property_id or ""
        for item in current
        if item.conversation.shape.channel_kind is ChannelKind.PROPERTY
    )
    decision = decide(incoming, stored, property_channel_ids)
    if decision.ignored:
        return MemberSyncResult(ignored=True)

    # As datas dos periodos e do historico sao as da mudanca no Servico de Usuarios.
    at = incoming.effective_at
    if decision.leave_all:
        departed = _inactivate(conversations, history, user_id, current, at, correlation_id)
        joined: tuple[str, ...] = ()
    else:
        joined, departed = _sync_automatic(
            conversations, history, user_id, current, decision, at, correlation_id
        )

    members.save(user_id, incoming, now)
    _sync_presence(repos, user_id, stored, incoming, correlation_id)
    return MemberSyncResult(
        changed=bool(joined or departed) or stored != incoming,
        joined=joined,
        departed=departed,
    )


def _sync_presence(
    repos: Repositories,
    user_id: str,
    stored: MemberState | None,
    incoming: MemberState,
    correlation_id: str | None,
) -> None:
    """Presenca na mudanca de situacao (SPEC-027, R3; FR-005), na mesma transacao.

    Na inativacao, as linhas do colaborador sao apagadas, sem carencia; na reativacao,
    so o aviso, para quem assina passar de "sem indicador" a ausente ou online. Um
    batimento logo depois da inativacao pode regravar uma linha, mas o colaborador
    continua `hidden` pelo `chat_members.status`.
    """

    if stored is not None and stored.status is incoming.status:
        return
    if incoming.status is MemberStatus.INACTIVE:
        repos.presence.delete_user(user_id)
    repos.notifier.notify_presence(user_id, correlation_id)


def _sync_automatic(
    conversations: ConversationRepository,
    history: HistoryRepository,
    user_id: str,
    current: list[CurrentParticipation],
    decision: MemberSyncDecision,
    at: datetime,
    correlation_id: str | None,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    reason = HistoryReason((decision.join_reason or AutomaticReason.ACTIVATION).value)
    joined: list[str] = []
    departed: list[str] = []

    leaving = [
        item
        for item in current
        if item.conversation.shape.channel_kind is ChannelKind.PROPERTY
        and item.conversation.shape.property_id in decision.leave_property_ids
    ]
    targets = []
    if decision.join_general:
        targets.append(conversations.get_general_channel())
    if decision.join_property_id is not None:
        targets.append(conversations.get_or_create_property_channel(decision.join_property_id, at))

    # Os limites do periodo por `seq` sao lidos sob a trava da conversa (SPEC-026,
    # pesquisa R1). A ordem fixa das travas evita impasse entre duas sincronizacoes.
    for conversation_id in sorted(
        {item.conversation.id for item in leaving} | {c.id for c in targets}
    ):
        conversations.lock_conversation(conversation_id)

    for item in leaving:
        if conversations.close_participation(
            item.conversation.id, user_id, at, LeftReason.TRANSFERRED
        ):
            departed.append(item.conversation.id)
            history.append(
                item.conversation.id,
                HistoryEntry(
                    HistoryAction.PARTICIPANT_DEPARTED,
                    at,
                    subject_user_id=user_id,
                    reason=HistoryReason.TRANSFER,
                    correlation_id=correlation_id,
                    # Destino, para o aviso do proprio transferido (CHAT 26.10; SPEC-026,
                    # pesquisa R5). Sem propriedade nova, fica sem destino.
                    target_property_id=decision.join_property_id,
                ),
            )

    for conversation in targets:
        if conversations.open_participation(conversation.id, open_period(user_id, at)):
            joined.append(conversation.id)
            history.append(
                conversation.id,
                HistoryEntry(
                    HistoryAction.PARTICIPANT_JOINED,
                    at,
                    subject_user_id=user_id,
                    reason=reason,
                    correlation_id=correlation_id,
                ),
            )

    return tuple(joined), tuple(departed)


def _inactivate(
    conversations: ConversationRepository,
    history: HistoryRepository,
    user_id: str,
    current: list[CurrentParticipation],
    at: datetime,
    correlation_id: str | None,
) -> tuple[str, ...]:
    """Sai de grupos e canais; a conversa 1 pra 1 fica (DEC-007 q2).

    Os grupos e canais manuais ficam travados ate o fim da transacao, antes da escolha do
    sucessor: a saida, a adicao, a remocao e outra inativacao no mesmo grupo esperam, e o
    sucessor escolhido continua vigente ate a promocao (FR-010b). Sob a trava, o papel do
    colaborador e lido de novo, porque o dono que saiu pode te-lo indicado como sucessor
    depois da leitura de `current`.
    """

    # Os canais automaticos tambem: o `left_seq` e lido sob a trava (SPEC-026, R1).
    for conversation_id in sorted(
        item.conversation.id
        for item in current
        if item.conversation.shape.type is not ConversationType.DIRECT
    ):
        conversations.lock_conversation(conversation_id)

    departed: list[str] = []
    for item in current:
        conversation = item.conversation
        if conversation.shape.type is ConversationType.DIRECT:
            continue

        successor: str | None = None
        if conversation.shape.is_managed:
            participation = conversations.get_current_participation(conversation.id, user_id)
            if participation is None:
                continue
            if participation.role is ParticipantRole.OWNER:
                successor = successor_on_inactivation(
                    user_id, conversations.list_current_participations(conversation.id)
                )

        if not conversations.close_participation(
            conversation.id, user_id, at, LeftReason.INACTIVATED
        ):
            continue
        departed.append(conversation.id)
        history.append(
            conversation.id,
            HistoryEntry(
                HistoryAction.PARTICIPANT_DEPARTED,
                at,
                subject_user_id=user_id,
                reason=HistoryReason.INACTIVATION,
                correlation_id=correlation_id,
            ),
        )

        if successor is not None:
            # O dono vigente e unico: o novo so e promovido depois do encerramento.
            promote_owner(conversations, conversation, successor)
            history.append(
                conversation.id,
                HistoryEntry(
                    HistoryAction.OWNER_CHANGED,
                    at,
                    subject_user_id=successor,
                    reason=HistoryReason.OWNER_INACTIVATED,
                    correlation_id=correlation_id,
                ),
            )

    return tuple(departed)


def promote_owner(
    conversations: ConversationRepository, conversation: Conversation, successor: str
) -> None:
    """Promove o sucessor a dono; no canal manual, ele passa a publicar.

    Chamada sob a trava da conversa, com o sucessor escolhido entre os vigentes. Se a
    promocao nao atingir o periodo vigente dele, a transacao e desfeita
    (`OwnerPromotionFailedError`): o grupo nunca fica sem dono (FR-010b).
    """

    if not conversations.update_current_participation(
        conversation.id,
        successor,
        role=ParticipantRole.OWNER,
        can_publish=True if conversation.shape.channel_kind is ChannelKind.MANUAL else None,
    ):
        raise OwnerPromotionFailedError
