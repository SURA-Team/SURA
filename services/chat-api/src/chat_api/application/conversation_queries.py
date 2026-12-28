"""Lista e detalhe das conversas do colaborador (`listConversations`, `getConversation`).

- Quem participa ou participou da conversa a le (SPEC-026, pesquisa R3; ADR-042, item 6);
  quem nunca participou recebe 404, a mesma resposta da conversa inexistente (revisao do
  ADR-019). Quem nao participa mais recebe a conversa so para leitura, recortada pelos
  proprios periodos, e ela continua na lista (DEC-086 q1).
- A lista e paginada por cursor opaco, que codifica `(lastActivityAt, id)` e o `limit`
  (pesquisa R10; D9 do plano da SPEC-026).
- Antes da lista, a participacao do proprio colaborador e conferida no Servico de Usuarios
  e corrigida se o aviso `syncChatMember` nao chegou (correcao no acesso; R3 e SC-002). O
  colaborador que nao esta ativo recebe a lista vazia.
- `viewer` e `readOnly` seguem as regras puras de `domain/conversation.py`; nome e
  situacao do canal da propriedade e o perfil do colega vem do `ProfileResolver` (R4).
- `lastMessage`, `lastSeq` e `hasUnread` (SPEC-024, pesquisa R9): a ultima mensagem
  dentro dos periodos da pessoa, o ultimo `seq` da conversa e se ha mensagem de outro
  autor acima do ultimo `seq` visto, lidos na mesma transacao da lista. Para quem nao
  participa mais, `lastSeq` e o `left_seq` do ultimo periodo e `hasUnread` e falso.
- `unreadCount` e `mute` (SPEC-028, pesquisa R2, decisao D2): `lastSeq` menos o ultimo
  `seq` visto no periodo vigente, sem as respostas em thread (SPEC-030, N7), zero para quem nao participa mais, e o silencio que
  vale agora no periodo vigente, lidos na mesma transacao.
- A lista principal nao traz a conversa 1 pra 1 em Solicitacoes, em Arquivadas nem
  excluida; o detalhe a mostra, com `viewer.requestStatus` (SPEC-023, R10).
- Entrega implicita (SPEC-025, T028; decisao D2): depois de a resposta estar montada, as
  conversas 1 pra 1 e os grupos com `lastSeq` acima de `delivered_seq` gravam a entrega ate
  o `lastSeq`, numa transacao propria; uma falha fica no log e nao muda a resposta.
"""

from __future__ import annotations

import base64
import binascii
import dataclasses
import json
from dataclasses import dataclass
from datetime import datetime

from chat_api.application.errors import ConversationNotFoundError, InvalidCursorError
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.application.pinned_message_service import (
    PinnedMessageView,
    pinned_message_views,
    pinned_messages_for,
)
from chat_api.application.ports.directory import StructureRef
from chat_api.application.ports.repositories import (
    ConversationMessageFacts,
    ListedConversation,
    Repositories,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.application.receipt_service import ImplicitDelivery, ReceiptService
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationType,
    ConversationViewer,
    ParticipantRole,
    ViewerContext,
    build_viewer,
    is_read_only,
)
from chat_api.domain.markdown import strip_markdown
from chat_api.domain.member import MemberStatus
from chat_api.domain.message import (
    ATTACHMENT_KINDS,
    DeletionReason,
    MessageKind,
    preview_body,
)
from chat_api.domain.mute import ConversationMute
from chat_api.domain.participation import LeftReason, Participation, visible_ranges
from chat_api.domain.permissions import (
    CHANNELS_MANAGE,
    GENERAL_CHANNEL_PUBLISH,
    MESSAGES_MODERATE,
    Principal,
)
from chat_api.domain.receipts import conversation_has_receipts
from chat_api.domain.restricted_profile import NO_RESTRICTION, flags_of

DEFAULT_LIMIT = 30
MAX_LIMIT = 100
ACTIVE = "active"
INACTIVE = "inactive"

# `viewer.leftReason` do contrato (SPEC-026). `inactivated`: o periodo terminou pela
# inativacao do colaborador (decisao da Tech Lead de 2026-12-14).
_LEFT_REASONS = {
    LeftReason.LEFT: "left",
    LeftReason.REMOVED: "removed",
    LeftReason.TRANSFERRED: "transferred",
    LeftReason.INACTIVATED: "inactivated",
}


