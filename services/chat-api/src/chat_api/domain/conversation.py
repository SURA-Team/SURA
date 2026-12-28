"""Tipos e regras puras da conversa (modelo de dados da SPEC-022, `conversations`).

Sem banco nem HTTP: as regras de quem escreve, quem gerencia e quem pode sair ficam aqui
para serem testadas de forma unitaria e aplicadas igualmente pela lista, pelo detalhe e
pelas operacoes de escrita (FR-012).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.restricted_profile import (
    NO_RESTRICTION,
    ChatPermissionFlags,
    can_authorize_continuation,
    restricted_for,
)

NAME_MAX_LENGTH = 80
DIRECT_KEY_SEPARATOR = ":"


class ConversationType(StrEnum):
    DIRECT = "direct"
    GROUP = "group"
    CHANNEL = "channel"


class ChannelKind(StrEnum):
    GENERAL = "general"
    PROPERTY = "property"
    MANUAL = "manual"


class ParticipantRole(StrEnum):
    OWNER = "owner"
    MEMBER = "member"


class InvalidConversationError(ValueError):
    """Combinacao de tipo e campos que o modelo de dados nao admite."""


class InvalidConversationNameError(ValueError):
    """Nome vazio, so com espacos ou com mais de 80 caracteres."""


class SameParticipantDirectConversationError(ValueError):
    """Conversa 1 pra 1 consigo mesmo (HTTP 400, pesquisa R6)."""


def normalize_name(name: str) -> str:
    """Corta os espacos das pontas e confere o tamanho: de 1 a 80 caracteres (R7).

    Nomes repetidos sao aceitos; a unicidade nao e regra.
    """

    normalized = name.strip()
    if not normalized or len(normalized) > NAME_MAX_LENGTH:
        raise InvalidConversationNameError
    return normalized


def direct_key(user_a: str, user_b: str) -> str:
    """Chave do par da conversa 1 pra 1: os dois identificadores em ordem crescente (R6)."""

    if user_a == user_b:
        raise SameParticipantDirectConversationError
    first, second = sorted((user_a, user_b))
    return f"{first}{DIRECT_KEY_SEPARATOR}{second}"


@dataclass(frozen=True, slots=True)
class ConversationShape:
    """O tipo da conversa e os campos que dependem dele."""

    type: ConversationType
    channel_kind: ChannelKind | None = None
    property_id: str | None = None
    name: str | None = None
    direct_key: str | None = None

    def __post_init__(self) -> None:
        validate_shape(self)

    @property
    def is_automatic_channel(self) -> bool:
        return self.channel_kind in (ChannelKind.GENERAL, ChannelKind.PROPERTY)

    @property
    def is_managed(self) -> bool:
        """Grupo ou canal manual: tem dono, adicao, remocao e saida."""

        return self.type is ConversationType.GROUP or self.channel_kind is ChannelKind.MANUAL


def validate_shape(shape: ConversationShape) -> None:
    """Coerencia entre o tipo e os campos, a mesma do CHECK `ck_conversations_shape`."""

    if shape.type is ConversationType.DIRECT:
        ok = (
            shape.channel_kind is None
            and shape.property_id is None
            and shape.name is None
            and shape.direct_key is not None
        )
    elif shape.type is ConversationType.GROUP:
        ok = (
            shape.channel_kind is None
            and shape.property_id is None
            and shape.name is not None
            and shape.direct_key is None
        )
    elif shape.channel_kind is ChannelKind.GENERAL:
        ok = shape.property_id is None and shape.name is None and shape.direct_key is None
    elif shape.channel_kind is ChannelKind.PROPERTY:
        ok = shape.property_id is not None and shape.name is None and shape.direct_key is None
    elif shape.channel_kind is ChannelKind.MANUAL:
        ok = shape.property_id is None and shape.name is not None and shape.direct_key is None
    else:
        ok = False

    if not ok:
        raise InvalidConversationError(shape.type.value)
    if shape.name is not None and normalize_name(shape.name) != shape.name:
        raise InvalidConversationNameError


@dataclass(frozen=True, slots=True)
class Conversation:
    """Conversa gravada: a forma, quem criou e as datas usadas na lista."""

    id: str
    shape: ConversationShape
    created_by: str | None
    created_at: datetime
    last_activity_at: datetime
    # Preenchida pela SPEC-024. Na 1 pra 1, a conversa so aparece para quem nao a criou
    # depois da primeira mensagem (pesquisa R6).
    last_message_at: datetime | None = None
    # Ultimo `seq` usado na conversa (SPEC-024, pesquisa R3); 0 sem mensagens.
    last_seq: int = 0


@dataclass(frozen=True, slots=True)
class ViewerContext:
    """O que se sabe de quem consulta a conversa, para montar `viewer` e `readOnly`."""

    role: ParticipantRole
    # `can_publish` da participacao vigente; so tem efeito no canal manual.
    participant_can_publish: bool
    has_general_channel_publish: bool
    has_channels_manage: bool
    # Na conversa 1 pra 1: o colega deixou de estar ativo (DEC-007 q2).
    counterpart_inactive: bool = False
    # No canal da propriedade: a propriedade esta inativa (pesquisa R5).
    property_inactive: bool = False
    # Conversa 1 pra 1 (SPEC-023): permissoes do perfil restrito de quem consulta (Auth
    # API) e do colega (`chatPermissions` do diretorio), as autorizacoes de continuacao
    # das duas participacoes e o estado da solicitacao de quem consulta.
    viewer_permissions: ChatPermissionFlags = NO_RESTRICTION
    counterpart_permissions: ChatPermissionFlags = NO_RESTRICTION
    viewer_authorized_continuation: bool = False
    counterpart_authorized_continuation: bool = False
    request_status: RequestStatus | None = None
    # Estado da solicitacao do periodo vigente do colega (SPEC-025, decisao D10).
    counterpart_request_status: RequestStatus | None = None
    # `chat.messages.moderate` de quem consulta (SPEC-031; ADR-063, item 1).
    has_messages_moderate: bool = False


@dataclass(frozen=True, slots=True)
class ConversationViewer:
    """`viewer` do contrato: o que o colaborador autenticado pode fazer na conversa."""

    role: ParticipantRole
    can_publish: bool
    can_manage_participants: bool
    can_leave: bool
    can_moderate_messages: bool
    # SPEC-034: `canPinMessages`, pela regra de `domain/saved_messages.py`.
    can_pin_messages: bool = False
    # SPEC-023: `publishRestriction`, `canAuthorizeContinuation` e `requestStatus`.
    publish_restriction: PublishRestriction | None = None
    can_authorize_continuation: bool = False
    request_status: RequestStatus | None = None
    # SPEC-025 (decisao D10): o colega ainda nao aceitou a conversa 1 pra 1.
    awaiting_counterpart_acceptance: bool = False


class PublishRestriction(StrEnum):
    """Por que `canPublish` e falso pelo perfil restrito (SPEC-023, R7)."""

    RESTRICTED_COUNTERPART = "restrictedCounterpart"


def is_read_only(shape: ConversationShape, context: ViewerContext) -> bool:
    """Conversa so leitura: 1 pra 1 com o colega inativo ou canal de propriedade inativa."""

    if shape.type is ConversationType.DIRECT:
        return context.counterpart_inactive
    if shape.channel_kind is ChannelKind.PROPERTY:
        return context.property_inactive
    return False


def is_restricted_by_counterpart(shape: ConversationShape, context: ViewerContext) -> bool:
    """Conversa 1 pra 1 fechada para quem consulta pelo perfil restrito do colega (R7)."""

    return shape.type is ConversationType.DIRECT and restricted_for(
        context.viewer_permissions,
        context.counterpart_permissions,
        counterpart_authorized_continuation=context.counterpart_authorized_continuation,
    )


def can_manage_participants(shape: ConversationShape, context: ViewerContext) -> bool:
    """Dono do grupo ou do canal manual, ou `chat.channels.manage` no canal manual."""

    if not shape.is_managed:
        return False
    if context.role is ParticipantRole.OWNER:
        return True
    return shape.channel_kind is ChannelKind.MANUAL and context.has_channels_manage


def can_publish(shape: ConversationShape, context: ViewerContext) -> bool:
    """Se escreve na conversa (contrato, `ConversationViewer.canPublish`).

    - canal geral: so com `chat.generalChannel.publish` (DEC-003 q2);
    - canal da propriedade: todos os lotados (FR-007a, pesquisa R15.2);
    - canal manual: o dono ou quem ele liberou (`can_publish`);
    - grupo e conversa 1 pra 1: todos os participantes;
    - sempre falso na conversa so leitura;
    - na conversa 1 pra 1 com pessoa de perfil restrito, falso sem
      `chat.restrictedProfiles.contact` e sem a autorizacao de continuacao (SPEC-023, R7).
    """

    if is_read_only(shape, context):
        return False
    if is_restricted_by_counterpart(shape, context):
        return False
    if shape.channel_kind is ChannelKind.GENERAL:
        return context.has_general_channel_publish
    if shape.channel_kind is ChannelKind.MANUAL:
        return context.role is ParticipantRole.OWNER or context.participant_can_publish
    return True


def can_leave(shape: ConversationShape) -> bool:
    """Saida so em grupos e canais manuais; nunca nos automaticos nem na 1 pra 1."""

    return shape.is_managed


class SendRefusal(StrEnum):
    """Por que o envio de mensagem e recusado (pesquisa da SPEC-024, R11)."""

    # Canal geral sem `chat.generalChannel.publish`: HTTP 403 `FORBIDDEN` (ADR-019).
    MISSING_PERMISSION = "missingPermission"
    # Conversa so leitura, canal manual sem liberacao ou colaborador que nao esta ativo
    # no Chat: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` (DEC-007 q2).
    NOT_ALLOWED = "notAllowed"
    # Conversa 1 pra 1 com pessoa de perfil restrito, sem `chat.restrictedProfiles.contact`
    # e sem autorizacao: HTTP 403 `FORBIDDEN` (SPEC-023, R7; ADR-019).
    RESTRICTED_COUNTERPART = "restrictedCounterpart"


def send_refusal(
    shape: ConversationShape, context: ViewerContext, *, sender_active: bool
) -> SendRefusal | None:
    """Recusa do envio pela mesma regra de `can_publish`, sem regra nova (SPEC-024, R11).

    Devolve `None` quando o envio e aceito, o que, com o colaborador ativo, acontece
    exatamente quando `viewer.canPublish` e verdadeiro. A conversa so leitura e o
    colaborador que nao esta ativo prevalecem sobre o perfil restrito (SPEC-023, R7).
    """

    if (
        shape.channel_kind is ChannelKind.GENERAL
        and not context.has_general_channel_publish
        and not is_read_only(shape, context)
    ):
        return SendRefusal.MISSING_PERMISSION
    if not sender_active or is_read_only(shape, context):
        return SendRefusal.NOT_ALLOWED
    if is_restricted_by_counterpart(shape, context):
        return SendRefusal.RESTRICTED_COUNTERPART
    if not can_publish(shape, context):
        return SendRefusal.NOT_ALLOWED
    return None


def build_viewer(shape: ConversationShape, context: ViewerContext) -> ConversationViewer:
    # Importado aqui: `domain/saved_messages.py` usa as regras deste modulo.
    from chat_api.domain.saved_messages import can_pin_messages

    is_direct = shape.type is ConversationType.DIRECT
    # `restrictedCounterpart` quando a restricao vale para quem consulta (modelo de dados).
    restricted = is_restricted_by_counterpart(shape, context)
    return ConversationViewer(
        role=context.role,
        can_publish=can_publish(shape, context),
        can_manage_participants=can_manage_participants(shape, context),
        can_leave=can_leave(shape),
        can_moderate_messages=can_moderate_messages(shape, context),
        can_pin_messages=can_pin_messages(shape, context),
        publish_restriction=PublishRestriction.RESTRICTED_COUNTERPART if restricted else None,
        can_authorize_continuation=is_direct
        and can_authorize_continuation(
            context.viewer_permissions,
            context.counterpart_permissions,
            viewer_authorized_continuation=context.viewer_authorized_continuation,
        ),
        # Ausente com `accepted` e nos grupos e canais (modelo de dados).
        request_status=(
            context.request_status
            if is_direct and context.request_status not in (None, RequestStatus.ACCEPTED)
            else None
        ),
        # Sem dizer se o colega arquivou ou excluiu (DEC-015 q3); nulo conta como aceito.
        awaiting_counterpart_acceptance=is_direct
        and context.counterpart_request_status not in (None, RequestStatus.ACCEPTED),
    )


def can_moderate_messages(shape: ConversationShape, context: ViewerContext) -> bool:
    """Se remove mensagens de outras pessoas (SPEC-031, R4; ADR-063, item 2).

    - grupo e canal manual: o dono vigente ou quem tem `chat.messages.moderate`;
    - canal geral e canal da propriedade (sem dono): so quem tem a permissao;
    - conversa 1 pra 1: ninguem.

    Nao depende de `canPublish` nem da conversa so leitura (modelo de dados, "Campos
    calculados"); `chat.channels.manage` nao vale como moderacao (ADR-063, item 1).
    """

    if shape.type is ConversationType.DIRECT:
        return False
    if context.has_messages_moderate:
        return True
    return shape.is_managed and context.role is ParticipantRole.OWNER
