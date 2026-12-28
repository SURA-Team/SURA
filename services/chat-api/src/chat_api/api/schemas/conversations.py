"""Entradas e saidas das conversas, em camelCase (ADR-010), como no contrato de Chat.

Os campos opcionais ausentes nao vao na resposta (`additionalProperties: false` e campos
"ausentes" no contrato, em vez de nulos).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    AwareDatetime,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

from chat_api.api.schemas.notifications import present_mute
from chat_api.api.validation import StrictModel
from chat_api.application.conversation_queries import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    ConversationView,
    HistoryItemView,
    MessagePreviewView,
    ParticipantView,
    PropertyView,
)
from chat_api.application.conversation_request_queries import (
    ConversationRequestView,
    PropertyType,
    RequestFolder,
)
from chat_api.application.profile_resolver import ChatProfile

IdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class ConversationListQuery(StrictModel):
    cursor: Annotated[str, StringConstraints(min_length=1, max_length=512)] | None = None
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)


class DirectConversationInput(StrictModel):
    """`DirectConversationInput`: o colega, que nao pode ser o proprio colaborador."""

    userId: IdentifierStr


SearchStr = Annotated[str, StringConstraints(min_length=2, max_length=100)]


class DirectoryQuery(StrictModel):
    search: SearchStr | None = None
    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=100)
    # Tira quem tem perfil restrito, para a escolha de participantes do grupo (SPEC-023).
    excludeRestricted: bool = False


class ConversationRequestListQuery(StrictModel):
    """`listConversationRequests`: pasta, busca pelo nome, tipo da propriedade e cursor."""

    folder: RequestFolder = RequestFolder.INBOX
    search: SearchStr | None = None
    propertyType: PropertyType | None = None
    cursor: Annotated[str, StringConstraints(min_length=1, max_length=512)] | None = None
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)


NameStr = Annotated[str, StringConstraints(min_length=1, max_length=80)]
ParticipantIdList = Annotated[list[IdentifierStr], Field(min_length=1, max_length=100)]


def _unique(values: list[str]) -> list[str]:
    if len(set(values)) != len(values):
        raise ValueError("Identificadores repetidos.")
    return values


class GroupInput(StrictModel):
    """`GroupInput`: nome de 1 a 80 caracteres e de 1 a 100 participantes, sem repeticao."""

    name: NameStr
    participantIds: ParticipantIdList

    _unique_participants = field_validator("participantIds")(_unique)


class ChannelInput(StrictModel):
    """`ChannelInput`: como o grupo, com `publisherIds` dentro de `participantIds`."""

    name: NameStr
    participantIds: ParticipantIdList
    publisherIds: Annotated[list[IdentifierStr], Field(max_length=100)] = Field(
        default_factory=list
    )

    _unique_participants = field_validator("participantIds")(_unique)
    _unique_publishers = field_validator("publisherIds")(_unique)


class ParticipantUpdateInput(StrictModel):
    canPublish: bool


class AddParticipantsInput(StrictModel):
    userIds: ParticipantIdList
    canPublish: bool | None = None

    _unique_users = field_validator("userIds")(_unique)


class LeaveInput(StrictModel):
    newOwnerId: IdentifierStr | None = None


class PageQuery(StrictModel):
    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=100)


class MemberSyncInput(StrictModel):
    """`MemberSyncInput`: os tres campos sao obrigatorios; `propertyId` pode ser nulo."""

    status: Literal["active", "inactive"]
    propertyId: IdentifierStr | None
    effectiveAt: AwareDatetime

    @field_validator("propertyId")
    @classmethod
    def _inactive_without_property(cls, value: str | None, info: ValidationInfo) -> str | None:
        # O erro aponta `propertyId`, sem ecoar o valor (ADR-011).
        if info.data.get("status") == "inactive" and value is not None:
            raise ValueError("Colaborador inativo nao tem propriedade.")
        return value


def present_conversation(view: ConversationView) -> dict[str, Any]:
    body: dict[str, Any] = {
        "id": view.id,
        "type": view.type.value,
        "readOnly": view.read_only,
        "lastActivityAt": _datetime(view.last_activity_at),
        "viewer": _present_viewer(view),
    }
    if view.viewer_joined_at is not None:
        body["viewer"]["joinedAt"] = _datetime(view.viewer_joined_at)
    if view.viewer_last_read_seq is not None:
        body["viewer"]["lastReadSeq"] = view.viewer_last_read_seq
    # So para quem nao participa mais (SPEC-026).
    if view.viewer_left_at is not None:
        body["viewer"]["leftAt"] = _datetime(view.viewer_left_at)
    if view.viewer_left_reason is not None:
        body["viewer"]["leftReason"] = view.viewer_left_reason
    if view.channel_kind is not None:
        body["channelKind"] = view.channel_kind.value
    if view.name is not None:
        body["name"] = view.name
    if view.counterpart is not None:
        body["counterpart"] = present_profile(view.counterpart)
    if view.property is not None:
        body["property"] = _present_property(view.property)
    if view.created_at is not None:
        body["createdAt"] = _datetime(view.created_at)
    if view.participants_count is not None:
        body["participantsCount"] = view.participants_count
    if view.owner is not None:
        body["owner"] = present_profile(view.owner)
    if view.last_message is not None:
        body["lastMessage"] = _present_preview(view.last_message)
    body["lastSeq"] = view.last_seq
    body["hasUnread"] = view.has_unread
    # SPEC-028: sempre o contador; o silencio so enquanto vale.
    body["unreadCount"] = view.unread_count
    if view.mute is not None:
        body["mute"] = present_mute(view.mute)
    if view.pinned_messages is not None:
        # Importado aqui: `schemas/saved_messages.py` usa `present_profile` deste modulo.
        from chat_api.api.schemas.saved_messages import present_pinned_messages

        body["pinnedMessages"] = present_pinned_messages(view.pinned_messages)
    return body


def _present_viewer(view: ConversationView) -> dict[str, Any]:
    viewer = view.viewer
    body: dict[str, Any] = {
        "role": viewer.role.value,
        "canPublish": viewer.can_publish,
        "canManageParticipants": viewer.can_manage_participants,
        "canLeave": viewer.can_leave,
        "canModerateMessages": viewer.can_moderate_messages,
        # SPEC-034: sempre presente.
        "canPinMessages": viewer.can_pin_messages,
    }
    # Campos da SPEC-023, ausentes quando nao se aplicam (contrato, `ConversationViewer`).
    if viewer.request_status is not None:
        body["requestStatus"] = viewer.request_status.value
    if viewer.publish_restriction is not None:
        body["publishRestriction"] = viewer.publish_restriction.value
    if viewer.can_authorize_continuation:
        body["canAuthorizeContinuation"] = True
    # SPEC-025 (decisao D10): so verdadeiro; ausente nos demais casos.
    if viewer.awaiting_counterpart_acceptance:
        body["awaitingCounterpartAcceptance"] = True
    return body


def present_conversation_request(view: ConversationRequestView) -> dict[str, Any]:
    """`ConversationRequest`: item de Solicitacoes ou de Solicitacoes Arquivadas."""

    return {
        "conversationId": view.conversation_id,
        "status": view.status.value,
        "sender": present_profile(view.sender),
        "requestedAt": _datetime(view.requested_at),
        "lastActivityAt": _datetime(view.last_activity_at),
        "excerpt": view.excerpt,
    }


def _present_preview(view: MessagePreviewView) -> dict[str, Any]:
    body: dict[str, Any] = {
        "id": view.id,
        "seq": view.seq,
        "authorId": view.author_id,
        "authorName": view.author_name,
        "body": view.body,
        "createdAt": _datetime(view.created_at),
    }
    # SPEC-031: `kind` sempre; na excluida, `deletion` no lugar do texto.
    body["kind"] = view.kind.value
    if view.body is None:
        del body["body"]
    # SPEC-029: so na mensagem de anexo.
    if view.attachment_count is not None:
        body["attachmentCount"] = view.attachment_count
    if view.deletion_reason is not None and view.deleted_at is not None:
        body["deletion"] = {
            "by": view.deletion_reason.value,
            "deletedAt": _datetime(view.deleted_at),
        }
    return body


def present_profile(profile: ChatProfile) -> dict[str, Any]:
    """`ChatProfile`: so nome, foto, cargo e propriedade; nunca contato (FR-003)."""

    body: dict[str, Any] = {"id": profile.id, "name": profile.name, "status": profile.status}
    if profile.photo_url is not None:
        body["photoUrl"] = profile.photo_url
    if profile.job_title is not None:
        body["jobTitle"] = {"id": profile.job_title.id, "name": profile.job_title.name}
    if profile.property is not None:
        body["property"] = {"id": profile.property.id, "name": profile.property.name}
    if profile.contact_restricted is not None:
        body["contactRestricted"] = profile.contact_restricted
    return body


def _present_property(view: PropertyView) -> dict[str, Any]:
    body: dict[str, Any] = {"id": view.id}
    if view.name is not None:
        body["name"] = view.name
    if view.status is not None:
        body["status"] = view.status
    return body


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def present_participant(view: ParticipantView) -> dict[str, Any]:
    return {
        "profile": present_profile(view.profile),
        "role": view.role.value,
        "canPublish": view.can_publish,
        "joinedAt": _datetime(view.joined_at),
    }


def present_history_item(view: HistoryItemView) -> dict[str, Any]:
    body: dict[str, Any] = {
        "id": view.id,
        "action": view.action,
        "occurredAt": _datetime(view.occurred_at),
    }
    if view.actor is not None:
        body["actor"] = present_profile(view.actor)
    if view.subject is not None:
        body["subject"] = present_profile(view.subject)
    if view.reason is not None:
        body["reason"] = view.reason
    if view.to_property is not None:
        body["toProperty"] = _present_property(view.to_property)
    return body