@dataclass(frozen=True, slots=True)
class PropertyView:
    """`PropertyRef` do contrato: nome e situacao ausentes sem Estrutura Organizacional."""

    id: str
    name: str | None = None
    status: str | None = None


@dataclass(frozen=True, slots=True)
class MessagePreviewView:
    """`MessagePreview` do contrato: o comeco do texto sem marcacao, ate 200 caracteres.

    SPEC-031: com `kind`; na excluida, sem texto e com o aviso (`deletion_reason`).
    """

    id: str
    seq: int
    author_id: str
    author_name: str
    body: str | None
    created_at: datetime
    kind: MessageKind = MessageKind.TEXT
    deletion_reason: DeletionReason | None = None
    deleted_at: datetime | None = None
    # SPEC-029: quantos anexos quem le recebe, so na mensagem de anexo nao excluida.
    attachment_count: int | None = None


@dataclass(frozen=True, slots=True)
class ConversationView:
    """`ConversationSummary` e, com os campos do detalhe, `Conversation`."""

    id: str
    type: ConversationType
    read_only: bool
    last_activity_at: datetime
    viewer: ConversationViewer
    channel_kind: ChannelKind | None = None
    name: str | None = None
    counterpart: ChatProfile | None = None
    property: PropertyView | None = None
    created_at: datetime | None = None
    participants_count: int | None = None
    owner: ChatProfile | None = None
    last_message: MessagePreviewView | None = None
    last_seq: int = 0
    has_unread: bool = False
    # SPEC-034: so no detalhe, para quem participa hoje.
    pinned_messages: tuple[PinnedMessageView, ...] | None = None
    # `viewer.joinedAt` e `viewer.lastReadSeq` (SPEC-026, data-model.md): entrada e
    # ultimo `seq` visto no periodo vigente.
    viewer_joined_at: datetime | None = None
    viewer_last_read_seq: int | None = None
    # `viewer.leftAt` e `viewer.leftReason`: so para quem nao participa mais (SPEC-026).
    viewer_left_at: datetime | None = None
    viewer_left_reason: str | None = None
    # SPEC-028: nao lidas do periodo vigente e o silencio que vale agora.
    unread_count: int = 0
    mute: ConversationMute | None = None


@dataclass(frozen=True, slots=True)
class ConversationPage:
    items: tuple[ConversationView, ...]
    next_cursor: str | None


@dataclass(frozen=True, slots=True)
class _DetailFacts:
    """O que so o detalhe mostra: quantos participam e, no grupo e no canal manual, o dono."""

    participants_count: int
    owner_id: str | None


class ConversationQueries:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        member_sync: MemberSyncService,
        *,
        receipts: ReceiptService | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._member_sync = member_sync
        # SPEC-025: sem ele, nenhuma entrega implicita e gravada.
        self._receipts = receipts

    def list_conversations(
        self,
        principal: Principal,
        *,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ConversationPage:
        user_id = _user_id(principal)
        after = decode_cursor(cursor, limit) if cursor is not None else None

        if not self._self_heal(user_id, correlation_id):
            return ConversationPage(items=(), next_cursor=None)

        with self._unit_of_work() as repos:
            rows = repos.conversations.list_visible_page(user_id, after, limit + 1)
            page_rows = rows[:limit]
            direct_ids = [
                row.conversation.id
                for row in page_rows
                if row.conversation.shape.type is ConversationType.DIRECT
            ]
            participants = repos.conversations.current_participations_for(direct_ids)
            periods = repos.conversations.user_participations_for(
                user_id, [row.conversation.id for row in page_rows]
            )
            facts = _message_facts(repos, user_id, page_rows, periods)
            current_ids = [
                row.conversation.id for row in page_rows if row.participation.is_current
            ]
            mutes = repos.mutes.current_for(user_id, current_ids)
            unread = repos.mutes.unread_counts(user_id, current_ids)

        items = self._views(
            principal,
            page_rows,
            participants,
            facts,
            access_token,
            correlation_id,
            detail=None,
            mutes=mutes,
            unread=unread,
        )
        next_cursor = None
        if len(rows) > limit and page_rows:
            # O mesmo valor da ordem e de `lastActivityAt` (D9 do plano da SPEC-026).
            last = page_rows[-1]
            next_cursor = encode_cursor(last.activity_at, last.conversation.id, limit)
        self._record_implicit_delivery(user_id, page_rows, correlation_id)
        return ConversationPage(items=tuple(items), next_cursor=next_cursor)

    def get_conversation(
        self,
        principal: Principal,
        conversation_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ConversationView:
        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            periods = (
                repos.conversations.list_user_participations(conversation_id, user_id)
                if conversation is not None
                else []
            )
            # Quem nunca participou recebe o mesmo 404 da conversa inexistente (ADR-042,
            # item 6; revisao do ADR-019).
            if conversation is None or not periods:
                raise ConversationNotFoundError
            participation = _listed_period(periods)
            # O canal geral reune todos os ativos: conta no banco, sem carregar os periodos.
            # Os periodos so vem na 1 pra 1, que tem dois, para achar o colega.
            participants = (
                {conversation.id: repos.conversations.list_current_participations(conversation.id)}
                if conversation.shape.type is ConversationType.DIRECT
                else {}
            )
            owner = (
                repos.conversations.get_current_owner(conversation.id)
                if conversation.shape.is_managed
                else None
            )
            detail = _DetailFacts(
                participants_count=repos.conversations.count_current(conversation.id),
                owner_id=owner.user_id if owner is not None else None,
            )
            facts = _message_facts(
                repos, user_id, [(conversation, participation)], {conversation.id: periods}
            )
            row = ListedConversation(
                conversation=conversation,
                participation=participation,
                activity_at=_activity_at(
                    conversation.last_activity_at, participation, facts.get(conversation.id)
                ),
            )
            # SPEC-034: as fixadas so para quem participa hoje.
            pinned = (
                pinned_messages_for(repos, conversation.id, participation)
                if participation.is_current
                else None
            )
            mutes = (
                repos.mutes.current_for(user_id, [conversation.id])
                if participation.is_current
                else {}
            )
            unread = (
                repos.mutes.unread_counts(user_id, [conversation.id])
                if participation.is_current
                else {}
            )

        [view] = self._views(
            principal,
            [row],
            participants,
            facts,
            access_token,
            correlation_id,
            detail=detail,
            mutes=mutes,
            unread=unread,
        )
        self._record_implicit_delivery(user_id, [row], correlation_id)
        if pinned is None:
            return view
        return dataclasses.replace(
            view,
            pinned_messages=pinned_message_views(
                pinned, self._profiles, access_token=access_token, correlation_id=correlation_id
            ),
        )

    def _record_implicit_delivery(
        self,
        user_id: str,
        rows: list[ListedConversation],
        correlation_id: str | None,
    ) -> None:
        """Entrega implicita ate o `lastSeq` (decisao D2), so onde ha o que gravar. Quem
        nao participa mais so le (SPEC-026, R3) e nao grava entrega."""

        if self._receipts is None:
            return
        deliveries = [
            ImplicitDelivery(
                row.conversation.id, row.conversation.shape.type, row.conversation.last_seq
            )
            for row in rows
            if row.participation.is_current
            and conversation_has_receipts(row.conversation.shape.type)
            and row.conversation.last_seq > row.participation.delivered_seq
        ]
        if deliveries:
            self._receipts.record_implicit_delivery(user_id, deliveries, correlation_id)

    def _self_heal(self, user_id: str, correlation_id: str | None) -> bool:
        """Confere o colaborador no Servico de Usuarios; devolve se ele esta ativo.

        Sem o Servico de Usuarios, `DependencyUnavailableError` (HTTP 503). As situacoes
        diferentes de `active` e `inactive` (convite, autocadastro pendente, bloqueado)
        nao mudam a participacao (modelo de dados, `chat_members`).
        """

        snapshot = self._profiles.directory_snapshots([user_id], correlation_id).get(user_id)
        if snapshot is None:
            return False
        entry, read_at = snapshot
        if entry.status == ACTIVE:
            self._member_sync.apply_if_changed(
                user_id, MemberStatus.ACTIVE, entry.property_id, correlation_id, read_at
            )
            return True
        if entry.status == INACTIVE:
            self._member_sync.apply_if_changed(
                user_id, MemberStatus.INACTIVE, None, correlation_id, read_at
            )
        return False

    def _views(
        self,
        principal: Principal,
        rows: list[ListedConversation],
        participants: dict[str, list[Participation]],
        facts: dict[str, ConversationMessageFacts],
        access_token: str | None,
        correlation_id: str | None,
        detail: _DetailFacts | None,
        mutes: dict[str, ConversationMute] | None = None,
        unread: dict[str, int] | None = None,
    ) -> list[ConversationView]:
        user_id = _user_id(principal)
        counterparts = {
            row.conversation.id: _counterpart_id(user_id, participants.get(row.conversation.id, []))
            for row in rows
            if row.conversation.shape.type is ConversationType.DIRECT
        }
        owner_id = detail.owner_id if detail is not None else None

        profile_ids = [uid for uid in counterparts.values() if uid]
        if owner_id:
            profile_ids.append(owner_id)
        profile_ids.extend(
            item.last_message.author_user_id
            for item in facts.values()
            if item.last_message is not None
        )
        profiles = (
            self._profiles.resolve(
                profile_ids, access_token=access_token, correlation_id=correlation_id
            )
            if profile_ids
            else {}
        )
        property_ids = [
            row.conversation.shape.property_id
            for row in rows
            if row.conversation.shape.channel_kind is ChannelKind.PROPERTY
            and row.conversation.shape.property_id
        ]
        properties = self._profiles.properties(property_ids, correlation_id) if property_ids else {}
        # Perfil restrito do colega pelo cache de perfis (SPEC-023, R3): a mesma leitura do
        # diretorio que montou os perfis, sem chamada a mais.
        counterpart_ids = [uid for uid in counterparts.values() if uid]
        counterpart_flags = (
            self._profiles.chat_permissions(counterpart_ids, correlation_id)
            if counterpart_ids
            else {}
        )
        viewer_flags = flags_of(principal)

        views = []
        for row in rows:
            conversation = row.conversation
            participation = row.participation
            current = participation.is_current
            message_facts = facts.get(conversation.id)
            counterpart_id = counterparts.get(conversation.id)
            counterpart = _profile_or_unavailable(counterpart_id, profiles)
            counterpart_period = next(
                (
                    p
                    for p in participants.get(conversation.id, [])
                    if counterpart_id is not None and p.user_id == counterpart_id
                ),
                None,
            )
            property_view = _property_view(conversation, properties)
            context = ViewerContext(
                role=row.participation.role,
                participant_can_publish=row.participation.can_publish,
                has_general_channel_publish=principal.has_unrestricted(GENERAL_CHANNEL_PUBLISH),
                has_channels_manage=principal.has_unrestricted(CHANNELS_MANAGE),
                # Sem o colega vigente, a 1 pra 1 fica so leitura, como em `sendMessage`, que
                # recusa com 409 (pesquisa R11: `readOnly` e `canPublish` iguais a recusa), e em
                # `pinMessage` (SPEC-034: `canPinMessages` igual a recusa do servidor).
                counterpart_inactive=conversation.shape.type is ConversationType.DIRECT
                and (counterpart is None or counterpart.status != ACTIVE),
                property_inactive=property_view is not None and property_view.status == INACTIVE,
                # Estado da solicitacao de quem consulta (SPEC-023, `viewer.requestStatus`).
                request_status=row.participation.request_status,
                # O do colega, para `viewer.awaitingCounterpartAcceptance` (SPEC-025, D10).
                counterpart_request_status=(
                    counterpart_period.request_status if counterpart_period is not None else None
                ),
                # Perfil restrito (SPEC-023, `publishRestriction` e `canPublish`).
                viewer_permissions=viewer_flags,
                counterpart_permissions=counterpart_flags.get(counterpart_id or "", NO_RESTRICTION),
                viewer_authorized_continuation=row.participation.authorized_continuation,
                counterpart_authorized_continuation=(
                    counterpart_period is not None and counterpart_period.authorized_continuation
                ),
                has_messages_moderate=principal.has_unrestricted(MESSAGES_MODERATE),
            )
            viewer = build_viewer(conversation.shape, context)
            if not current:
                # Quem nao participa mais so le (SPEC-026, pesquisa R3).
                viewer = ConversationViewer(
                    role=participation.role,
                    can_publish=False,
                    can_manage_participants=False,
                    can_leave=False,
                    can_moderate_messages=False,
                )
            views.append(
                ConversationView(
                    id=conversation.id,
                    type=conversation.shape.type,
                    channel_kind=conversation.shape.channel_kind,
                    name=conversation.shape.name,
                    counterpart=counterpart,
                    property=property_view,
                    read_only=is_read_only(conversation.shape, context),
                    last_activity_at=row.activity_at,
                    viewer=viewer,
                    created_at=conversation.created_at if detail is not None else None,
                    participants_count=detail.participants_count if detail is not None else None,
                    owner=_profile_or_unavailable(owner_id, profiles)
                    if detail is not None and conversation.shape.is_managed
                    else None,
                    last_message=_preview(message_facts, profiles),
                    # Para quem nao participa mais, o `seq` da saida (SPEC-026, R3).
                    last_seq=conversation.last_seq if current else participation.left_seq or 0,
                    has_unread=current and message_facts is not None and message_facts.has_unread,
                    viewer_joined_at=participation.joined_at,
                    viewer_last_read_seq=participation.last_read_seq if current else None,
                    viewer_left_at=None if current else participation.left_at,
                    viewer_left_reason=None
                    if current or participation.left_reason is None
                    else _LEFT_REASONS.get(participation.left_reason),
                    # SPEC-028: zero e sem silencio para quem nao participa mais.
                    unread_count=(unread or {}).get(conversation.id, 0) if current else 0,
                    mute=(mutes or {}).get(conversation.id) if current else None,
                )
            )
        return views


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id


def _message_facts(
    repos: Repositories,
    user_id: str,
    rows: list[ListedConversation] | list[tuple[Conversation, Participation]],
    periods: dict[str, list[Participation]],
) -> dict[str, ConversationMessageFacts]:
    """Ultima mensagem dentro de todos os periodos da pessoa e a nao lida do vigente.

    Os periodos anteriores entram na `lastMessage` (decisoes da Fase 2 do plano da
    SPEC-026, ligadas na T047); a nao lida so conta no periodo vigente (`facts_for`).
    """

    if not rows:
        return {}
    pairs = [
        (row.conversation, row.participation) if isinstance(row, ListedConversation) else row
        for row in rows
    ]
    return repos.messages.facts_for(
        user_id,
        [
            (
                conversation.id,
                visible_ranges(periods.get(conversation.id) or [participation]),
                participation.last_read_seq,
            )
            for conversation, participation in pairs
        ],
    )


def _listed_period(periods: list[Participation]) -> Participation:
    """O periodo vigente ou, sem ele, o ultimo encerrado (o mesmo da lista)."""

    current = next((p for p in periods if p.is_current), None)
    if current is not None:
        return current
    return max(periods, key=lambda p: (p.left_at, p.joined_at))  # type: ignore[arg-type,return-value]


def _activity_at(
    last_activity_at: datetime,
    participation: Participation,
    facts: ConversationMessageFacts | None,
) -> datetime:
    """`lastActivityAt` pela D9 do plano da SPEC-026, a mesma regra da lista.

    Quem participa ve a atividade da conversa. Quem nao participa mais ve a data da
    ultima mensagem visivel ou, sem ela, o fim do ultimo periodo: nada posterior a saida.
    """

    if participation.is_current:
        return last_activity_at
    message = facts.last_message if facts is not None else None
    if message is not None:
        return message.created_at
    assert participation.left_at is not None
    return participation.left_at


def _preview(
    facts: ConversationMessageFacts | None, profiles: dict[str, ChatProfile]
) -> MessagePreviewView | None:
    if facts is None or facts.last_message is None:
        return None
    message = facts.last_message
    author = _profile_or_unavailable(message.author_user_id, profiles)
    return MessagePreviewView(
        id=message.id,
        seq=message.seq,
        author_id=message.author_user_id,
        author_name=author.name if author is not None else "",
        # SPEC-031: a excluida nao leva o texto; a editada, o texto atual. A limpeza da
        # marcacao vem antes do corte (SPEC-032, data-model.md, `MessagePreview.body`).
        body=(
            preview_body(strip_markdown(message.body))
            if message.body is not None and not message.is_deleted
            else None
        ),
        created_at=message.created_at,
        kind=message.kind,
        deletion_reason=(
            (message.deletion_reason or DeletionReason.AUTHOR) if message.is_deleted else None
        ),
        deleted_at=message.deleted_at,
        attachment_count=(
            facts.last_message_attachment_count
            if message.kind in ATTACHMENT_KINDS
            and not message.is_deleted
            and facts.last_message_attachment_count > 0
            else None
        ),
    )


def _counterpart_id(user_id: str, participations: list[Participation]) -> str | None:
    return next((p.user_id for p in participations if p.user_id != user_id), None)


def _profile_or_unavailable(
    user_id: str | None, profiles: dict[str, ChatProfile]
) -> ChatProfile | None:
    """O colega sem cadastro no Servico de Usuarios aparece como inativo, sem nome."""

    if user_id is None:
        return None
    return profiles.get(user_id) or ChatProfile(id=user_id, name="", status=INACTIVE)


def _property_view(
    conversation: Conversation, properties: dict[str, StructureRef]
) -> PropertyView | None:
    if conversation.shape.channel_kind is not ChannelKind.PROPERTY:
        return None
    property_id = conversation.shape.property_id or ""
    ref = properties.get(property_id)
    if ref is None:
        return PropertyView(id=property_id)
    return PropertyView(id=property_id, name=ref.name, status=ref.status)


def _property_ref(property_id: str, properties: dict[str, StructureRef]) -> PropertyView:
    """`PropertyRef`: sem Estrutura Organizacional, so o identificador."""

    ref = properties.get(property_id)
    if ref is None:
        return PropertyView(id=property_id)
    return PropertyView(id=property_id, name=ref.name, status=ref.status)


# Cursor


def encode_cursor(last_activity_at: datetime, conversation_id: str, limit: int) -> str:
    payload = json.dumps(
        {"a": last_activity_at.isoformat(), "i": conversation_id, "l": limit},
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")


def decode_cursor(cursor: str, limit: int) -> tuple[datetime, str]:
    """Le o cursor; malformado ou de outro `limit` vira `InvalidCursorError` (HTTP 400)."""

    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        data = json.loads(raw)
        last_activity_at = datetime.fromisoformat(data["a"])
        conversation_id = data["i"]
        cursor_limit = data["l"]
    except (binascii.Error, ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
        raise InvalidCursorError from exc
    if (
        not isinstance(conversation_id, str)
        or cursor_limit != limit
        or last_activity_at.tzinfo is None
    ):
        raise InvalidCursorError
    return last_activity_at, conversation_id


# Participantes e historico (historia 3)


@dataclass(frozen=True, slots=True)
class ParticipantView:
    """`Participant` do contrato."""

    profile: ChatProfile
    role: ParticipantRole
    can_publish: bool
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class ParticipantPage:
    items: tuple[ParticipantView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


@dataclass(frozen=True, slots=True)
class HistoryItemView:
    """`HistoryItem` do contrato."""

    id: str
    action: str
    occurred_at: datetime
    actor: ChatProfile | None = None
    subject: ChatProfile | None = None
    reason: str | None = None
    # Destino da transferencia, so para o proprio transferido (SPEC-026, pesquisa R5).
    to_property: PropertyView | None = None


@dataclass(frozen=True, slots=True)
class HistoryPage:
    items: tuple[HistoryItemView, ...]
    next_cursor: str | None


class ConversationDetailsQueries:
    """Participantes vigentes, so para quem participa hoje, e historico da conversa, para
    quem participa ou participou (SPEC-026, pesquisa R3)."""

    def __init__(self, unit_of_work: UnitOfWork, profiles: ProfileResolver) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles

    def list_participants(
        self,
        principal: Principal,
        conversation_id: str,
        *,
        page: int,
        page_size: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ParticipantPage:
        """O dono primeiro e os demais pela entrada; pagina alem da ultima vira a ultima."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            if (
                conversation is None
                or repos.conversations.get_current_participation(conversation_id, user_id) is None
            ):
                raise ConversationNotFoundError
            current = repos.conversations.list_current_participations(conversation.id)

        ordered = sorted(
            current,
            key=lambda p: (p.role is not ParticipantRole.OWNER, p.joined_at, p.user_id),
        )
        total = len(ordered)
        total_pages = -(-total // page_size) if total else 0
        page = min(page, total_pages) if total_pages else 1
        chunk = ordered[(page - 1) * page_size : page * page_size]
        # Na 1 pra 1, o colega de cada participante tambem entra, para o `canPublish`.
        profiles = self._profiles.resolve(
            [p.user_id for p in (current if conversation.shape.type is ConversationType.DIRECT else chunk)],
            access_token=access_token,
            correlation_id=correlation_id,
        )

        property_inactive = False
        if conversation.shape.channel_kind is ChannelKind.PROPERTY and conversation.shape.property_id:
            ref = self._profiles.properties([conversation.shape.property_id], correlation_id).get(
                conversation.shape.property_id
            )
            property_inactive = ref is not None and ref.status == INACTIVE

        items = []
        for participation in chunk:
            profile = _profile_or_unavailable(participation.user_id, profiles)
            assert profile is not None
            # Na 1 pra 1, sem o colega vigente tambem e so leitura, como em `sendMessage`.
            colleagues = [p for p in current if p.user_id != participation.user_id]
            counterpart_inactive = conversation.shape.type is ConversationType.DIRECT and (
                not colleagues
                or any(
                    _profile_or_unavailable(p.user_id, profiles).status != ACTIVE  # type: ignore[union-attr]
                    for p in colleagues
                )
            )
            # As permissoes so sao conhecidas para quem consulta, pelo proprio token: a
            # linha dele segue `viewer.canPublish`. As dos demais nao chegam ao Chat, e no
            # canal geral eles saem sem publicar.
            is_viewer = participation.user_id == user_id
            context = ViewerContext(
                role=participation.role,
                participant_can_publish=participation.can_publish,
                has_general_channel_publish=is_viewer
                and principal.has_unrestricted(GENERAL_CHANNEL_PUBLISH),
                has_channels_manage=is_viewer and principal.has_unrestricted(CHANNELS_MANAGE),
                counterpart_inactive=counterpart_inactive,
                property_inactive=property_inactive,
            )
            items.append(
                ParticipantView(
                    profile=profile,
                    role=participation.role,
                    can_publish=build_viewer(conversation.shape, context).can_publish,
                    joined_at=participation.joined_at,
                )
            )
        return ParticipantPage(
            items=tuple(items),
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=total_pages,
        )

    def list_history(
        self,
        principal: Principal,
        conversation_id: str,
        *,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> HistoryPage:
        """Itens dentro dos periodos de quem consulta, do mais recente.

        Quem entrou nao ve o que aconteceu antes (DEC-017 q3), e quem saiu ve ate a saida
        (DEC-017 q2; ADR-042, item 6). `propertyInactivated` vai a quem tem qualquer
        periodo no canal (SPEC-026, pesquisa R4). Quem nunca participou recebe 404.
        """

        user_id = _user_id(principal)
        after = decode_cursor(cursor, limit) if cursor is not None else None
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            participations = (
                repos.conversations.list_user_participations(conversation_id, user_id)
                if conversation is not None
                else []
            )
            if conversation is None or not participations:
                raise ConversationNotFoundError
            periods = [(p.joined_at, p.left_at) for p in participations]
            rows = list(repos.history.list_page(conversation.id, periods, after, limit + 1))

        page_rows = rows[:limit]
        people = {
            uid
            for row in page_rows
            for uid in (row.entry.actor_user_id, row.entry.subject_user_id)
            if uid
        }
        profiles = (
            self._profiles.resolve(
                list(people), access_token=access_token, correlation_id=correlation_id
            )
            if people
            else {}
        )
        # O destino da transferencia so vai ao proprio transferido (SPEC-026, R5).
        destinations = {
            row.id: row.entry.target_property_id
            for row in page_rows
            if row.entry.target_property_id and row.entry.subject_user_id == user_id
        }
        properties = (
            self._profiles.properties(list(destinations.values()), correlation_id)
            if destinations
            else {}
        )
        items = tuple(
            HistoryItemView(
                id=row.id,
                action=row.entry.action.value,
                occurred_at=row.entry.occurred_at,
                actor=_profile_or_unavailable(row.entry.actor_user_id, profiles),
                subject=_profile_or_unavailable(row.entry.subject_user_id, profiles),
                reason=row.entry.reason.value if row.entry.reason else None,
                to_property=_property_ref(destinations[row.id], properties)
                if row.id in destinations
                else None,
            )
            for row in page_rows
        )
        next_cursor = None
        if len(rows) > limit and page_rows:
            last = page_rows[-1]
            next_cursor = encode_cursor(last.entry.occurred_at, last.id, limit)
        return HistoryPage(items=items, next_cursor=next_cursor)
